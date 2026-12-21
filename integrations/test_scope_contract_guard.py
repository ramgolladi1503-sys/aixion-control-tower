"""Isolated adversarial tests for shared ScopeContract hook guard (stdlib unittest only).

Distinguishes clearly between:
- Direct guard/hook function tests (verified here with mocked HTTP/config/env).
- Live host invocation (NOT tested here; Codex CLI / Antigravity host must honor hook config).
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from integrations.scope_contract_guard import (
    check_scope_contract,
    compute_scope_contract_hash,
)
from integrations.codex import aixion_permission_request_hook as codex_hook
from integrations.antigravity import aixion_pre_tool_hook as agy_hook


def _make_contract(repo_root: Path, **overrides) -> dict:
    contract = {
        "contract_id": "SC-HOOK-1",
        "parent_contract_id": None,
        "project_name": "aixion-agent-os",
        "repo_root": str(repo_root.resolve()),
        "active_gate": "SCOPE-HARNESS-V1",
        "phase": "VALIDATE",
        "mode": "SCOPED_DOCS_WRITE",
        "allowed_phase_transitions": [],
        "exact_files": ["docs/allowed.md"],
        "allow_extra_files": False,
        "allow_evidence_exemption": False,
        "allowed_paths": ["docs/allowed.md"],
        "forbidden_paths": [".env*", "src/"],
        "exclusions": ["no_production_code_changes"],
        "depth_limits": {"max_changed_files": 1},
        "budget": {"max_files": 1, "max_cost_usd": 1.0},
        "acceptance_criteria": ["single artifact"],
        "stop_conditions": ["STOP_ALL_DELIVERABLES_WRITTEN"],
    }
    contract.update(overrides)
    contract["contract_sha256"] = compute_scope_contract_hash(contract)
    return contract


class TestScopeContractHookGuard(unittest.TestCase):
    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory(prefix="sh_hook_")
        self.tmp = Path(self._td.name)
        self.repo = self.tmp / "repo"
        (self.repo / "docs").mkdir(parents=True)
        (self.repo / "src").mkdir(parents=True)
        (self.repo / "docs" / "allowed.md").write_text("# ok\n", encoding="utf-8")
        (self.repo / ".env").write_text("KEY=value\n", encoding="utf-8")
        self.outside = self.tmp / "outside.txt"
        self.outside.write_text("outside\n", encoding="utf-8")
        self.symlink = self.repo / "docs" / "escape_link.md"
        os.symlink(self.outside, self.symlink)

        self.contract = _make_contract(self.repo)
        self.contract_path = self.tmp / "frozen_contract.json"
        self.contract_path.write_text(json.dumps(self.contract), encoding="utf-8")
        self.cfg = {
            "project_id": "aixion-agent-os",
            "scope_contract_path": str(self.contract_path),
            "scope_contract_sha256": self.contract["contract_sha256"],
            "scope_governed": True,
        }

    def tearDown(self) -> None:
        self._td.cleanup()

    def test_01_missing_mutation_target_denied(self) -> None:
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"content": "no destination path"},
            config=self.cfg,
        )
        self.assertFalse(res.allowed)
        self.assertEqual(res.code, "UNKNOWN_MUTATION_TARGET")

    def test_02_unknown_mutation_tool_schema_denied(self) -> None:
        res = check_scope_contract(
            tool_name="apply_patch",
            tool_args={"opaque_blob": "not a recognized patch header"},
            config=self.cfg,
        )
        self.assertFalse(res.allowed)
        self.assertEqual(res.code, "UNKNOWN_MUTATION_TARGET")

    def test_03_mixed_approved_and_forbidden_targets_denied(self) -> None:
        res = check_scope_contract(
            tool_name="multi_replace_file_content",
            tool_args={
                "files": [
                    {"path": "docs/allowed.md", "diff": "+ok"},
                    {"path": ".env", "diff": "+evil"},
                ]
            },
            config=self.cfg,
        )
        self.assertFalse(res.allowed)
        self.assertEqual(res.code, "FORBIDDEN_PATH")

    def test_04_authorized_single_file_edit_allowed(self) -> None:
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md", "content": "ok"},
            config=self.cfg,
            task_state_fetcher=lambda: "EXECUTING",
        )
        self.assertTrue(res.allowed)
        self.assertTrue(res.governed)
        self.assertEqual(res.code, "SCOPE_OK")

    def test_05_missing_contract_configuration_denied(self) -> None:
        # Unclassified task (missing all scope fields, no trusted legacy_mode=True)
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config={"project_id": "aixion-agent-os"},
        )
        self.assertFalse(res.allowed)
        self.assertEqual(res.code, "UNCLASSIFIED_TASK_DENIED")

        # Governed task missing contract path/hash
        res2 = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config={"project_id": "aixion-agent-os", "scope_governed": True},
        )
        self.assertFalse(res2.allowed)
        self.assertEqual(res2.code, "MISSING_SCOPE_CONTRACT")

    def test_06_untrusted_legacy_flag_denied(self) -> None:
        # Tool argument cannot enable legacy mode
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md", "legacy_mode": True},
            config={"project_id": "aixion-agent-os"},
        )
        self.assertFalse(res.allowed)
        self.assertEqual(res.code, "UNCLASSIFIED_TASK_DENIED")

        # Untrusted environment variable cannot enable legacy mode
        res_env = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config={"project_id": "aixion-agent-os"},
            environ={"AIXION_LEGACY_MODE": "true"},
        )
        self.assertFalse(res_env.allowed)
        self.assertEqual(res_env.code, "UNCLASSIFIED_TASK_DENIED")

        # Governed task cannot be downgraded even if legacy_mode=True is set
        res_down = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config={"project_id": "aixion-agent-os", "scope_governed": True, "legacy_mode": True},
        )
        self.assertFalse(res_down.allowed)
        self.assertEqual(res_down.code, "MISSING_SCOPE_CONTRACT")

    def test_07_explicit_trusted_legacy_workflow_preserved(self) -> None:
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config={"project_id": "aixion-agent-os", "legacy_mode": True},
        )
        self.assertTrue(res.allowed)
        self.assertFalse(res.governed)
        self.assertEqual(res.code, "LEGACY_EXPLICIT_AUTHORIZED")

    def test_08_stale_running_state_denied_when_backend_reports_done(self) -> None:
        cfg_stale = dict(self.cfg, task_id="task-1", task_state="EXECUTING")
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config=cfg_stale,
            task_state_fetcher=lambda: "DONE",
        )
        self.assertFalse(res.allowed)
        self.assertEqual(res.code, "TASK_STATE_TERMINAL")

    def test_09_backend_reports_cancelled_denied(self) -> None:
        cfg_task = dict(self.cfg, task_id="task-2")
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config=cfg_task,
            task_state_fetcher=lambda: "CANCELLED",
        )
        self.assertFalse(res.allowed)
        self.assertEqual(res.code, "TASK_STATE_TERMINAL")

    def test_10_backend_state_unavailable_fails_closed(self) -> None:
        cfg_task = dict(self.cfg, task_id="task-3", task_state="EXECUTING")
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config=cfg_task,
            task_state_fetcher=lambda: None,
        )
        self.assertFalse(res.allowed)
        self.assertEqual(res.code, "AUTHORITATIVE_STATE_UNAVAILABLE")

        # task_id set without fetcher also fails closed
        res_no_fetcher = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config=cfg_task,
        )
        self.assertFalse(res_no_fetcher.allowed)
        self.assertEqual(res_no_fetcher.code, "AUTHORITATIVE_STATE_UNAVAILABLE")

    def test_11_traversal_symlink_substitution_and_shell_denied(self) -> None:
        for bad_path in ("docs/../../outside.txt", "docs/%2e%2e/%2e%2e/outside.txt", "docs/escape_link.md"):
            res = check_scope_contract(tool_name="write_file", tool_args={"path": bad_path}, config=self.cfg)
            self.assertFalse(res.allowed, bad_path)
            self.assertEqual(res.code, "PATH_ESCAPE")

        swapped = _make_contract(self.repo, allowed_paths=["src/"], exact_files=["src/pwn.py"])
        swapped_path = self.tmp / "swapped.json"
        swapped_path.write_text(json.dumps(swapped), encoding="utf-8")
        res_sub = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "src/pwn.py"},
            config=dict(self.cfg, scope_contract_path=str(swapped_path)),
        )
        self.assertFalse(res_sub.allowed)
        self.assertEqual(res_sub.code, "CONTRACT_HASH_MISMATCH")

        res_sh = check_scope_contract(
            tool_name="run_command",
            tool_args={"CommandLine": "git push --force origin main"},
            config=self.cfg,
        )
        self.assertFalse(res_sh.allowed)

    def test_12_hooks_enforce_scope_and_authoritative_state_before_approval(self) -> None:
        env = {
            "AIXION_SCOPE_CONTRACT_PATH": str(self.contract_path),
            "AIXION_SCOPE_CONTRACT_SHA256": self.contract["contract_sha256"],
            "AIXION_SCOPE_GOVERNED": "true",
            "AIXION_TASK_ID": "task-live-1",
        }
        codex_event = {
            "hook_event_name": "PermissionRequest",
            "permission_mode": "default",
            "tool_name": "write_file",
            "tool_input": {"path": "docs/allowed.md", "content": "x"},
            "session_id": "sess-1",
            "turn_id": "turn-1",
            "tool_call_id": "call-1",
        }
        codex_cfg = {
            "api_base_url": "http://127.0.0.1:8000",
            "agent_id": "agent-1",
            "project_id": "aixion-agent-os",
            "workspace_id": "ws-1",
        }
        codex_done_task = {
            "id": "task-live-1",
            "project_id": "aixion-agent-os",
            "external_agent_id": "agent-1",
            "scope_governed": True,
            "scope_contract_sha256": self.contract["contract_sha256"],
            "status": "DONE",
        }
        with (
            mock.patch.object(codex_hook, "_configuration", return_value=codex_cfg),
            mock.patch.object(codex_hook, "_validate_event_workspace"),
            mock.patch.object(codex_hook, "_agent_token", return_value="tok"),
            mock.patch.object(codex_hook, "_request", return_value=codex_done_task),
            mock.patch.object(codex_hook, "_create_approval_with_retry") as mock_create,
        ):
            behavior, msg = codex_hook._run(codex_event, env, codex_hook._new_diagnostic_context())
        self.assertEqual(behavior, "deny")
        self.assertIn("TASK_STATE_TERMINAL", msg)
        mock_create.assert_not_called()

        agy_payload = {
            "conversationId": "conv-1",
            "stepIdx": 1,
            "toolCall": {"name": "write_file", "args": {"TargetFile": ".env", "Content": "x"}},
        }
        agy_cfg = {
            "api_base_url": "http://127.0.0.1:8000",
            "agent_id": "agent-1",
            "project_id": "aixion-agent-os",
        }
        agy_active_task = {
            "id": "task-live-1",
            "project_id": "aixion-agent-os",
            "external_agent_id": "agent-1",
            "scope_governed": True,
            "scope_contract_sha256": self.contract["contract_sha256"],
            "status": "EXECUTING",
        }
        with (
            mock.patch.object(agy_hook, "_configuration", return_value=agy_cfg),
            mock.patch.object(agy_hook, "_agent_token", return_value="tok"),
            mock.patch.object(agy_hook, "_request", return_value=agy_active_task),
            mock.patch.object(agy_hook, "_create_approval_with_retry") as mock_create_agy,
        ):
            decision = agy_hook._run(agy_payload, env, agy_hook._new_diagnostic_context())
        self.assertEqual(decision["decision"], "deny")
        self.assertIn("FORBIDDEN_PATH", decision["reason"])
        mock_create_agy.assert_not_called()


if __name__ == "__main__":
    unittest.main()
