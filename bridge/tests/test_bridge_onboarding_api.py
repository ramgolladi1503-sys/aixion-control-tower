"""HTTP security & contract tests for Poket Bridge /api/onboarding/* endpoints & UI."""

from __future__ import annotations

import json
from pathlib import Path
import re
import threading
import urllib.error
import urllib.request

from bridge import poket_bridge


def _req(
    base: str,
    method: str,
    path: str,
    body: dict | None = None,
    extra_headers: dict[str, str] | None = None,
) -> tuple[int, dict | str, dict[str, str]]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers: dict[str, str] = {}
    if body is not None:
        headers["Content-Type"] = "application/json"
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(base + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read().decode("utf-8")
            ct = r.headers.get("Content-Type", "")
            parsed = json.loads(raw) if "application/json" in ct else raw
            return r.status, parsed, dict(r.headers.items())
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        ct = e.headers.get("Content-Type", "")
        parsed = json.loads(raw) if "application/json" in ct else raw
        return e.code, parsed, dict(e.headers.items())


def test_onboarding_ui_headers_csrf_and_security_guards(tmp_path: Path) -> None:
    server = poket_bridge.create_server(host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        # 1. Fetch UI & extract server-issued CSRF token
        code, page, hdrs = _req(base, "GET", "/")
        assert code == 200
        assert "Connect Desktop Apps" in page
        assert "Code tab local sessions only" in page
        assert hdrs.get("X-Frame-Options") == "DENY"
        assert hdrs.get("X-Content-Type-Options") == "nosniff"
        assert "Content-Security-Policy" in hdrs
        assert "Access-Control-Allow-Origin" not in hdrs
        m = re.search(r'<meta name="poket-csrf" content="([^"]+)"', page)
        assert m, "Missing server-issued CSRF meta tag"
        csrf = m.group(1)

        ws = tmp_path / "ws_http"
        ws.mkdir()

        # 2. Attack: missing CSRF on install & uninstall -> 403
        for ep in ("/api/onboarding/install", "/api/onboarding/uninstall"):
            c, err, _ = _req(base, "POST", ep, {"app": "codex", "workspace_path": str(ws), "consent": True})
            assert c == 403
            assert err["error"] == "invalid_or_missing_csrf"

        # 3. Attack: invalid CSRF -> 403
        c, err, _ = _req(
            base,
            "POST",
            "/api/onboarding/install",
            {"app": "codex", "workspace_path": str(ws), "consent": True, "hook_command": "x"},
            extra_headers={"X-Poket-CSRF": "wrong_token"},
        )
        assert c == 403
        assert err["error"] == "invalid_or_missing_csrf"

        # 4. Attack: cross-origin Origin header -> 403
        c, err, _ = _req(
            base,
            "POST",
            "/api/onboarding/plan",
            {"app": "codex", "workspace_path": str(ws)},
            extra_headers={"Origin": "https://evil.example.com"},
        )
        assert c == 403
        assert err["error"] == "forbidden_origin_host_or_client"

        # 5. Attack: forged Host header (DNS rebinding) -> 403
        c, err, _ = _req(
            base,
            "GET",
            "/api/onboarding/discover",
            extra_headers={"Host": "attacker.example.com"},
        )
        assert c == 403
        assert err["error"] == "forbidden_host_or_client"

        # 6. Full valid lifecycle with CSRF token
        code, disc, _ = _req(base, "GET", "/api/onboarding/discover")
        assert code == 200
        assert set(disc["apps"].keys()) == {"antigravity", "claude", "codex"}

        code, pl, _ = _req(base, "POST", "/api/onboarding/plan", {"app": "codex", "workspace_path": str(ws)})
        assert code == 200
        assert pl["state"] == "NEEDS_CONSENT"

        # No consent -> 428 even with valid CSRF
        code, err, _ = _req(
            base,
            "POST",
            "/api/onboarding/install",
            {
                "app": "codex",
                "workspace_path": str(ws),
                "consent": False,
                "hook_command": "/usr/bin/python3 /opt/poket/aixion_permission_request_hook.py",
            },
            extra_headers={"X-Poket-CSRF": csrf},
        )
        assert code == 428
        assert err["error"] == "NEEDS_CONSENT"

        # Install with consent + CSRF -> NEEDS_VENDOR_TRUST for codex
        code, inst, _ = _req(
            base,
            "POST",
            "/api/onboarding/install",
            {
                "app": "codex",
                "workspace_path": str(ws),
                "consent": True,
                "hook_command": "/usr/bin/python3 /opt/poket/aixion_permission_request_hook.py",
                "expected_sha256": pl["pre_sha256"],
            },
            extra_headers={"X-Poket-CSRF": csrf},
        )
        assert code == 200
        assert inst["state"] == "NEEDS_VENDOR_TRUST"

        # Status stays NEEDS_VENDOR_TRUST even with live_verified=True
        code, st, _ = _req(
            base,
            "POST",
            "/api/onboarding/status",
            {"app": "codex", "workspace_path": str(ws), "live_verified": True},
        )
        assert code == 200
        assert st["state"] == "NEEDS_VENDOR_TRUST"

        # Uninstall with CSRF cleans up
        code, un, _ = _req(
            base,
            "POST",
            "/api/onboarding/uninstall",
            {"app": "codex", "workspace_path": str(ws), "expected_sha256": inst["post_sha256"]},
            extra_headers={"X-Poket-CSRF": csrf},
        )
        assert code == 200
        assert un["state"] == "DISCONNECTED"
        assert not (ws / ".codex" / "hooks.json").exists()

        # Forbidden global config root -> 409
        code, forb, _ = _req(
            base,
            "POST",
            "/api/onboarding/plan",
            {"app": "antigravity", "workspace_path": str(Path.home() / ".gemini")},
        )
        assert code == 409
        assert forb["error"] == "CONFLICT"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
