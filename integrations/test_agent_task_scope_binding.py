"""Focused tests for immutable AgentTask Scope Contract binding and hook verification."""
from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
_BACKEND_ROOT = _REPO_ROOT / "backend"
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from integrations.scope_contract_guard import (
    check_scope_contract,
    compute_scope_contract_hash,
)
from integrations.codex import aixion_permission_request_hook as codex_hook
from integrations.antigravity import aixion_pre_tool_hook as agy_hook


def _make_contract(repo_root: Path) -> dict:
    contract = {
        "contract_id": "SC-BIND-1",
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
        "forbidden_paths": [".env*"],
        "exclusions": ["no_code"],
        "depth_limits": {"max_changed_files": 1},
        "budget": {"max_files": 1},
        "acceptance_criteria": ["single artifact"],
        "stop_conditions": ["STOP_ALL_DELIVERABLES_WRITTEN"],
    }
    contract["contract_sha256"] = compute_scope_contract_hash(contract)
    return contract


class TestAgentTaskScopeBinding(unittest.TestCase):
    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory(prefix="at_bind_")
        self.tmp = Path(self._td.name)
        self.repo = self.tmp / "repo"
        (self.repo / "docs").mkdir(parents=True)
        (self.repo / "docs" / "allowed.md").write_text("# ok\n", encoding="utf-8")
        self.contract = _make_contract(self.repo)
        self.contract_path = self.tmp / "contract.json"
        self.contract_path.write_text(json.dumps(self.contract), encoding="utf-8")
        self.cfg = {
            "project_id": "aixion-agent-os",
            "agent_id": "agent-1",
            "task_id": "agent_task_bind_1",
            "scope_contract_path": str(self.contract_path),
            "scope_contract_sha256": self.contract["contract_sha256"],
            "scope_governed": True,
        }
        self.valid_task = {
            "id": "agent_task_bind_1",
            "project_id": "aixion-agent-os",
            "external_agent_id": "agent-1",
            "scope_governed": True,
            "scope_contract_id": "SC-BIND-1",
            "scope_contract_sha256": self.contract["contract_sha256"],
            "status": "EXECUTING",
        }

    def tearDown(self) -> None:
        self._td.cleanup()

    def test_01_valid_full_6_field_binding_allowed(self) -> None:
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config=self.cfg,
            authoritative_task_fetcher=lambda: dict(self.valid_task),
        )
        self.assertTrue(res.allowed)
        self.assertEqual(res.code, "SCOPE_OK")

    def test_02_wrong_task_id_denied(self) -> None:
        bad = dict(self.valid_task, id="agent_task_other")
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config=self.cfg,
            authoritative_task_fetcher=lambda: bad,
        )
        self.assertFalse(res.allowed)
        self.assertEqual(res.code, "TASK_IDENTITY_MISMATCH")

    def test_03_wrong_project_denied(self) -> None:
        bad = dict(self.valid_task, project_id="other-project")
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config=self.cfg,
            authoritative_task_fetcher=lambda: bad,
        )
        self.assertFalse(res.allowed)
        self.assertEqual(res.code, "PROJECT_SCOPE_MISMATCH")

    def test_04_wrong_agent_denied(self) -> None:
        bad = dict(self.valid_task, external_agent_id="other-agent")
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config=self.cfg,
            authoritative_task_fetcher=lambda: bad,
        )
        self.assertFalse(res.allowed)
        self.assertEqual(res.code, "AGENT_IDENTITY_MISMATCH")

    def test_05_wrong_contract_hash_denied(self) -> None:
        bad = dict(self.valid_task, scope_contract_sha256="0" * 64)
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config=self.cfg,
            authoritative_task_fetcher=lambda: bad,
        )
        self.assertFalse(res.allowed)
        self.assertEqual(res.code, "CONTRACT_HASH_MISMATCH")

    def test_06_governed_legacy_mismatch_denied(self) -> None:
        bad = dict(self.valid_task, scope_governed=False)
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config=self.cfg,
            authoritative_task_fetcher=lambda: bad,
        )
        self.assertFalse(res.allowed)
        self.assertEqual(res.code, "GOVERNANCE_MODE_MISMATCH")

    def test_07_terminal_and_unavailable_denied(self) -> None:
        res_done = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config=self.cfg,
            authoritative_task_fetcher=lambda: dict(self.valid_task, status="CANCELLED"),
        )
        self.assertFalse(res_done.allowed)
        self.assertEqual(res_done.code, "TASK_STATE_TERMINAL")

        res_down = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config=self.cfg,
            authoritative_task_fetcher=lambda: None,
        )
        self.assertFalse(res_down.allowed)
        self.assertEqual(res_down.code, "AUTHORITATIVE_STATE_UNAVAILABLE")

    def test_08_hooks_verify_full_authoritative_task_record(self) -> None:
        env = {
            "AIXION_SCOPE_CONTRACT_PATH": str(self.contract_path),
            "AIXION_SCOPE_CONTRACT_SHA256": self.contract["contract_sha256"],
            "AIXION_SCOPE_GOVERNED": "true",
            "AIXION_TASK_ID": "agent_task_bind_1",
        }
        wrong_agent_task = dict(self.valid_task, external_agent_id="rogue-agent")
        codex_event = {
            "hook_event_name": "PermissionRequest",
            "permission_mode": "default",
            "tool_name": "write_file",
            "tool_input": {"path": "docs/allowed.md"},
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
        with (
            mock.patch.object(codex_hook, "_configuration", return_value=codex_cfg),
            mock.patch.object(codex_hook, "_validate_event_workspace"),
            mock.patch.object(codex_hook, "_agent_token", return_value="tok"),
            mock.patch.object(codex_hook, "_request", return_value=wrong_agent_task),
            mock.patch.object(codex_hook, "_create_approval_with_retry") as mock_c,
        ):
            behavior, msg = codex_hook._run(codex_event, env, codex_hook._new_diagnostic_context())
        self.assertEqual(behavior, "deny")
        self.assertIn("AGENT_IDENTITY_MISMATCH", msg)
        mock_c.assert_not_called()

        wrong_hash_task = dict(self.valid_task, scope_contract_sha256="f" * 64)
        agy_payload = {
            "conversationId": "conv-1",
            "stepIdx": 1,
            "toolCall": {"name": "write_file", "args": {"TargetFile": "docs/allowed.md"}},
        }
        agy_cfg = {
            "api_base_url": "http://127.0.0.1:8000",
            "agent_id": "agent-1",
            "project_id": "aixion-agent-os",
        }
        with (
            mock.patch.object(agy_hook, "_configuration", return_value=agy_cfg),
            mock.patch.object(agy_hook, "_agent_token", return_value="tok"),
            mock.patch.object(agy_hook, "_request", return_value=wrong_hash_task),
            mock.patch.object(agy_hook, "_create_approval_with_retry") as mock_a,
        ):
            decision = agy_hook._run(agy_payload, env, agy_hook._new_diagnostic_context())
        self.assertEqual(decision["decision"], "deny")
        self.assertIn("CONTRACT_HASH_MISMATCH", decision["reason"])
        mock_a.assert_not_called()

    def test_09_backend_model_validators_if_pydantic_available(self) -> None:
        try:
            from app.agent_task_models import (
                AgentTask,
                AgentTaskCreate,
                assert_agent_task_scope_binding_immutable,
                validate_agent_task_scope_binding,
            )
        except ModuleNotFoundError:
            self.skipTest("pydantic not installed in system python; backend model tests skipped")

        # Client schema must NOT expose server-only binding fields.
        self.assertNotIn("scope_governed", AgentTaskCreate.model_fields)
        self.assertNotIn("scope_contract_id", AgentTaskCreate.model_fields)
        self.assertNotIn("scope_contract_sha256", AgentTaskCreate.model_fields)

        # Valid governed task passes.
        gov = AgentTask(
            id="agent_task_g1",
            project_id="aixion-agent-os",
            workspace_id="ws-1",
            title="t",
            goal="g",
            scope_governed=True,
            scope_contract_id="SC-1",
            scope_contract_sha256="a" * 64,
        )
        validate_agent_task_scope_binding(gov)

        # Governed without binding fails.
        with self.assertRaises(ValueError):
            validate_agent_task_scope_binding(
                gov.model_copy(update={"scope_contract_id": None, "scope_contract_sha256": None})
            )

        # Reassignment & downgrade fail.
        with self.assertRaises(ValueError):
            assert_agent_task_scope_binding_immutable(gov, gov.model_copy(update={"scope_contract_id": "SC-2"}))
        with self.assertRaises(ValueError):
            assert_agent_task_scope_binding_immutable(
                gov,
                gov.model_copy(update={"scope_governed": False, "scope_contract_id": None, "scope_contract_sha256": None}),
            )

        # Legacy task deserialization stays explicitly legacy.
        legacy_json = json.dumps({"id": "agent_task_old", "title": "old", "goal": "legacy"})
        legacy = AgentTask.model_validate_json(legacy_json)
        self.assertFalse(legacy.scope_governed)
        self.assertIsNone(legacy.scope_contract_id)
        self.assertIsNone(legacy.scope_contract_sha256)
        validate_agent_task_scope_binding(legacy)


if __name__ == "__main__":
    unittest.main()
