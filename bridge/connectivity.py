"""Supervised connectivity lifecycle and strict endpoint validation for Poket Bridge.

Stdlib-only. Never disables TLS certificate verification, never hardcodes
ephemeral ngrok hostnames, and never logs bearer/agent tokens.
"""

from __future__ import annotations

import enum
import json
import os
import random
import ssl
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable
from urllib.parse import urlparse, urlunparse

LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
REDACTED = "[REDACTED]"
MACOS_SYSTEM_CA_BUNDLE = "/etc/ssl/cert.pem"


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Fail closed on HTTP redirects so agent credentials never leave the configured origin."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        return None


def _default_ssl_context() -> ssl.SSLContext:
    """Create a strict TLS context using system CAs on macOS Python builds."""
    if not os.environ.get("SSL_CERT_FILE") and os.path.isfile(MACOS_SYSTEM_CA_BUNDLE):
        return ssl.create_default_context(cafile=MACOS_SYSTEM_CA_BUNDLE)
    return ssl.create_default_context()


class ConnectionState(str, enum.Enum):
    DISCONNECTED = "DISCONNECTED"
    CONNECTING = "CONNECTING"
    CONNECTED = "CONNECTED"
    DEGRADED = "DEGRADED"
    RECONNECTING = "RECONNECTING"
    AUTH_REQUIRED = "AUTH_REQUIRED"


def validate_endpoint_url(raw_url: str, *, allow_loopback_http: bool = True) -> str:
    """Validate and normalize a Poket API base URL.

    Rules:
    - Non-empty absolute URL with scheme and host.
    - Rejects embedded userinfo (`user:pass@host`), query strings, and fragments.
    - Requires `https://` for all non-loopback hosts.
    - Allows `http://` only for explicit loopback hosts when `allow_loopback_http=True`.
    - Returns normalized base URL with trailing slash.
    """
    if not isinstance(raw_url, str) or not raw_url.strip():
        raise ValueError("Endpoint URL must not be blank.")
    candidate = raw_url.strip()
    parsed = urlparse(candidate)
    if not parsed.scheme or not parsed.hostname:
        raise ValueError("Endpoint URL must be an absolute URL with scheme and host.")
    if parsed.username or parsed.password:
        raise ValueError("Endpoint URL must not contain embedded credentials.")
    if parsed.query or parsed.fragment:
        raise ValueError("Endpoint URL must not contain query parameters or fragments.")
    scheme = parsed.scheme.lower()
    host = parsed.hostname.lower()
    if scheme == "https":
        pass
    elif scheme == "http" and allow_loopback_http and host in LOOPBACK_HOSTS:
        pass
    else:
        raise ValueError(
            "Insecure endpoint URL rejected; use https:// (or http:// on loopback only)."
        )
    path = parsed.path or "/"
    if not path.endswith("/"):
        path = f"{path}/"
    netloc = parsed.netloc
    return urlunparse((scheme, netloc, path, "", "", ""))


def redact_diagnostic_text(text: str, secrets: tuple[str, ...] = ()) -> str:
    """Mask known secrets and bearer/agent token patterns in diagnostic strings."""
    cleaned = text
    for secret in secrets:
        if secret:
            cleaned = cleaned.replace(secret, REDACTED)
    for prefix in ("aixion_agent_", "Bearer ", "eyJ"):
        if prefix in cleaned:
            idx = cleaned.find(prefix)
            tail = cleaned[idx + len(prefix) :]
            end = len(tail)
            for sep in (" ", "\n", "\r", "\t", '"', "'", ","):
                pos = tail.find(sep)
                if pos != -1 and pos < end:
                    end = pos
            if end > 0:
                cleaned = cleaned[:idx] + prefix + REDACTED + tail[end:]
    return cleaned


@dataclass(frozen=True)
class BackoffPolicy:
    base_seconds: float = 0.5
    max_seconds: float = 30.0
    factor: float = 2.0
    jitter_ratio: float = 0.2

    def delay_for_attempt(self, attempt: int, rng: random.Random | None = None) -> float:
        """Compute bounded exponential backoff with symmetric jitter."""
        if attempt < 0:
            attempt = 0
        raw = min(self.max_seconds, self.base_seconds * (self.factor ** attempt))
        if self.jitter_ratio <= 0:
            return raw
        gen = rng or random
        span = raw * self.jitter_ratio
        return max(0.0, min(self.max_seconds, raw + gen.uniform(-span, span)))


