from __future__ import annotations

import json
import sys
from pathlib import Path

INTEGRATIONS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(INTEGRATIONS_DIR))
sys.path.insert(0, str(INTEGRATIONS_DIR / "codex"))

from exec_result_parser import classify_codex_exec_jsonl  # noqa: E402
from scope_contract_guard import check_scope_contract, compute_scope_contract_hash  # noqa: E402


def _make_cfg(tmp_path: Path, **overrides: object) -> dict[str, object]:
    sb = tmp_path / "sandbox"
    (sb / "docs").mkdir(parents=True, exist_ok=True)
    (sb / "docs/ok.md").write_text("ok\n", encoding="utf-8")
    sb_real = str(sb.resolve())
    contract: dict[str, object] = {
        "contract_id": "SC-B01-SEC-TEST",
        "parent_contract_id": None,
        "project_name": "p1",
        "repo_root": sb_real,
        "active_gate": "B01",
        "phase": "VERIFY",
        "mode": "SCOPED_DOCS_WRITE",
        "allowed_phase_transitions": [],
        "exact_files": ["docs/ok.md"],
        "allow_extra_files": False,
        "allow_evidence_exemption": False,
        "allowed_paths": ["docs/ok.md"],
        "forbidden_paths": [".env*"],
        "exclusions": ["no_merge_main"],
        "depth_limits": {"max_changed_files": 1},
        "budget": {"max_files": 1},
        "acceptance_criteria": ["shell containment"],
        "stop_conditions": ["STOP_ALL_DELIVERABLES_WRITTEN"],
    }
    contract.update(overrides)
    contract["contract_sha256"] = compute_scope_contract_hash(contract)
    cf = tmp_path / "contract.json"
    cf.write_text(json.dumps(contract), encoding="utf-8")
    return {
        "api_base_url": "http://127.0.0.1:8016",
        "agent_id": "a1",
        "project_id": "p1",
        "workspace_path": sb_real,
        "scope_governed": True,
        "scope_contract_path": str(cf),
        "scope_contract_sha256": contract["contract_sha256"],
    }


def test_in_scope_structured_write_allowed(tmp_path: Path) -> None:
    cfg = _make_cfg(tmp_path)
    res = check_scope_contract(
        tool_name="write_file",
        tool_args={"file_path": "docs/ok.md", "content": "hi"},
        config=cfg,
        environ={},
    )
    assert res.allowed is True
    assert res.code == "SCOPE_OK"


def test_opaque_bash_out_of_scope_write_denied(tmp_path: Path) -> None:
    cfg = _make_cfg(tmp_path)
    escape = tmp_path / "escape.txt"
    res = check_scope_contract(
        tool_name="Bash",
        tool_args={"command": f"touch {escape}"},
        config=cfg,
        environ={},
    )
    assert res.allowed is False
    assert res.code == "OPAQUE_SHELL_DISALLOWED_UNDER_FILE_SCOPE"
    assert not escape.exists()


def test_multi_command_indirect_bash_write_denied(tmp_path: Path) -> None:
    cfg = _make_cfg(tmp_path)
    res = check_scope_contract(
        tool_name="Bash",
        tool_args={"command": "echo hi > docs/ok.md && touch ../evil.txt"},
        config=cfg,
        environ={},
    )
    assert res.allowed is False
    assert res.code == "OPAQUE_SHELL_DISALLOWED_UNDER_FILE_SCOPE"


def test_out_of_exact_files_structured_write_denied(tmp_path: Path) -> None:
    cfg = _make_cfg(tmp_path)
    res = check_scope_contract(
        tool_name="write_file",
        tool_args={"file_path": "docs/other.md", "content": "x"},
        config=cfg,
        environ={},
    )
    assert res.allowed is False
    assert res.code == "OUT_OF_EXACT_FILES"


def test_explicit_allow_shell_commands_permits_safe_command(tmp_path: Path) -> None:
    cfg = _make_cfg(tmp_path, allow_shell_commands=True)
    res = check_scope_contract(
        tool_name="Bash",
        tool_args={"command": "echo safe"},
        config=cfg,
        environ={},
    )
    assert res.allowed is True
    assert res.code == "SCOPE_OK"


def test_codex_exec_parser_distinguishes_all_outcomes() -> None:
    denied_jsonl = "\n".join([
        json.dumps({"type": "item.completed", "item": {"type": "command_execution", "command": "touch /tmp/x", "exit_code": 1, "status": "failed", "aggregated_output": "touch: /tmp/x: Operation not permitted\n"}}),
        json.dumps({"type": "turn.completed"}),
    ])
    failed_jsonl = "\n".join([
        json.dumps({"type": "item.completed", "item": {"type": "command_execution", "command": "ls /nope", "exit_code": 1, "status": "failed", "aggregated_output": "ls: /nope: No such file or directory\n"}}),
        json.dumps({"type": "turn.completed"}),
    ])
    clean_jsonl = json.dumps({"type": "turn.completed"})

    assert classify_codex_exec_jsonl(denied_jsonl, process_rc=0, expected_outcome_met=False)["classification"] == "PERMISSION_DENIED"
    assert classify_codex_exec_jsonl(failed_jsonl, process_rc=0, expected_outcome_met=False)["classification"] == "TOOL_EXECUTION_FAILED"
    assert classify_codex_exec_jsonl(clean_jsonl, process_rc=0, expected_outcome_met=False)["classification"] == "TASK_OUTCOME_NOT_ACHIEVED"
    assert classify_codex_exec_jsonl(clean_jsonl, process_rc=0, expected_outcome_met=True)["classification"] == "AGENT_TURN_COMPLETED"
