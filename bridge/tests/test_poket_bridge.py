"""Tests for headless Poket Bridge (stdlib-only, zero pip deps)."""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

BRIDGE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BRIDGE_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from bridge import poket_bridge  # noqa: E402

SCRIPT = str(BRIDGE_DIR / "poket_bridge.py")


def test_detect_outputs_all_four_categories_honestly():
    proc = subprocess.run(
        [sys.executable, SCRIPT, "detect"],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(proc.stdout)
    assert payload["signed"] is False
    assert payload["notarized"] is False
    assert payload["channel"] == "dev-unsigned"
    assert payload["global_configs_modified"] is False
    assert set(payload["categories"]) == {
        "cli_integration",
        "desktop_gui_integration",
        "ide_extension_integration",
        "managed_session",
    }
    for tool_name in ("codex", "agy", "claude"):
        tool = payload["tools"][tool_name]
        for cat in payload["categories"]:
            assert cat in tool
        assert tool["desktop_gui_integration"]["status"] == "unsupported_by_default"
        assert tool["desktop_gui_integration"]["supported"] is False
        assert "do not assume" in tool["desktop_gui_integration"]["notes"]


def test_hook_install_rejects_missing_consent_fail_closed(tmp_path: Path):
    hooks_file = tmp_path / ".agents" / "hooks.json"
    proc = subprocess.run(
        [
            sys.executable,
            SCRIPT,
            "hook-install",
            "--provider",
            "antigravity",
            "--workspace",
            str(tmp_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode != 0
    assert "consent" in proc.stderr.lower()
    assert not hooks_file.exists()


def test_hook_install_creates_backup_and_preserves_existing_entries(tmp_path: Path):
    codex_dir = tmp_path / ".codex"
    codex_dir.mkdir()
    hooks_path = codex_dir / "hooks.json"
    # Intentionally irregular formatting to verify byte-for-byte backup & restore.
    original_bytes = b'{\n   "customKey":  "keep-me",\n   "hooks": {"PermissionRequest": [{"matcher": "bash", "hooks": [{"type": "command", "command": "echo hi"}]}]}\n}\n'
    hooks_path.write_bytes(original_bytes)

    proc = subprocess.run(
        [
            sys.executable,
            SCRIPT,
            "hook-install",
            "--provider",
            "codex",
            "--workspace",
            str(tmp_path),
            "--consent",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    result = json.loads(proc.stdout)
    assert result["status"] == "installed"
    assert result["backup_path"] is not None
    backup_path = Path(result["backup_path"])
    assert backup_path.exists()
    assert ".bak." in backup_path.name
    assert backup_path.read_bytes() == original_bytes

    updated = json.loads(hooks_path.read_text(encoding="utf-8"))
    assert updated["customKey"] == "keep-me"
    entries = updated["hooks"]["PermissionRequest"]
    assert len(entries) == 2
    assert entries[0]["matcher"] == "bash"


def test_uninstall_restores_original_config_byte_for_byte(tmp_path: Path):
    agents_dir = tmp_path / ".agents"
    agents_dir.mkdir()
    hooks_path = agents_dir / "hooks.json"
    original_bytes = b'{\n  "my-existing-hook":  { "PreToolUse": [] }\n}\r\n'
    hooks_path.write_bytes(original_bytes)

    install_proc = subprocess.run(
        [
            sys.executable,
            SCRIPT,
            "hook-install",
            "--provider",
            "antigravity",
            "--workspace",
            str(tmp_path),
            "--consent",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert install_proc.returncode == 0
    assert hooks_path.read_bytes() != original_bytes

    uninstall_proc = subprocess.run(
        [
            sys.executable,
            SCRIPT,
            "uninstall",
            "--provider",
            "antigravity",
            "--workspace",
            str(tmp_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    result = json.loads(uninstall_proc.stdout)
    assert result["status"] == "uninstalled"
    assert result["results"][0]["action"] == "restored_backup"
    assert hooks_path.read_bytes() == original_bytes


def test_uninstall_without_backup_removes_only_poket_hooks(tmp_path: Path):
    agents_dir = tmp_path / ".agents"
    agents_dir.mkdir()
    hooks_path = agents_dir / "hooks.json"
    data = {
        "unrelated-hook": {"PreToolUse": []},
        poket_bridge.ANTIGRAVITY_ENTRY_KEY: {"PreToolUse": [{"matcher": "*", "hooks": []}]},
    }
    hooks_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    result = poket_bridge.uninstall_hooks(tmp_path, provider="antigravity")
    assert result["results"][0]["action"] == "removed_poket_only"
    after = json.loads(hooks_path.read_text(encoding="utf-8"))
    assert "unrelated-hook" in after
    assert poket_bridge.ANTIGRAVITY_ENTRY_KEY not in after


def test_refuses_global_codex_and_gemini_paths():
    home = Path.home()
    for forbidden in (home / ".codex", home / ".gemini"):
        with pytest.raises(ValueError, match="Refusing to modify global agent config"):
            poket_bridge._reject_global_config_workspace(forbidden)


def test_serve_loopback_and_rejects_non_loopback():
    with pytest.raises(ValueError, match="non-loopback"):
        poket_bridge.create_server(host="0.0.0.0", port=0)

    server = poket_bridge.create_server(host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address[:2]
        base = f"http://{host}:{port}"

        with urllib.request.urlopen(f"{base}/", timeout=3) as resp:
            assert resp.status == 200
            html_body = resp.read().decode("utf-8")
            assert "UNSIGNED DEVELOPMENT BUILD" in html_body
            assert "/agents/pairing-codes" in html_body

        with urllib.request.urlopen(f"{base}/api/status", timeout=3) as resp:
            status_body = json.loads(resp.read().decode("utf-8"))
            assert status_body["signed"] is False
            assert status_body["notarized"] is False
            assert status_body["channel"] == "dev-unsigned"

        req = urllib.request.Request(
            f"{base}/api/pairing-codes/request",
            data=json.dumps({"consent": False, "provider": "CODEX"}).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with pytest.raises(urllib.error.HTTPError) as exc_info:
            urllib.request.urlopen(req, timeout=3)
        assert exc_info.value.code == 400
    finally:
        server.shutdown()
        server.server_close()
