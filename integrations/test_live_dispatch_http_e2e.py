"""Real FastAPI HTTP + SQLite E2E tests for P0/P1 approval binding & live dispatch delivery.

Proves the chain:
  Approved Work Order A -> frozen ScopeContract -> HMAC-signed DispatchReceiptV1
  -> POST /agents/tasks/from-dispatch (real FastAPI route + SQLiteAtomicity)
  -> created governed AgentTask id
  -> Codex & Antigravity hooks verifying GET /agents/tasks/{task_id}.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

from fastapi import FastAPI
from fastapi.testclient import TestClient

_ACT_ROOT = Path(__file__).resolve().parent.parent
_ACT_BACKEND = _ACT_ROOT / "backend"
_AOS_ROOT = Path("/Users/madhuram/AixionLab/aixion-agent-os")
for p in (str(_ACT_ROOT), str(_ACT_BACKEND), str(_AOS_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app import agent_routes
from app.agent_task_models import AgentTaskStatus
from app.agent_task_repository import SQLiteAgentTaskRepository
from app.models import (
    AgentAction,
    AgentProvider,
    ApprovalRequest,
    ApprovalStatus,
    ExternalAgent,
    Project,
    RiskAssessment,
    RiskLevel,
)
from integrations.scope_contract_guard import check_scope_contract, compute_scope_contract_hash
from supervisor.dispatch_receipt import build_signed_dispatch_receipt
from supervisor.dispatcher import deliver_receipt_to_control_tower


class _SimpleApprovalRepo:
    def __init__(self, approvals: dict[str, ApprovalRequest]) -> None:
        self._approvals = approvals

    def get(self, approval_id: str) -> ApprovalRequest | None:
        return self._approvals.get(approval_id)


class _SimpleProjectRepo:
    def __init__(self, projects: dict[str, Project]) -> None:
        self._projects = projects

    def get(self, project_id: str) -> Project | None:
        return self._projects.get(project_id)


def _init_db(db_path: Path, project: Project) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS kv_store (
                entity_type TEXT NOT NULL,
                entity_id TEXT NOT NULL,
                payload TEXT NOT NULL,
                PRIMARY KEY (entity_type, entity_id)
            )
            """
        )
        conn.execute(
            "INSERT INTO kv_store(entity_type, entity_id, payload) VALUES (?, ?, ?)",
            ("project", project.id, project.model_dump_json()),
        )
        conn.commit()


