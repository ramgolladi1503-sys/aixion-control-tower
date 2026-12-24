"""Unit and contract tests for bridge.desktop_operator."""

from __future__ import annotations

from pathlib import Path
import pytest

from bridge import desktop_operator as op


def test_discover_is_read_only_and_reports_all_apps(tmp_path: Path) -> None:
    res = op.discover(home=tmp_path)
    assert res["mode"] == "discover"
    assert res["read_only"] is True
    assert set(res["apps"].keys()) == {"antigravity", "codex", "claude"}
    assert res["apps"]["antigravity"]["gui_evidence"] == "PASS_VERIFIED"
    assert res["apps"]["codex"]["gui_evidence"] == "RESEARCH_ONLY"
    assert res["apps"]["claude"]["gui_evidence"] == "RESEARCH_ONLY"


def test_prepare_refuses_global_config_directories(tmp_path: Path) -> None:
    for rel in (".codex", ".gemini", ".claude", "Library/Application Support/Claude"):
        state = op.RunState(run_id="r1", app="antigravity")
        with pytest.raises(op.OperatorError):
            op.prepare(state, tmp_path / rel / "sub", home=tmp_path)


def test_exercise_requires_explicit_authorization_and_blocks_implicit_escalation(tmp_path: Path) -> None:
    state = op.RunState(run_id="r2", app="codex")
    op.prepare(state, tmp_path / "ws", home=tmp_path)
    with pytest.raises(op.OperatorError, match="live-authorized"):
        op.exercise(state, live_authorized=None)
    with pytest.raises(op.OperatorError, match="live-authorized"):
        op.exercise(state, live_authorized="antigravity")
    assert state.attempts == 0
    assert state.state == "PREPARED"


def test_ambiguous_timeout_never_auto_retries(tmp_path: Path) -> None:
    state = op.RunState(run_id="r3", app="claude")
    op.prepare(state, tmp_path / "ws", home=tmp_path)
    op.exercise(state, live_authorized="claude")
    op.mark_ambiguous_timeout(state, reason="http_timeout")
    assert state.state == "AMBIGUOUS_TIMEOUT"
    with pytest.raises(op.OperatorError, match="AMBIGUOUS_TIMEOUT"):
        op.exercise(state, live_authorized="claude")


def test_cleanup_removes_only_created_files_and_verifies_global_parity(tmp_path: Path) -> None:
    gdir = tmp_path / ".gemini" / "config"
    gdir.mkdir(parents=True)
    ghook = gdir / "hooks.json"
    ghook.write_text("{\"unchanged\": true}\n", encoding="utf-8")

    ws = tmp_path / "disposable_ws"
    ws.mkdir()
    user_file = ws / "keep_me.txt"
    user_file.write_text("user data", encoding="utf-8")

    state = op.RunState(run_id="r4", app="antigravity")
    op.prepare(state, ws, home=tmp_path)
    op.exercise(state, live_authorized="antigravity")
    op.verify(state, evidence={"approval_id": "approval_test", "decision": "APPROVED"})
    res = op.cleanup(state, home=tmp_path)

    assert res["global_configs_unchanged"] is True
    assert user_file.exists()
    assert not (ws / "README.md").exists()
    assert state.state == "CLEANED"
    rep = op.report(state)
    assert rep["state"] == "REPORTED"


def test_cli_exercise_refuses_without_matching_flag() -> None:
    rc = op.main(["exercise", "--app", "codex"])
    assert rc == 2