@dataclass
class ProbeResult:
    ok: bool
    status_code: int | None = None
    error: str | None = None
    auth_rejected: bool = False
    tls_error: bool = False


@dataclass
class ConnectivitySnapshot:
    state: ConnectionState
    endpoint_url: str
    attempt: int
    last_status_code: int | None
    last_error: str | None
    last_success_monotonic: float | None
    pending_reconciled_ids: list[str] = field(default_factory=list)


class BridgeConnectivitySupervisor:
    """Supervises health probes, backoff reconnection, and read-only reconciliation.

    Never auto-approves, never retries indefinitely on HTTP 401/403 (stops in
    AUTH_REQUIRED), and always enforces default strict TLS verification.
    """

    def __init__(
        self,
        endpoint_url: str,
        *,
        agent_id: str | None = None,
        agent_token: str | None = None,
        allow_loopback_http: bool = True,
        backoff: BackoffPolicy | None = None,
        timeout_seconds: float = 5.0,
        ssl_context: ssl.SSLContext | None = None,
        on_reconcile: Callable[[list[dict[str, Any]]], None] | None = None,
    ) -> None:
        self.endpoint_url = validate_endpoint_url(
            endpoint_url, allow_loopback_http=allow_loopback_http
        )
        self._agent_id = agent_id
        self._agent_token = agent_token
        self.backoff = backoff or BackoffPolicy()
        self.timeout_seconds = timeout_seconds
        self._ssl_context = ssl_context or _default_ssl_context()
        self._on_reconcile = on_reconcile

        self._lock = threading.Lock()
        self._state = ConnectionState.DISCONNECTED
        self._attempt = 0
        self._last_status_code: int | None = None
        self._last_error: str | None = None
        self._last_success_monotonic: float | None = None
        self._pending_reconciled_ids: list[str] = []
        self._stop_event = threading.Event()

    def _secrets(self) -> tuple[str, ...]:
        return tuple(s for s in (self._agent_token,) if s)

    def _auth_headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "User-Agent": "PoketBridge/0.1",
        }
        if self._agent_id and self._agent_token:
            headers["X-Aixion-Agent-Id"] = self._agent_id
            headers["X-Aixion-Agent-Token"] = self._agent_token
        return headers

    def snapshot(self) -> ConnectivitySnapshot:
        with self._lock:
            return ConnectivitySnapshot(
                state=self._state,
                endpoint_url=self.endpoint_url,
                attempt=self._attempt,
                last_status_code=self._last_status_code,
                last_error=self._last_error,
                last_success_monotonic=self._last_success_monotonic,
                pending_reconciled_ids=list(self._pending_reconciled_ids),
            )

    def cancel(self) -> None:
        self._stop_event.set()

    def _http_get_json(self, path: str, *, include_auth: bool = True) -> tuple[int, Any]:
        url = f"{self.endpoint_url.rstrip('/')}/{path.lstrip('/')}"
        headers = (
            self._auth_headers()
            if include_auth
            else {"Accept": "application/json", "User-Agent": "PoketBridge/0.1"}
        )
        req = urllib.request.Request(url, headers=headers, method="GET")
        opener = urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=self._ssl_context),
            _NoRedirectHandler(),
        )
        with opener.open(req, timeout=self.timeout_seconds) as resp:
            status = int(resp.status)
            raw = resp.read().decode("utf-8", errors="replace")
            return status, json.loads(raw) if raw.strip() else {}

    def probe_once(self) -> ProbeResult:
        """Probe `/health` and, when credentials are configured, reconcile state."""
        with self._lock:
            if self._state == ConnectionState.DISCONNECTED:
                self._state = ConnectionState.CONNECTING
            elif self._state in (ConnectionState.DEGRADED, ConnectionState.RECONNECTING):
                self._state = ConnectionState.RECONNECTING

        try:
            health_status, _ = self._http_get_json("/health", include_auth=False)
            if health_status != 200:
                return self._record_failure(
                    status_code=health_status,
                    error=f"Health probe returned HTTP {health_status}",
                )
            reconciled_ids: list[str] = []
            if self._agent_id and self._agent_token:
                # Authenticated probe against agent-scoped endpoint; read-only.
                auth_status, payload = self._http_get_json("/agents/me", include_auth=True)
                if auth_status in (401, 403):
                    return self._record_auth_required(
                        status_code=auth_status,
                        error=f"Authentication rejected (HTTP {auth_status})",
                    )
                if auth_status != 200:
                    return self._record_failure(
                        status_code=auth_status,
                        error=f"Authenticated probe returned HTTP {auth_status}",
                    )
                if isinstance(payload, dict) and isinstance(payload.get("pending_approvals"), list):
                    items = payload["pending_approvals"]
                    reconciled_ids = [
                        str(item["id"])
                        for item in items
                        if isinstance(item, dict) and item.get("id")
                    ]
                    if self._on_reconcile:
                        self._on_reconcile(items)
            with self._lock:
                self._state = ConnectionState.CONNECTED
                self._attempt = 0
                self._last_status_code = 200
                self._last_error = None
                self._last_success_monotonic = time.monotonic()
                self._pending_reconciled_ids = reconciled_ids
            return ProbeResult(ok=True, status_code=200)
        except urllib.error.HTTPError as exc:
            code = int(exc.code)
            if code in (401, 403):
                return self._record_auth_required(
                    status_code=code,
                    error=f"Authentication rejected (HTTP {code})",
                )
            return self._record_failure(status_code=code, error=f"HTTP error {code}")
        except ssl.SSLError as exc:
            return self._record_failure(
                status_code=None,
                error=f"TLS verification failed: {exc.__class__.__name__}",
                tls_error=True,
            )
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            msg = redact_diagnostic_text(str(exc), self._secrets())
            tls_err = "CERTIFICATE" in msg.upper() or "SSL" in msg.upper()
            return self._record_failure(
                status_code=None,
                error=msg[:240],
                tls_error=tls_err,
            )

    def _record_auth_required(self, *, status_code: int, error: str) -> ProbeResult:
        safe_error = redact_diagnostic_text(error, self._secrets())
        with self._lock:
            self._state = ConnectionState.AUTH_REQUIRED
            self._last_status_code = status_code
            self._last_error = safe_error
        return ProbeResult(
            ok=False, status_code=status_code, error=safe_error, auth_rejected=True
        )

    def _record_failure(
        self,
        *,
        status_code: int | None,
        error: str,
        tls_error: bool = False,
    ) -> ProbeResult:
        safe_error = redact_diagnostic_text(error, self._secrets())
        with self._lock:
            self._attempt += 1
            self._state = ConnectionState.DEGRADED
            self._last_status_code = status_code
            self._last_error = safe_error
        return ProbeResult(
            ok=False, status_code=status_code, error=safe_error, tls_error=tls_error
        )

    def wait_for_connection(
        self,
        *,
        max_attempts: int = 5,
        sleep_fn: Callable[[float], None] | None = None,
    ) -> ProbeResult:
        """Bounded retry loop with exponential backoff + jitter.

        Immediately halts without further retries if AUTH_REQUIRED (401/403),
        TLS failure, or cancellation occurs.
        """
        last = ProbeResult(ok=False, error="No attempts executed")
        for idx in range(max_attempts):
            if self._stop_event.is_set():
                return ProbeResult(ok=False, error="Cancelled")
            last = self.probe_once()
            if last.ok or last.auth_rejected or last.tls_error:
                return last
            if idx + 1 < max_attempts:
                delay = self.backoff.delay_for_attempt(idx)
                if sleep_fn is not None:
                    sleep_fn(delay)
                elif self._stop_event.wait(delay):
                    return ProbeResult(ok=False, error="Cancelled")
                with self._lock:
                    self._state = ConnectionState.RECONNECTING
        return last
