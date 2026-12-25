"""Unit tests for v1.58.1 packaged hook command generation."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shlex
import stat

import pytest

from bridge import desktop_onboarding as onboarding


def _make_fake_runtime(root: Path, *, include_adapters: bool = True) -> Path:
    launcher = root / "bin" / "poket-bridge"
    py = root / "runtime" / "bin" / "python3"
    launcher.parent.mkdir(parents=True, exist_ok=True)
    py.parent.mkdir(parents=True, exist_ok=True)
    launcher.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    py.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    os.chmod(launcher, stat.S_IRWXU)
    os.chmod(py, stat.S_IRWXU)
    if include_adapters:
        for rel in onboarding.ADAPTER_HOOK_SCRIPTS.values():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("print('ok')\n", encoding="utf-8")
    return root


@pytest.mark.parametrize("app", ["antigravity", "claude", "codex"])
def test_build_hook_command_all_three_adapters(tmp_path: Path, app: str) -> None:
    rt = _make_fake_runtime(tmp_path / "pkg")
    cmd, meta = onboarding.build_hook_command(app, runtime_root=rt, require_available=True)
    assert cmd is not None
    assert "/usr/bin/python3" not in cmd
    assert ".venvs" not in cmd
    assert "poket-p0-m1-wt" not in cmd
    assert shlex.split(cmd) == [str((rt / "bin" / "poket-bridge").resolve()), "hook", app]
    assert meta["runtime_available"] is True
    assert meta["installed_pkg_verified"] is False


def test_build_hook_command_quotes_spaces_safely(tmp_path: Path) -> None:
    rt = _make_fake_runtime(tmp_path / "Poket App With Spaces")
    cmd, meta = onboarding.build_hook_command("codex", runtime_root=rt, require_available=True)
    assert cmd is not None
    assert meta["runtime_available"] is True
    argv = shlex.split(cmd)
    assert argv == [str((rt / "bin" / "poket-bridge").resolve()), "hook", "codex"]
    assert "'" in cmd or "\\ " in cmd


def test_build_hook_command_fails_closed_when_launcher_missing(tmp_path: Path) -> None:
    empty = tmp_path / "missing"
    empty.mkdir()
    with pytest.raises(onboarding.OnboardingError) as exc_info:
        onboarding.build_hook_command("antigravity", runtime_root=empty, require_available=True)
    assert exc_info.value.state == "CONFLICT"
    assert "/usr/bin/python3" in str(exc_info.value)


def test_build_hook_command_fails_closed_when_adapter_script_missing(tmp_path: Path) -> None:
    rt = _make_fake_runtime(tmp_path / "pkg_no_adapters", include_adapters=False)
    with pytest.raises(onboarding.OnboardingError) as exc_info:
        onboarding.build_hook_command("claude", runtime_root=rt, require_available=True)
    assert exc_info.value.state == "CONFLICT"


def test_build_hook_command_rejects_unsupported_app(tmp_path: Path) -> None:
    rt = _make_fake_runtime(tmp_path / "pkg")
    with pytest.raises(onboarding.OnboardingError) as exc_info:
        onboarding.build_hook_command("unknown_app", runtime_root=rt, require_available=True)
    assert exc_info.value.state == "UNSUPPORTED"


def test_install_status_uninstall_recognizes_packaged_subcommand(tmp_path: Path) -> None:
    rt = _make_fake_runtime(tmp_path / "pkg")
    ws = tmp_path / "ws"
    ws.mkdir()
    fake_home = tmp_path / "home"
    fake_home.mkdir()

    for app in ("antigravity", "claude", "codex"):
        cmd, _ = onboarding.build_hook_command(app, runtime_root=rt, require_available=True)
        assert cmd is not None
        res = onboarding.install(
            app,
            ws,
            consent_granted=True,
            hook_command=cmd,
            home=fake_home,
        )
        assert res.changed is True
        expected_state = "NEEDS_VENDOR_TRUST" if app == "codex" else "INSTALLED_UNVERIFIED"
        assert res.state == expected_state
        assert onboarding.status(app, ws, home=fake_home) == expected_state
        # Confirm file actually stores packaged command, never /usr/bin/python3
        raw = Path(res.target_path).read_text(encoding="utf-8")
        assert "/usr/bin/python3" not in raw
        assert f"hook {app}" in raw
        # Idempotent repeat
        res2 = onboarding.install(
            app,
            ws,
            consent_granted=True,
            hook_command=cmd,
            home=fake_home,
        )
        assert res2.changed is False
        # Clean uninstall
        res3 = onboarding.uninstall(app, ws, home=fake_home)
        assert res3.state == "DISCONNECTED"
        assert onboarding.status(app, ws, home=fake_home) == "NOT_INSTALLED"


def test_unrelated_hook_preserved_with_packaged_subcommand(tmp_path: Path) -> None:
    rt = _make_fake_runtime(tmp_path / "pkg")
    ws = tmp_path / "ws"
    (ws / ".codex").mkdir(parents=True)
    hooks_file = ws / ".codex" / "hooks.json"
    hooks_file.write_text(
        json.dumps({"hooks": {"PermissionRequest": [{"matcher": "*", "hooks": [{"type": "command", "command": "echo keep-me"}]}]}}),
        encoding="utf-8",
    )
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    cmd, _ = onboarding.build_hook_command("codex", runtime_root=rt, require_available=True)
    assert cmd is not None
    onboarding.install("codex", ws, consent_granted=True, hook_command=cmd, home=fake_home)
    onboarding.uninstall("codex", ws, home=fake_home)
    remaining = hooks_file.read_text(encoding="utf-8")
    assert "echo keep-me" in remaining
    assert "poket-bridge" not in remaining


def test_claude_hook_without_config_fails_closed_exit_0(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    import io
    from integrations.claude import aixion_claude_hook as ch

    monkeypatch.delenv("AIXION_CLAUDE_CONFIG", raising=False)
    monkeypatch.delenv("AIXION_HOOK_CONFIG", raising=False)
    monkeypatch.setattr(
        "sys.stdin",
        type("FakeStdin", (), {"buffer": io.BytesIO(b'{"hook_event_name":"PreToolUse","tool_name":"Write","session_id":"s1"}')})(),
    )
    rc = ch.main([])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["hookSpecificOutput"]["hookEventName"] == "PreToolUse"
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert "ClaudeHookError" in out["hookSpecificOutput"]["permissionDecisionReason"]


def test_claude_hook_malformed_stdin_and_permission_request_event(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    import io
    from integrations.claude import aixion_claude_hook as ch

    monkeypatch.delenv("AIXION_CLAUDE_CONFIG", raising=False)
    monkeypatch.delenv("AIXION_HOOK_CONFIG", raising=False)

    # Malformed stdin -> PreToolUse deny, exit 0
    monkeypatch.setattr("sys.stdin", type("FakeStdin", (), {"buffer": io.BytesIO(b"{not-json")})())
    assert ch.main([]) == 0
    out1 = json.loads(capsys.readouterr().out)
    assert out1["hookSpecificOutput"]["hookEventName"] == "PreToolUse"
    assert out1["hookSpecificOutput"]["permissionDecision"] == "deny"

    # PermissionRequest event with missing config -> PermissionRequest deny, exit 0
    monkeypatch.setattr(
        "sys.stdin",
        type("FakeStdin", (), {"buffer": io.BytesIO(b'{"hook_event_name":"PermissionRequest","tool_name":"Bash","session_id":"s2"}')})(),
    )
    assert ch.main([]) == 0
    out2 = json.loads(capsys.readouterr().out)
    assert out2["hookSpecificOutput"]["hookEventName"] == "PermissionRequest"
    assert out2["hookSpecificOutput"]["decision"]["behavior"] == "deny"


def test_claude_hook_resolve_config_env_var_and_corrupted_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    import io
    from integrations.claude import aixion_claude_hook as ch

    bad_cfg = tmp_path / "claude_ws.json"
    bad_cfg.write_text("{corrupt", encoding="utf-8")
    os.chmod(bad_cfg, 0o600)
    monkeypatch.setenv("AIXION_CLAUDE_CONFIG", str(bad_cfg))
    assert ch.resolve_config_path(None, os.environ) == bad_cfg
    monkeypatch.setattr(
        "sys.stdin",
        type("FakeStdin", (), {"buffer": io.BytesIO(b'{"hook_event_name":"PreToolUse","tool_name":"Write","session_id":"s3"}')})(),
    )
    assert ch.main([]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_claude_build_hook_command_includes_scoped_config_path(tmp_path: Path) -> None:
    rt = _make_fake_runtime(tmp_path / "pkg")
    ws = tmp_path / "My Claude Workspace"
    ws.mkdir()
    cmd, meta = onboarding.build_hook_command("claude", workspace=ws, runtime_root=rt, require_available=True)
    assert cmd is not None
    expected_cfg = str((ws / ".claude" / "poket_claude_config.json").resolve())
    argv = shlex.split(cmd)
    assert argv == [str((rt / "bin" / "poket-bridge").resolve()), "hook", "claude", "--config", expected_cfg]
    assert meta["config_path"] == expected_cfg
    assert "/usr/bin/python3" not in cmd
    # Non-Claude adapters must NOT get --config injected
    codex_cmd, _ = onboarding.build_hook_command("codex", workspace=ws, runtime_root=rt, require_available=True)
    assert "--config" not in (codex_cmd or "")


def test_claude_config_path_rejects_symlinks(tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    real_dir = tmp_path / "outside"
    real_dir.mkdir()
    (ws / ".claude").symlink_to(real_dir)
    with pytest.raises(onboarding.OnboardingError) as exc_info:
        onboarding.claude_workspace_config_path(ws)
    assert exc_info.value.state == "CONFLICT"

    ws2 = tmp_path / "ws2"
    (ws2 / ".claude").mkdir(parents=True)
    real_file = tmp_path / "outside.json"
    real_file.write_text("{}", encoding="utf-8")
    (ws2 / ".claude" / "poket_claude_config.json").symlink_to(real_file)
    with pytest.raises(onboarding.OnboardingError) as exc_info2:
        onboarding.claude_workspace_config_path(ws2)
    assert exc_info2.value.state == "CONFLICT"
