"""Stateless Control Tower API client for the B03 desktop companion.

Uses the existing Control Tower backend as the single decision authority.
Never stores, caches, or resolves decisions locally.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urlsplit


class CompanionError(Exception):
    """Structured error returned from the backend or validation check."""

    def __init__(self, status: int, detail: str) -> None:
        self.status = status
        self.detail = detail
        super().__init__(f"HTTP {status}: {detail}")


def validate_api_base(url: str) -> str:
    cleaned = url.strip().rstrip("/")
    parsed = urlsplit(cleaned)
    local_http = parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "localhost", "::1"}
    https = parsed.scheme == "https" and bool(parsed.hostname)
    if (
        not (local_http or https)
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("API base URL must be HTTPS or loopback HTTP without credentials, query, or fragment.")
    return cleaned


class DesktopCompanionClient:
    """Thin authenticated reviewer client targeting Control Tower."""

    def __init__(self, api_base_url: str, access_token: str, *, timeout: float = 10.0) -> None:
        self.api_base_url = validate_api_base(api_base_url)
        token = access_token.strip()
        if not token:
            raise ValueError("access_token is required")
        self._access_token = token
        self.timeout = timeout

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(
            f"{self.api_base_url}{path}",
            data=data,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._access_token}",
            },
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw)
                detail = str(parsed.get("detail", raw)) if isinstance(parsed, dict) else raw
            except ValueError:
                detail = raw or exc.reason
            raise CompanionError(exc.code, detail) from exc

    def list_approvals(self) -> list[dict[str, Any]]:
        result = self._request("GET", "/approvals")
        if not isinstance(result, list):
            raise CompanionError(502, "Unexpected /approvals response shape")
        return result

    def get_approval(self, approval_id: str) -> dict[str, Any]:
        result = self._request("GET", f"/approvals/{approval_id}")
        if not isinstance(result, dict):
            raise CompanionError(502, "Unexpected /approvals/{id} response shape")
        return result

    def decide_approval(
        self,
        approval_id: str,
        *,
        decision: str,
        review_fingerprint: str,
        reason: str = "",
        confirmed_review: bool = False,
    ) -> dict[str, Any]:
        normalized = decision.strip().lower()
        if normalized not in {"approve", "deny"}:
            raise ValueError("decision must be 'approve' or 'deny'")
        fp = review_fingerprint.strip()
        if not fp:
            raise ValueError("review_fingerprint is required from the reviewed snapshot")
        if normalized == "approve" and not confirmed_review:
            raise ValueError("Explicit review confirmation is required before approving")
        result = self._request(
            "POST",
            f"/approvals/{approval_id}/decision",
            {
                "decision": normalized,
                "reason": reason.strip() or f"Desktop companion {normalized}",
                "review_fingerprint": fp,
            },
        )
        if not isinstance(result, dict):
            raise CompanionError(502, "Unexpected decision response shape")
        return result