class TestLiveDispatchHTTPE2E(unittest.TestCase):
    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory(prefix="sh_http_e2e_")
        self.tmp = Path(self._td.name)
        self.repo_dir = self.tmp / "repo"
        (self.repo_dir / "docs").mkdir(parents=True)
        (self.repo_dir / "docs" / "allowed.md").write_text("# ok\n", encoding="utf-8")

        self.db_path = self.tmp / "act.sqlite3"
        self.project = Project(id="proj-e2e", name="E2E Project", workspace_id="ws-e2e")
        _init_db(self.db_path, self.project)

        self.agent = ExternalAgent(
            id="agent-e2e-1",
            provider=AgentProvider.CODEX,
            display_name="E2E Worker",
            workspace_id="ws-e2e",
            allowed_project_ids=["proj-e2e"],
            allowed_repositories=["ramgolladi1503-sys/aixion-agent-os"],
            allowed_actions=[AgentAction.CREATE_AGENT_TASK, AgentAction.READ_AGENT_TASK],
            enabled=True,
        )

        def _connect() -> sqlite3.Connection:
            return sqlite3.connect(str(self.db_path), timeout=10.0, isolation_level=None)

        self.task_repo = SQLiteAgentTaskRepository(_connect)
        self.key_id = "e2e-key-1"
        self.secret = "e2e-server-managed-hmac-secret-32b"
        self.env_patch = mock.patch.dict(
            os.environ,
            {"AIXION_DISPATCH_RECEIPT_KEYS_JSON": json.dumps({self.key_id: self.secret})},
            clear=False,
        )
        self.env_patch.start()

        self.contract = {
            "contract_id": "SC-E2E-1",
            "parent_contract_id": None,
            "project_name": "proj-e2e",
            "repo_root": str(self.repo_dir.resolve()),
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
        self.contract["contract_sha256"] = compute_scope_contract_hash(self.contract)
        self.contract_path = self.tmp / "contract.json"
        self.contract_path.write_text(json.dumps(self.contract), encoding="utf-8")

        self.wo_sha = "a" * 64
        low_risk = RiskAssessment(level=RiskLevel.LOW, reasons=["e2e"])
        self.approvals: dict[str, ApprovalRequest] = {
            "APR-A": ApprovalRequest(
                id="APR-A",
                project_id="proj-e2e",
                workspace_id="ws-e2e",
                work_order_id="WO-A",
                title="Approve WO-A",
                summary="Bounded write",
                agent_name="E2E Worker",
                target_branch="integ/scope-harness-p0p1",
                files=[],
                risk=low_risk,
                status=ApprovalStatus.APPROVED,
                approved_payload_hash=f"sha256:v2:{self.wo_sha}",
                approved_payload_hash_version=2,
                repository="ramgolladi1503-sys/aixion-agent-os",
                scope_contract_id=self.contract["contract_id"],
                scope_contract_sha256=self.contract["contract_sha256"],
                source_agent_id=self.agent.id,
                expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
            ),
            "APR-EXPIRED": ApprovalRequest(
                id="APR-EXPIRED",
                project_id="proj-e2e",
                workspace_id="ws-e2e",
                work_order_id="WO-EXP",
                title="Expired",
                summary="Expired",
                agent_name="E2E Worker",
                target_branch="integ/scope-harness-p0p1",
                files=[],
                risk=low_risk,
                status=ApprovalStatus.APPROVED,
                approved_payload_hash=f"sha256:v2:{self.wo_sha}",
                approved_payload_hash_version=2,
                repository="ramgolladi1503-sys/aixion-agent-os",
                scope_contract_id=self.contract["contract_id"],
                scope_contract_sha256=self.contract["contract_sha256"],
                source_agent_id=self.agent.id,
                expires_at=datetime.now(timezone.utc) - timedelta(minutes=5),
            ),
            "APR-CANCELLED": ApprovalRequest(
                id="APR-CANCELLED",
                project_id="proj-e2e",
                workspace_id="ws-e2e",
                work_order_id="WO-CAN",
                title="Cancelled",
                summary="Cancelled",
                agent_name="E2E Worker",
                target_branch="integ/scope-harness-p0p1",
                files=[],
                risk=low_risk,
                status=ApprovalStatus.CANCELLED,
                approved_payload_hash=f"sha256:v2:{self.wo_sha}",
                approved_payload_hash_version=2,
                repository="ramgolladi1503-sys/aixion-agent-os",
                scope_contract_id=self.contract["contract_id"],
                scope_contract_sha256=self.contract["contract_sha256"],
                source_agent_id=self.agent.id,
            ),
        }

        self.app = FastAPI()
        self.app.include_router(agent_routes.router)
        self.app.dependency_overrides[agent_routes.require_external_agent] = lambda: self.agent
        self.patches = [
            mock.patch.object(agent_routes, "_agent_task_repository_for_route", return_value=self.task_repo),
            mock.patch.object(
                agent_routes,
                "_approval_repository_for_route",
                return_value=_SimpleApprovalRepo(self.approvals),
            ),
            mock.patch.object(
                agent_routes,
                "project_repository_for_request",
                return_value=_SimpleProjectRepo({"proj-e2e": self.project}),
            ),
            mock.patch.object(agent_routes, "assert_agent_can"),
            mock.patch.object(agent_routes.store, "project_agent_task_creation"),
        ]
        for pt in self.patches:
            pt.start()
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        for pt in self.patches:
            pt.stop()
        self.env_patch.stop()
        self._td.cleanup()

    def _signed(self, **overrides) -> dict:
        kwargs = {
            "dispatch_id": "DSP-HTTP-1",
            "idempotency_key": "1" * 64,
            "work_order_id": "WO-A",
            "work_order_payload_sha256": self.wo_sha,
            "approval_id": "APR-A",
            "project_id": "proj-e2e",
            "repository": "ramgolladi1503-sys/aixion-agent-os",
            "external_agent_id": self.agent.id,
            "scope_contract_id": self.contract["contract_id"],
            "scope_contract_sha256": self.contract["contract_sha256"],
            "key_id": self.key_id,
            "secret": self.secret,
        }
        kwargs.update(overrides)
        return build_signed_dispatch_receipt(**kwargs)

    def _post(self, env: dict):
        return self.client.post(
            "/agents/tasks/from-dispatch",
            json={
                "receipt": env["receipt"],
                "key_id": env["key_id"],
                "signature": env["signature"],
            },
        )

    def test_01_full_chain_approved_wo_to_http_task_to_hook_guard(self) -> None:
        env = self._signed()
        resp = self._post(env)
        self.assertEqual(resp.status_code, 200, resp.text)
        task = resp.json()
        self.assertTrue(task["scope_governed"])
        self.assertEqual(task["scope_contract_sha256"], self.contract["contract_sha256"])
        self.assertEqual(task["source_work_order_id"], "WO-A")

        # Now fetch exact created task via GET /agents/tasks/{task_id} and feed into hook guard!
        get_resp = self.client.get(f"/agents/tasks/{task['id']}")
        self.assertEqual(get_resp.status_code, 200, get_resp.text)
        fetched_task = get_resp.json()

        cfg = {
            "project_id": "proj-e2e",
            "agent_id": self.agent.id,
            "task_id": task["id"],
            "scope_contract_path": str(self.contract_path),
            "scope_contract_sha256": self.contract["contract_sha256"],
            "scope_governed": True,
        }
        allow = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": "docs/allowed.md"},
            config=cfg,
            authoritative_task_fetcher=lambda: fetched_task,
        )
        self.assertTrue(allow.allowed)
        self.assertEqual(allow.code, "SCOPE_OK")

        deny = check_scope_contract(
            tool_name="write_file",
            tool_args={"path": ".env"},
            config=cfg,
            authoritative_task_fetcher=lambda: fetched_task,
        )
        self.assertFalse(deny.allowed)
        self.assertEqual(deny.code, "FORBIDDEN_PATH")

    def test_02_approval_a_cannot_authorize_wo_b(self) -> None:
        env = self._signed(work_order_id="WO-B", idempotency_key="2" * 64)
        resp = self._post(env)
        self.assertEqual(resp.status_code, 403, resp.text)
        self.assertIn("work_order_id", resp.text)

    def test_03_contract_hash_substitution_rejected(self) -> None:
        env = self._signed(scope_contract_sha256="9" * 64, idempotency_key="3" * 64)
        resp = self._post(env)
        self.assertEqual(resp.status_code, 403, resp.text)
        self.assertIn("scope_contract_sha256", resp.text)

    def test_04_repository_mismatch_rejected(self) -> None:
        env = self._signed(repository="ramgolladi1503-sys/other-repo", idempotency_key="4" * 64)
        resp = self._post(env)
        self.assertEqual(resp.status_code, 403, resp.text)
        self.assertIn("repository", resp.text)

    def test_05_expired_and_cancelled_approvals_rejected(self) -> None:
        env_exp = self._signed(approval_id="APR-EXPIRED", work_order_id="WO-EXP", idempotency_key="5" * 64)
        self.assertEqual(self._post(env_exp).status_code, 403)
        env_can = self._signed(approval_id="APR-CANCELLED", work_order_id="WO-CAN", idempotency_key="6" * 64)
        self.assertEqual(self._post(env_can).status_code, 403)

    def test_06_replay_idempotent_and_conflict_rejected(self) -> None:
        env = self._signed(idempotency_key="7" * 64)
        r1 = self._post(env)
        r2 = self._post(env)
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r1.json()["id"], r2.json()["id"])

        conflict = self._signed(dispatch_id="DSP-DIFFERENT", idempotency_key="7" * 64)
        r3 = self._post(conflict)
        self.assertEqual(r3.status_code, 409)

    def test_07_concurrent_identical_dispatch_creates_one_task(self) -> None:
        env = self._signed(idempotency_key="8" * 64)
        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(self._post, env)
            f2 = pool.submit(self._post, env)
            r1, r2 = f1.result(), f2.result()
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r1.json()["id"], r2.json()["id"])

    def test_08_network_failure_fails_closed(self) -> None:
        env = self._signed()
        with self.assertRaises(RuntimeError):
            deliver_receipt_to_control_tower(
                base_url="http://127.0.0.1:1",
                signed_receipt_envelope=env,
                timeout=1.0,
            )


if __name__ == "__main__":
    unittest.main()
