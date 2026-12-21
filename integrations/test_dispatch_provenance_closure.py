"""End-to-end adversarial tests for authenticated dispatch provenance & immutable AgentTask persistence.

Covers all 18 Stage E scenarios using:
- Real SQLiteAgentTaskRepository (temp DB, WAL/BEGIN IMMEDIATE, concurrent threads).
- Real Pydantic AgentTask models and validators.
- Cross-repo HMAC-SHA256 signer (aixion-agent-os) -> verifier (aixion-control-tower).
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

_ACT_ROOT = Path(__file__).resolve().parent.parent
_ACT_BACKEND = _ACT_ROOT / "backend"
_AOS_ROOT = Path("/Users/madhuram/AixionLab/aixion-agent-os")
for p in (str(_ACT_ROOT), str(_ACT_BACKEND), str(_AOS_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.agent_task_models import (
    AgentTask,
    AgentTaskCreate,
    AgentTaskEvent,
    AgentTaskEventType,
    AgentTaskStatus,
    assert_agent_task_scope_binding_immutable,
    validate_agent_task_scope_binding,
)
from app.agent_task_repository import AgentTaskRepositoryConflict, SQLiteAgentTaskRepository
from app.dispatch_receipt import (
    DispatchReceiptError,
    sign_dispatch_receipt,
    verify_dispatch_receipt,
)
from app.models import AuditEvent, Project
from supervisor.dispatch_receipt import build_signed_dispatch_receipt


def _init_sqlite_kv(db_path: Path) -> None:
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
        project = Project(
            id="proj-1",
            name="Aixion Test Project",
            workspace_id="ws-1",
        )
        conn.execute(
            "INSERT INTO kv_store(entity_type, entity_id, payload) VALUES (?, ?, ?)",
            ("project", project.id, project.model_dump_json()),
        )
        conn.commit()


class TestDispatchProvenanceClosure(unittest.TestCase):
    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory(prefix="sh_prov_")
        self.tmp = Path(self._td.name)
        self.db_path = self.tmp / "act.sqlite3"
        _init_sqlite_kv(self.db_path)

        def _connect() -> sqlite3.Connection:
            return sqlite3.connect(str(self.db_path), timeout=10.0, isolation_level=None)

        self.repo = SQLiteAgentTaskRepository(_connect)
        self.key_id = "aos-key-2026-01"
        self.secret = "test-only-server-managed-hmac-secret-32bytes"
        self.keyring = {self.key_id: self.secret}
        self.wo_sha = "1" * 64
        self.contract_sha = "2" * 64
        self.idem_key = "3" * 64

    def tearDown(self) -> None:
        self._td.cleanup()

    def _build_env(self, **overrides) -> dict:
        kwargs = {
            "dispatch_id": "DSP-0001",
            "idempotency_key": self.idem_key,
            "work_order_id": "WO-0001",
            "work_order_payload_sha256": self.wo_sha,
            "approval_id": "APR-0001",
            "project_id": "proj-1",
            "repository": "ramgolladi1503-sys/aixion-agent-os",
            "external_agent_id": "agent-1",
            "scope_contract_id": "SC-0001",
            "scope_contract_sha256": self.contract_sha,
            "key_id": self.key_id,
            "secret": self.secret,
            "approval_hash_version": "v2",
            "ttl_seconds": 300,
        }
        kwargs.update(overrides)
        return build_signed_dispatch_receipt(**kwargs)

    def _make_governed_task(self, task_id: str, verified) -> tuple[AgentTask, AgentTaskEvent, AuditEvent]:
        task = AgentTask(
            id=task_id,
            project_id=verified.project_id,
            workspace_id="ws-1",
            external_agent_id=verified.external_agent_id,
            approval_request_id=verified.approval_id,
            repository=verified.repository,
            title="Governed task",
            goal="Verify provenance",
            status=AgentTaskStatus.APPROVED,
            scope_governed=True,
            scope_contract_id=verified.scope_contract_id,
            scope_contract_sha256=verified.scope_contract_sha256,
            source_dispatch_id=verified.dispatch_id,
            source_work_order_id=verified.work_order_id,
            source_work_order_sha256=verified.work_order_payload_sha256,
            source_idempotency_key=verified.idempotency_key,
        )
        event = AgentTaskEvent(
            task_id=task.id,
            event_type=AgentTaskEventType.TASK_CREATED,
            status=task.status,
            actor="agent:agent-1",
        )
        audit = AuditEvent(
            event_type="agent_task.created_from_dispatch",
            entity_id=task.id,
            workspace_id=task.workspace_id,
            actor="agent:agent-1",
        )
        return task, event, audit

    def test_01_authorized_v2_receipt_and_cross_repo_parity(self) -> None:
        env = self._build_env()
        verified = verify_dispatch_receipt(
            env["receipt"],
            key_id=env["key_id"],
            signature=env["signature"],
            keyring=self.keyring,
            expected_project_id="proj-1",
            expected_repository="ramgolladi1503-sys/aixion-agent-os",
            expected_agent_id="agent-1",
            approval_verifier=lambda v: (v.approval_id == "APR-0001", "ok"),
        )
        self.assertEqual(verified.receipt_sha256, env["receipt_sha256"])
        task, ev, aud = self._make_governed_task("agent_task_01", verified)
        persisted, created = self.repo.create_from_dispatch(
            task=task, event=ev, audit=aud,
            idempotency_key=verified.idempotency_key,
            receipt_sha256=verified.receipt_sha256,
        )
        self.assertTrue(created)
        self.assertEqual(persisted.scope_contract_sha256, self.contract_sha)
        loaded = self.repo.get("agent_task_01")
        self.assertIsNotNone(loaded)
        self.assertTrue(loaded.scope_governed)
        self.assertEqual(loaded.source_dispatch_id, "DSP-0001")

    def test_02_forged_signature_denied(self) -> None:
        env = self._build_env()
        with self.assertRaises(DispatchReceiptError) as ctx:
            verify_dispatch_receipt(
                env["receipt"],
                key_id=env["key_id"],
                signature="0" * 64,
                keyring=self.keyring,
            )
        self.assertEqual(ctx.exception.code, "INVALID_SIGNATURE")

    def test_03_valid_signature_nonexistent_approval_denied(self) -> None:
        env = self._build_env()
        with self.assertRaises(DispatchReceiptError) as ctx:
            verify_dispatch_receipt(
                env["receipt"],
                key_id=env["key_id"],
                signature=env["signature"],
                keyring=self.keyring,
                approval_verifier=lambda _: (False, "Referenced approval does not exist."),
            )
        self.assertEqual(ctx.exception.code, "APPROVAL_VERIFICATION_FAILED")

    def test_04_valid_signature_revoked_approval_denied(self) -> None:
        env = self._build_env()
        with self.assertRaises(DispatchReceiptError) as ctx:
            verify_dispatch_receipt(
                env["receipt"],
                key_id=env["key_id"],
                signature=env["signature"],
                keyring=self.keyring,
                approval_verifier=lambda _: (False, "Referenced approval is REVOKED."),
            )
        self.assertEqual(ctx.exception.code, "APPROVAL_VERIFICATION_FAILED")

    def test_05_tampered_work_order_or_contract_hash_denied(self) -> None:
        env = self._build_env()
        bad_wo = dict(env["receipt"], work_order_payload_sha256="9" * 64)
        with self.assertRaises(DispatchReceiptError) as ctx:
            verify_dispatch_receipt(bad_wo, key_id=env["key_id"], signature=env["signature"], keyring=self.keyring)
        self.assertEqual(ctx.exception.code, "INVALID_SIGNATURE")

        bad_sc = dict(env["receipt"], scope_contract_sha256="8" * 64)
        with self.assertRaises(DispatchReceiptError) as ctx2:
            verify_dispatch_receipt(bad_sc, key_id=env["key_id"], signature=env["signature"], keyring=self.keyring)
        self.assertEqual(ctx2.exception.code, "INVALID_SIGNATURE")

    def test_06_wrong_project_repo_worker_denied(self) -> None:
        env = self._build_env()
        for kwargs, code in (
            ({"expected_project_id": "proj-other"}, "PROJECT_MISMATCH"),
            ({"expected_repository": "org/other"}, "REPOSITORY_MISMATCH"),
            ({"expected_agent_id": "agent-other"}, "AGENT_MISMATCH"),
        ):
            with self.assertRaises(DispatchReceiptError) as ctx:
                verify_dispatch_receipt(
                    env["receipt"], key_id=env["key_id"], signature=env["signature"], keyring=self.keyring, **kwargs
                )
            self.assertEqual(ctx.exception.code, code)

    def test_07_expired_and_future_receipt_denied(self) -> None:
        past = datetime.now(timezone.utc) - timedelta(hours=2)
        env_exp = self._build_env(now=past, ttl_seconds=60)
        with self.assertRaises(DispatchReceiptError) as ctx:
            verify_dispatch_receipt(
                env_exp["receipt"], key_id=env_exp["key_id"], signature=env_exp["signature"], keyring=self.keyring
            )
        self.assertEqual(ctx.exception.code, "RECEIPT_EXPIRED")

        future = datetime.now(timezone.utc) + timedelta(minutes=10)
        env_fut = self._build_env(now=future, ttl_seconds=300)
        with self.assertRaises(DispatchReceiptError) as ctx2:
            verify_dispatch_receipt(
                env_fut["receipt"], key_id=env_fut["key_id"], signature=env_fut["signature"], keyring=self.keyring
            )
        self.assertEqual(ctx2.exception.code, "RECEIPT_FUTURE_DATED")

    def test_08_unknown_signing_key_and_v1_hash_version_denied(self) -> None:
        env = self._build_env()
        with self.assertRaises(DispatchReceiptError) as ctx:
            verify_dispatch_receipt(
                env["receipt"], key_id="unknown-key", signature=env["signature"], keyring=self.keyring
            )
        self.assertEqual(ctx.exception.code, "UNKNOWN_SIGNING_KEY")

        env_v1 = self._build_env(approval_hash_version="v1")
        with self.assertRaises(DispatchReceiptError) as ctx2:
            verify_dispatch_receipt(
                env_v1["receipt"], key_id=env_v1["key_id"], signature=env_v1["signature"], keyring=self.keyring
            )
        self.assertEqual(ctx2.exception.code, "INVALID_APPROVAL_HASH_VERSION")

    def test_09_replay_idempotent_and_conflicting_key_denied(self) -> None:
        env = self._build_env()
        v1 = verify_dispatch_receipt(env["receipt"], key_id=env["key_id"], signature=env["signature"], keyring=self.keyring)
        t1, e1, a1 = self._make_governed_task("agent_task_rep_1", v1)
        p1, c1 = self.repo.create_from_dispatch(
            task=t1, event=e1, audit=a1, idempotency_key=v1.idempotency_key, receipt_sha256=v1.receipt_sha256
        )
        self.assertTrue(c1)

        # Replay identical receipt -> returns existing task, created=False
        t2, e2, a2 = self._make_governed_task("agent_task_rep_2", v1)
        p2, c2 = self.repo.create_from_dispatch(
            task=t2, event=e2, audit=a2, idempotency_key=v1.idempotency_key, receipt_sha256=v1.receipt_sha256
        )
        self.assertFalse(c2)
        self.assertEqual(p2.id, p1.id)

        # Same idempotency_key with different receipt hash -> CONFLICT
        env_conflict = self._build_env(dispatch_id="DSP-CONFLICT")
        vc = verify_dispatch_receipt(
            env_conflict["receipt"], key_id=env_conflict["key_id"], signature=env_conflict["signature"], keyring=self.keyring
        )
        t3, e3, a3 = self._make_governed_task("agent_task_rep_3", vc)
        with self.assertRaises(AgentTaskRepositoryConflict):
            self.repo.create_from_dispatch(
                task=t3, event=e3, audit=a3, idempotency_key=vc.idempotency_key, receipt_sha256=vc.receipt_sha256
            )

    def test_10_two_concurrent_identical_dispatches_create_one_task(self) -> None:
        env = self._build_env(idempotency_key="4" * 64)
        v = verify_dispatch_receipt(env["receipt"], key_id=env["key_id"], signature=env["signature"], keyring=self.keyring)

        def _worker(tid: str):
            t, e, a = self._make_governed_task(tid, v)
            return self.repo.create_from_dispatch(
                task=t, event=e, audit=a, idempotency_key=v.idempotency_key, receipt_sha256=v.receipt_sha256
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(_worker, "agent_task_conc_1")
            f2 = pool.submit(_worker, "agent_task_conc_2")
            r1 = f1.result()
            r2 = f2.result()

        self.assertEqual(r1[0].id, r2[0].id)
        self.assertEqual(sorted([r1[1], r2[1]]), [False, True])

    def test_11_immutability_and_legacy_compatibility(self) -> None:
        # Client schema excludes server-only fields
        for fld in ("scope_governed", "scope_contract_id", "scope_contract_sha256",
                    "source_dispatch_id", "source_work_order_id", "source_work_order_sha256", "source_idempotency_key"):
            self.assertNotIn(fld, AgentTaskCreate.model_fields)

        gov = AgentTask(
            id="agent_task_imm",
            project_id="proj-1",
            workspace_id="ws-1",
            title="t", goal="g",
            scope_governed=True,
            scope_contract_id="SC-1",
            scope_contract_sha256="a" * 64,
            source_dispatch_id="DSP-1",
            source_work_order_id="WO-1",
            source_work_order_sha256="b" * 64,
            source_idempotency_key="c" * 64,
        )
        validate_agent_task_scope_binding(gov)

        # Contract reassignment, downgrade, identity swap, provenance swap all rejected
        for patch in (
            {"scope_contract_id": "SC-OTHER"},
            {"scope_contract_sha256": "d" * 64},
            {"scope_governed": False, "scope_contract_id": None, "scope_contract_sha256": None,
             "source_dispatch_id": None, "source_work_order_id": None,
             "source_work_order_sha256": None, "source_idempotency_key": None},
            {"project_id": "proj-other"},
            {"source_dispatch_id": "DSP-OTHER"},
        ):
            with self.assertRaises(ValueError):
                assert_agent_task_scope_binding_immutable(gov, gov.model_copy(update=patch))

        # Legacy task deserialization stays explicitly legacy and cannot upgrade
        legacy = AgentTask.model_validate_json(json.dumps({"id": "agent_task_old", "title": "old", "goal": "legacy"}))
        self.assertFalse(legacy.scope_governed)
        validate_agent_task_scope_binding(legacy)
        with self.assertRaises(ValueError):
            assert_agent_task_scope_binding_immutable(
                legacy,
                legacy.model_copy(update={"scope_governed": True, "scope_contract_id": "SC-1", "scope_contract_sha256": "a" * 64}),
            )


if __name__ == "__main__":
    unittest.main()
