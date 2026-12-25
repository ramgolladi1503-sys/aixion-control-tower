"""Adversarial & contract tests for bridge.desktop_onboarding (v1.57).

All tests use isolated tmp_path directories and fake HOME — never real
~/.codex, ~/.claude, ~/.gemini, or ~/Library/Application Support/Claude.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import pytest

from bridge import desktop_onboarding as ob


def _cmd(app: str) -> str:
    return f"/usr/bin/python3 /opt/poket/integrations/{app}/{ob.POKET_HOOK_MARKERS[app]}"


@pytest.mark.parametrize("app", ["antigravity", "claude", "codex"])
def test_fresh_plan_install_status_uninstall_lifecycle(tmp_path: Path, app: str) -> None:
    ws = tmp_path / f"ws_{app}"
    ws.mkdir()

    # Plan is read-only
    p = ob.plan(app, ws, home=tmp_path)
    assert p.state == "NEEDS_CONSENT"
    assert p.target_exists is False
    assert not Path(p.target_path).exists()

    # Consent required
    with pytest.raises(ob.OnboardingError) as exc:
        ob.install(app, ws, consent_granted=False, hook_command=_cmd(app), home=tmp_path)
    assert exc.value.state == "NEEDS_CONSENT"

    # Install
    res = ob.install(app, ws, consent_granted=True, hook_command=_cmd(app), home=tmp_path)
    assert res.changed is True
    assert res.post_sha256 is not None
    expected_state = "NEEDS_VENDOR_TRUST" if app == "codex" else "INSTALLED_UNVERIFIED"
    assert res.state == expected_state
    assert ob.status(app, ws, home=tmp_path) == expected_state

    # File permissions must be 0600
    assert (Path(res.target_path).stat().st_mode & 0o777) == 0o600

    # Idempotent repeat install
    res2 = ob.install(app, ws, consent_granted=True, hook_command=_cmd(app), home=tmp_path)
    assert res2.changed is False

    # Never report CONNECTED_VERIFIED from local file presence alone
    assert ob.status(app, ws, home=tmp_path) != "CONNECTED_VERIFIED"

    # Uninstall removes Poket file completely when empty
    un = ob.uninstall(app, ws, home=tmp_path)
    assert un.changed is True
    assert un.state == "DISCONNECTED"
    assert not Path(res.target_path).exists()

    # Idempotent repeat uninstall
    un2 = ob.uninstall(app, ws, home=tmp_path)
    assert un2.changed is False
    assert un2.state == "DISCONNECTED"


def test_preserves_unrelated_user_hooks_on_install_and_uninstall(tmp_path: Path) -> None:
    ws = tmp_path / "ws_shared"
    hook_file = ws / ".claude" / "settings.json"
    hook_file.parent.mkdir(parents=True)
    user_entry = {"matcher": "Read", "hooks": [{"type": "command", "command": "/usr/local/bin/my-linter"}]}
    hook_file.write_text(json.dumps({"hooks": {"PreToolUse": [user_entry]}}, indent=2) + "\n", encoding="utf-8")

    ob.install("claude", ws, consent_granted=True, hook_command=_cmd("claude"), home=tmp_path)
    installed = json.loads(hook_file.read_text(encoding="utf-8"))
    assert len(installed["hooks"]["PreToolUse"]) == 2
    assert installed["hooks"]["PreToolUse"][0] == user_entry

    ob.uninstall("claude", ws, home=tmp_path)
    after = json.loads(hook_file.read_text(encoding="utf-8"))
    assert after == {"hooks": {"PreToolUse": [user_entry]}}


def test_refuses_forbidden_global_config_roots_and_symlinks(tmp_path: Path) -> None:
    for rel in (".codex", ".gemini", ".claude", "Library/Application Support/Claude"):
        with pytest.raises(ob.OnboardingError) as exc:
            ob.plan("antigravity", tmp_path / rel, home=tmp_path)
        assert exc.value.state == "CONFLICT"

    real_dir = tmp_path / "real"
    real_dir.mkdir()
    link = tmp_path / "sym_ws"
    os.symlink(real_dir, link)
    with pytest.raises(ob.OnboardingError) as exc:
        ob.plan("antigravity", link, home=tmp_path)
    assert exc.value.state == "CONFLICT"


def test_malformed_json_and_concurrent_modification_fail_closed(tmp_path: Path) -> None:
    ws = tmp_path / "ws_bad"
    target = ws / ".codex" / "hooks.json"
    target.parent.mkdir(parents=True)
    target.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(ob.OnboardingError) as exc:
        ob.install("codex", ws, consent_granted=True, hook_command=_cmd("codex"), home=tmp_path)
    assert exc.value.state == "CONFLICT"
    assert ob.status("codex", ws, home=tmp_path) == "CONFLICT"

    # Concurrent edit SHA mismatch
    ws2 = tmp_path / "ws_race"
    t2 = ws2 / ".agents" / "hooks.json"
    t2.parent.mkdir(parents=True)
    t2.write_text("{}\n", encoding="utf-8")
    with pytest.raises(ob.OnboardingError) as exc2:
        ob.install(
            "antigravity",
            ws2,
            consent_granted=True,
            hook_command=_cmd("antigravity"),
            expected_sha256="0" * 64,
            home=tmp_path,
        )
    assert exc2.value.state == "CONFLICT"


def test_embedded_secret_in_hook_command_is_rejected(tmp_path: Path) -> None:
    ws = tmp_path / "ws_sec"
    ws.mkdir()
    with pytest.raises(ob.OnboardingError, match="secret"):
        ob.install(
            "claude",
            ws,
            consent_granted=True,
            hook_command="TOKEN=abc123 /usr/bin/python3 aixion_claude_hook.py",
            home=tmp_path,
        )


def test_claude_classic_chat_mcp_surface_is_unsupported(tmp_path: Path) -> None:
    ws = tmp_path / "ws_claude_chat"
    ws.mkdir()
    p = ob.plan("claude", ws, surface="classic_chat_mcp", home=tmp_path)
    assert p.state == "UNSUPPORTED"
    assert ob.status("claude", ws, surface="classic_chat_mcp", home=tmp_path) == "UNSUPPORTED"
    with pytest.raises(ob.OnboardingError) as exc:
        ob.install(
            "claude",
            ws,
            consent_granted=True,
            hook_command=_cmd("claude"),
            surface="classic_chat_mcp",
            home=tmp_path,
        )
    assert exc.value.state == "UNSUPPORTED"


def test_codex_remains_needs_vendor_trust_until_explicit_confirmation(tmp_path: Path) -> None:
    ws = tmp_path / "ws_codex_trust"
    ws.mkdir()
    ob.install("codex", ws, consent_granted=True, hook_command=_cmd("codex"), home=tmp_path)
    assert ob.status("codex", ws, vendor_trust_confirmed=False, live_verified=True, home=tmp_path) == "NEEDS_VENDOR_TRUST"
    assert ob.status("codex", ws, vendor_trust_confirmed=True, live_verified=False, home=tmp_path) == "INSTALLED_UNVERIFIED"
    assert ob.status("codex", ws, vendor_trust_confirmed=True, live_verified=True, home=tmp_path) == "CONNECTED_VERIFIED"
