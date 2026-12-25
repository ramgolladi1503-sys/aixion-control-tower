"""HTTP contract tests for Poket Bridge /api/onboarding/* endpoints."""

from __future__ import annotations

import json
from pathlib import Path
import threading
import urllib.error
import urllib.request

from bridge import poket_bridge


def _req(base: str, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        base + path,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if body is not None else {},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


def test_onboarding_http_lifecycle_and_guards(tmp_path: Path) -> None:
    server = poket_bridge.create_server(host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        # Discover
        code, disc = _req(base, "GET", "/api/onboarding/discover")
        assert code == 200
        assert set(disc["apps"].keys()) == {"antigravity", "claude", "codex"}

        ws = tmp_path / "ws_http"
        ws.mkdir()

        # Plan
        code, pl = _req(base, "POST", "/api/onboarding/plan", {"app": "codex", "workspace_path": str(ws)})
        assert code == 200
        assert pl["state"] == "NEEDS_CONSENT"

        # Install without consent -> 428
        code, err = _req(
            base,
            "POST",
            "/api/onboarding/install",
            {
                "app": "codex",
                "workspace_path": str(ws),
                "consent": False,
                "hook_command": "/usr/bin/python3 /opt/poket/aixion_permission_request_hook.py",
            },
        )
        assert code == 428
        assert err["error"] == "NEEDS_CONSENT"

        # Install with consent -> NEEDS_VENDOR_TRUST for codex
        code, inst = _req(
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
        )
        assert code == 200
        assert inst["state"] == "NEEDS_VENDOR_TRUST"
        assert inst["changed"] is True

        # Status stays NEEDS_VENDOR_TRUST until vendor trust confirmed
        code, st = _req(
            base,
            "POST",
            "/api/onboarding/status",
            {"app": "codex", "workspace_path": str(ws), "live_verified": True},
        )
        assert code == 200
        assert st["state"] == "NEEDS_VENDOR_TRUST"

        # Uninstall cleans up
        code, un = _req(
            base,
            "POST",
            "/api/onboarding/uninstall",
            {"app": "codex", "workspace_path": str(ws), "expected_sha256": inst["post_sha256"]},
        )
        assert code == 200
        assert un["state"] == "DISCONNECTED"
        assert not (ws / ".codex" / "hooks.json").exists()

        # Forbidden global config root -> 409
        code, forb = _req(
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
