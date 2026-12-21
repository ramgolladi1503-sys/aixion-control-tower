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

    def test_1_approved_file_write_allowed(self) -> None:
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md", "content": "ok"},
            config=self.cfg,
        )
        self.assertTrue(res.allowed)
        self.assertTrue(res.governed)
        self.assertEqual(res.code, "SCOPE_OK")

    def test_2_forbidden_file_write_denied(self) -> None:
        for bad_path in (".env", "src/main.py", "docs/other.md"):
            res = check_scope_contract(
                tool_name="write_file",
                tool_args={"path": bad_path, "content": "bad"},
                config=self.cfg,
            )
            self.assertFalse(res.allowed, bad_path)
            self.assertIn(res.code, {"FORBIDDEN_PATH", "OUT_OF_EXACT_FILES"})

    def test_3_traversal_and_symlink_escape_denied(self) -> None:
        for bad_path in (
            "docs/../../outside.txt",
            "docs/%2e%2e/%2e%2e/outside.txt",
            "docs/escape_link.md",
            str(self.outside),
        ):
            res = check_scope_contract(
                tool_name="write_file",
                tool_args={"path": bad_path},
                config=self.cfg,
            )
            self.assertFalse(res.allowed, bad_path)
            self.assertEqual(res.code, "PATH_ESCAPE")

    def test_4_contract_substitution_denied(self) -> None:
        # Attacker modifies contract file on disk without matching pinned sha256.
        swapped = _make_contract(self.repo, allowed_paths=["src/"], exact_files=["src/pwn.py"])
        swapped_path = self.tmp / "swapped.json"
        swapped_path.write_text(json.dumps(swapped), encoding="utf-8")
        cfg_bad = dict(self.cfg, scope_contract_path=str(swapped_path))
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "src/pwn.py"},
            config=cfg_bad,
        )
        self.assertFalse(res.allowed)
        self.assertEqual(res.code, "CONTRACT_HASH_MISMATCH")

        # Worker-supplied contract inside tool_args is ignored as authority.
        res_embed = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "src/pwn.py", "scope_contract": swapped},
            config=self.cfg,
        )
        self.assertFalse(res_embed.allowed)
        self.assertEqual(res_embed.code, "FORBIDDEN_PATH")

    def test_5_unauthorized_shell_command_denied(self) -> None:
        for cmd in (
            "git push --force origin main",
            "git reset --hard HEAD~1",
            "git merge feature-x",
            "rm -rf /",
        ):
            res = check_scope_contract(
                tool_name="run_command",
                tool_args={"CommandLine": cmd},
                config=self.cfg,
            )
            self.assertFalse(res.allowed, cmd)

    def test_6_terminal_task_state_denied(self) -> None:
        cfg_done = dict(self.cfg, task_state="DONE")
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config=cfg_done,
        )
        self.assertFalse(res.allowed)
        self.assertEqual(res.code, "TASK_STATE_TERMINAL")

    def test_7_missing_contract_lookup_fails_closed(self) -> None:
        cfg_missing = {
            "project_id": "aixion-agent-os",
            "scope_governed": True,
        }
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config=cfg_missing,
        )
        self.assertFalse(res.allowed)
        self.assertEqual(res.code, "MISSING_SCOPE_CONTRACT")

        cfg_gone = dict(self.cfg, scope_contract_path=str(self.tmp / "does_not_exist.json"))
        res2 = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config=cfg_gone,
        )
        self.assertFalse(res2.allowed)
        self.assertEqual(res2.code, "CONTRACT_UNAVAILABLE")

    def test_8_legacy_unscoped_mode_preserved(self) -> None:
        res = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config={"project_id": "aixion-agent-os"},
        )
        self.assertTrue(res.allowed)
        self.assertFalse(res.governed)
        self.assertEqual(res.code, "LEGACY_UNSCOPED")

    def test_9_codex_hook_denies_scope_violation_without_calling_approval_api(self) -> None:
        env = {
            "AIXION_SCOPE_CONTRACT_PATH": str(self.contract_path),
            "AIXION_SCOPE_CONTRACT_SHA256": self.contract["contract_sha256"],
            "AIXION_SCOPE_GOVERNED": "true",
        }
        event = {
            "hook_event_name": "PermissionRequest",
            "permission_mode": "default",
            "tool_name": "write_file",
            "tool_input": {"path": ".env", "content": "x"},
            "session_id": "sess-1",
            "turn_id": "turn-1",
            "tool_call_id": "call-1",
        }
        fake_cfg = {
            "api_base_url": "http://127.0.0.1:8000",
            "agent_id": "agent-1",
            "project_id": "aixion-agent-os",
            "workspace_id": "ws-1",
        }
        with (
            mock.patch.object(codex_hook, "_configuration", return_value=fake_cfg),
            mock.patch.object(codex_hook, "_validate_event_workspace"),
            mock.patch.object(codex_hook, "_create_approval_with_retry") as mock_create,
        ):
            behavior, message = codex_hook._run(event, env, codex_hook._new_diagnostic_context())
        self.assertEqual(behavior, "deny")
        self.assertIn("FORBIDDEN_PATH", message)
        mock_create.assert_not_called()

    def test_10_antigravity_hook_denies_scope_violation_without_calling_approval_api(self) -> None:
        env = {
            "AIXION_SCOPE_CONTRACT_PATH": str(self.contract_path),
            "AIXION_SCOPE_CONTRACT_SHA256": self.contract["contract_sha256"],
            "AIXION_SCOPE_GOVERNED": "true",
        }
        payload = {
            "conversationId": "conv-1",
            "stepIdx": 1,
            "toolCall": {
                "name": "write_file",
                "args": {"TargetFile": ".env", "Content": "x"},
            },
        }
        fake_cfg = {
            "api_base_url": "http://127.0.0.1:8000",
            "agent_id": "agent-1",
            "project_id": "aixion-agent-os",
        }
        with (
            mock.patch.object(agy_hook, "_configuration", return_value=fake_cfg),
            mock.patch.object(agy_hook, "_create_approval_with_retry") as mock_create,
        ):
            decision = agy_hook._run(payload, env, agy_hook._new_diagnostic_context())
        self.assertEqual(decision["decision"], "deny")
        self.assertIn("FORBIDDEN_PATH", decision["reason"])
        mock_create.assert_not_called()


if __name__ == "__main__":
    unittest.main()
