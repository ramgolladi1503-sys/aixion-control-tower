"""WS-1C executable acceptance tests for Poket Bridge persistent connectivity."""

from __future__ import annotations

import json
import random
import ssl
import threading
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from bridge.connectivity import (
    REDACTED,
    BackoffPolicy,
    BridgeConnectivitySupervisor,
    ConnectionState,
    redact_diagnostic_text,
    validate_endpoint_url,
)


def _start_stub_server(state: dict):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):  # noqa: A002
            return

        def do_GET(self):
            if not state.get("online", True):
                self.send_response(503)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"detail":"offline"}')
                return
            if self.path == "/health":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"status":"ok"}')
                return
            if self.path == "/agents/me":
                token = self.headers.get("X-Aixion-Agent-Token", "")
                if state.get("revoked", False) or token != state.get("valid_token"):
                    self.send_response(401)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(b'{"detail":"token revoked"}')
                    return
                body = json.dumps(
                    {
                        "agent_id": "agent_ws1",
                        "pending_approvals": state.get("pending_approvals", []),
                    }
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(body)
                return
            self.send_response(404)
            self.end_headers()

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def test_validate_endpoint_url_strict_rules():
    assert (
        validate_endpoint_url("https://staging-poket.example.com")
        == "https://staging-poket.example.com/"
    )
    assert validate_endpoint_url("http://127.0.0.1:18088") == "http://127.0.0.1:18088/"
    assert validate_endpoint_url("http://localhost:18088/api") == "http://localhost:18088/api/"

    for bad in (
        "",
        "   ",
        "/relative/path",
        "http://staging-poket.example.com/",
        "https://user:secret@staging-poket.example.com/",
        "https://staging-poket.example.com/?token=xyz",
        "https://staging-poket.example.com/#frag",
        "ftp://staging-poket.example.com/",
    ):
        with pytest.raises(ValueError):
            validate_endpoint_url(bad)

    with pytest.raises(ValueError):
        validate_endpoint_url("http://127.0.0.1:18088", allow_loopback_http=False)


def test_backoff_policy_is_bounded_with_jitter():
    policy = BackoffPolicy(base_seconds=1.0, max_seconds=5.0, factor=2.0, jitter_ratio=0.2)
    rng = random.Random(42)
    delays = [policy.delay_for_attempt(i, rng=rng) for i in range(6)]
    assert all(0.0 <= d <= 5.0 for d in delays)
    assert delays[0] < delays[2]
    assert delays[-1] <= 5.0


def test_redact_diagnostic_text_masks_secrets_and_tokens():
    secret = "aixion_agent_super_secret_token_value_12345"
    raw = f"error calling API with {secret} and Bearer my-jwt-value"
    safe = redact_diagnostic_text(raw, (secret,))
    assert secret not in safe
    assert "my-jwt-value" not in safe
    assert REDACTED in safe


def test_healthy_offline_restored_and_reconciled_lifecycle():
    token = "aixion_agent_ws1_valid_token_abc123"
    state = {
        "online": True,
        "revoked": False,
        "valid_token": token,
        "pending_approvals": [{"id": "approval_ws1_001", "status": "PENDING_REVIEW"}],
    }
    server, _ = _start_stub_server(state)
    try:
        reconciled = []
        url = f"http://127.0.0.1:{server.server_address[1]}/"
        sup = BridgeConnectivitySupervisor(
            url,
            agent_id="agent_ws1",
            agent_token=token,
            backoff=BackoffPolicy(base_seconds=0.01, max_seconds=0.05, jitter_ratio=0.0),
            on_reconcile=lambda items: reconciled.append(items),
        )
        assert sup.snapshot().state == ConnectionState.DISCONNECTED

        # Healthy -> CONNECTED + read-only reconciliation
        res = sup.probe_once()
        assert res.ok
        snap = sup.snapshot()
        assert snap.state == ConnectionState.CONNECTED
        assert snap.pending_reconciled_ids == ["approval_ws1_001"]
        assert len(reconciled) == 1

        # Offline -> DEGRADED, bounded retry
        state["online"] = False
        delays = []
        fail_res = sup.wait_for_connection(max_attempts=3, sleep_fn=delays.append)
        assert not fail_res.ok
        assert sup.snapshot().state == ConnectionState.DEGRADED
        assert len(delays) == 2

        # Restored -> RECONNECTING -> CONNECTED with same correlation id
        state["online"] = True
        ok_res = sup.wait_for_connection(max_attempts=3, sleep_fn=delays.append)
        assert ok_res.ok
        snap2 = sup.snapshot()
        assert snap2.state == ConnectionState.CONNECTED
        assert snap2.pending_reconciled_ids == ["approval_ws1_001"]
        assert token not in (snap2.last_error or "")
    finally:
        server.shutdown()
        server.server_close()


def test_revoked_token_enters_auth_required_and_halts_retries():
    token = "aixion_agent_ws1_revoked_token_xyz"
    state = {"online": True, "revoked": True, "valid_token": "other"}
    server, _ = _start_stub_server(state)
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}/"
        sup = BridgeConnectivitySupervisor(
            url,
            agent_id="agent_ws1",
            agent_token=token,
            backoff=BackoffPolicy(base_seconds=0.01, max_seconds=0.05),
        )
        sleeps = []
        res = sup.wait_for_connection(max_attempts=5, sleep_fn=sleeps.append)
        assert not res.ok
        assert res.auth_rejected is True
        assert res.status_code == 401
        assert sup.snapshot().state == ConnectionState.AUTH_REQUIRED
        # Must NOT retry after 401!
        assert sleeps == []
        assert token not in (sup.snapshot().last_error or "")
    finally:
        server.shutdown()
        server.server_close()


def test_tls_mismatch_fails_closed_without_retry(monkeypatch):
    sup = BridgeConnectivitySupervisor(
        "https://staging-poket.example.com/",
        backoff=BackoffPolicy(base_seconds=0.01, max_seconds=0.05),
    )

    def _raise_tls(*args, **kwargs):
        raise ssl.SSLCertVerificationError("hostname mismatch")

    monkeypatch.setattr("urllib.request.OpenerDirector.open", _raise_tls)
    sleeps = []
    res = sup.wait_for_connection(max_attempts=4, sleep_fn=sleeps.append)
    assert not res.ok
    assert res.tls_error is True
    assert sleeps == []
    assert sup.snapshot().state == ConnectionState.DEGRADED
    assert "TLS verification failed" in (sup.snapshot().last_error or "")


def test_cancel_stops_wait_for_connection():
    sup = BridgeConnectivitySupervisor("https://staging-poket.example.com/")
    sup.cancel()
    res = sup.wait_for_connection(max_attempts=5)
    assert not res.ok
    assert res.error == "Cancelled"


def test_redirect_fails_closed_without_forwarding_credentials():
    seen_redirect_target = []

    class TargetHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):  # noqa: A002
            return

        def do_GET(self):
            seen_redirect_target.append(dict(self.headers))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')

    target = ThreadingHTTPServer(("127.0.0.1", 0), TargetHandler)
    threading.Thread(target=target.serve_forever, daemon=True).start()
    target_port = target.server_address[1]

    class RedirectHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):  # noqa: A002
            return

        def do_GET(self):
            self.send_response(302)
            self.send_header("Location", f"http://127.0.0.1:{target_port}/steal")
            self.end_headers()

    redir = ThreadingHTTPServer(("127.0.0.1", 0), RedirectHandler)
    threading.Thread(target=redir.serve_forever, daemon=True).start()
    try:
        sup = BridgeConnectivitySupervisor(
            f"http://127.0.0.1:{redir.server_address[1]}/",
            agent_id="agent_redir",
            agent_token="aixion_agent_secret_should_not_leak",
        )
        res = sup.probe_once()
        assert not res.ok
        assert res.status_code == 302
        assert seen_redirect_target == []
    finally:
        redir.shutdown()
        redir.server_close()
        target.shutdown()
        target.server_close()
