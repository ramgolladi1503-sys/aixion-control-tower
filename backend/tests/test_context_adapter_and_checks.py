from __future__ import annotations

import hashlib
import hmac
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.delivery.persistence import SQLiteDeliveryRepository
from app.delivery.webhook_routes import build_github_webhook_router
from integrations.context_adapter import (
    ContextAdapterError,
    compute_packet_hash,
    dispatch_context_packet,
)

SECRET = "whsec_pk08a_test_only"


def _make_packet(*, expires_offset_s: int = 300, secret_text: str = "") -> dict:
    pkt = {
        "project_id": "proj_sandbox_c",
        "story_id": "story_pk08a",
        "role": "IMPLEMENTER",
        "provider": "ANTIGRAVITY",
        "objective_id": "obj_1",
        "objective_version": 1,
        "objective_statement": f"Fix CI check safely. {secret_text}".strip(),
        "requirement_refs": [],
        "architecture_constraints": [],
        "repository_full_name": "ramgolladi1503-sys/poket-sandbox-test",
        "commit_sha": "7d55a10fea728399e987ad98e2ac4bfe47057188",
        "acceptance_criteria": ["CI passes"],
        "allowed_tools": ["read_file", "edit_file"],
        "deliverables": ["PR #1"],
        "evidence_expectations": ["CI_CHECK"],
        "source_revisions": {"objective_version": 1},
        "expires_at": (datetime.now(timezone.utc) + timedelta(seconds=expires_offset_s)).isoformat(),
    }
    pkt["packet_hash"] = compute_packet_hash(pkt)
    return pkt


def test_context_adapter_rejects_tampered_expired_cross_project_and_unredacted_secret(tmp_path):
    db = tmp_path / "pk08a.sqlite3"
    launched = False

    def should_not_run(_pkt):
        nonlocal launched
        launched = True
        return {}

    # 1. Tampered hash
    bad_hash = _make_packet()
    bad_hash["objective_statement"] = "Tampered!"
    with pytest.raises(ContextAdapterError) as exc:
        dispatch_context_packet(
            db_path=db, packet=bad_hash, task_id="t1", expected_project_id="proj_sandbox_c",
            provider="ANTIGRAVITY", provider_version="1.6.2", launch_mode="cli_json", runner=should_not_run,
        )
    assert exc.value.code == "INVALID_PACKET_HASH"

    # 2. Expired packet
    expired = _make_packet(expires_offset_s=-30)
    with pytest.raises(ContextAdapterError) as exc:
        dispatch_context_packet(
            db_path=db, packet=expired, task_id="t2", expected_project_id="proj_sandbox_c",
            provider="ANTIGRAVITY", provider_version="1.6.2", launch_mode="cli_json", runner=should_not_run,
        )
    assert exc.value.code == "PACKET_EXPIRED"

    # 3. Cross-project packet
    cross = _make_packet()
    with pytest.raises(ContextAdapterError) as exc:
        dispatch_context_packet(
            db_path=db, packet=cross, task_id="t3", expected_project_id="proj_other",
            provider="ANTIGRAVITY", provider_version="1.6.2", launch_mode="cli_json", runner=should_not_run,
        )
    assert exc.value.code == "CROSS_PROJECT_DENIED"

    # 4. Unredacted secret in packet
    leaky = _make_packet(secret_text="ghp_abcdefghijklmnopqrstuvwxyz123456")
    with pytest.raises(ContextAdapterError) as exc:
        dispatch_context_packet(
            db_path=db, packet=leaky, task_id="t4", expected_project_id="proj_sandbox_c",
            provider="ANTIGRAVITY", provider_version="1.6.2", launch_mode="cli_json", runner=should_not_run,
        )
    assert exc.value.code == "UNREDACTED_SECRET"

    assert launched is False


def test_context_adapter_ack_binding_missing_ack_and_duplicate_idempotency(tmp_path):
    db = tmp_path / "pk08a_ack.sqlite3"
    pkt = _make_packet()
    calls = 0

    def valid_runner(p):
        nonlocal calls
        calls += 1
        return {
            "task_id": "task_pk08a_1",
            "session_id": "sess_real_001",
            "packet_hash": p["packet_hash"],
        }

    # Missing/mismatched ack fails closed
    with pytest.raises(ContextAdapterError) as exc:
        dispatch_context_packet(
            db_path=db, packet=pkt, task_id="task_pk08a_1", expected_project_id="proj_sandbox_c",
            provider="ANTIGRAVITY", provider_version="1.6.2", launch_mode="cli_json",
            runner=lambda p: {"task_id": "task_pk08a_1", "session_id": "sess_x", "packet_hash": "sha256:wrong"},
        )
    assert exc.value.code == "MISSING_OR_MISMATCHED_ACK"

    # Valid ack succeeds and persists
    ack1 = dispatch_context_packet(
        db_path=db, packet=pkt, task_id="task_pk08a_1", expected_project_id="proj_sandbox_c",
        provider="ANTIGRAVITY", provider_version="1.6.2", launch_mode="cli_json", runner=valid_runner,
    )
    assert ack1.outcome == "ACKNOWLEDGED"
    assert ack1.session_id == "sess_real_001"
    assert ack1.packet_hash == pkt["packet_hash"]
    assert calls == 1

    # Repeated/restarted dispatch returns DUPLICATE_IGNORED without launching provider again
    ack2 = dispatch_context_packet(
        db_path=db, packet=pkt, task_id="task_pk08a_1", expected_project_id="proj_sandbox_c",
        provider="ANTIGRAVITY", provider_version="1.6.2", launch_mode="cli_json", runner=valid_runner,
    )
    assert ack2.outcome == "DUPLICATE_IGNORED"
    assert ack2.session_id == "sess_real_001"
    assert calls == 1


def test_same_name_check_runs_across_ids_and_shas_stay_distinct(tmp_path):
    db = tmp_path / "checks.sqlite3"
    repo = SQLiteDeliveryRepository(db)
    repo.migrate()
    repo.upsert_installation(
        installation_id=196309567,
        workspace_id="ws_stage_c",
        account_login="ramgolladi1503-sys",
        permissions={"metadata": "read", "checks": "read"},
        project_repo_map={"ramgolladi1503-sys/poket-sandbox-test": "proj_sandbox_c"},
    )
    app = FastAPI()
    app.include_router(
        build_github_webhook_router(
            repository=repo, webhook_secret=SECRET, enabled=True, expected_workspace_id="ws_stage_c"
        )
    )

    def send_check(client, delivery_id: str, cr_id: int, sha: str, status: str, conclusion: str | None):
        raw = json.dumps(
            {
                "action": "completed" if status == "completed" else "created",
                "installation": {"id": 196309567},
                "repository": {"full_name": "ramgolladi1503-sys/poket-sandbox-test"},
                "check_run": {
                    "id": cr_id,
                    "name": "sandbox-ci",
                    "status": status,
                    "conclusion": conclusion,
                    "head_sha": sha,
                    "check_suite": {"id": 555},
                    "completed_at": "2026-12-23T00:05:00Z",
                },
            }
        ).encode("utf-8")
        sig = "sha256=" + hmac.new(SECRET.encode(), raw, hashlib.sha256).hexdigest()
        return client.post(
            "/webhooks/github",
            content=raw,
            headers={"X-GitHub-Event": "check_run", "X-Hub-Signature-256": sig, "X-GitHub-Delivery": delivery_id},
        )

    with TestClient(app) as client:
        assert send_check(client, "c1", 1001, "sha_old", "completed", "failure").json()["outcome"] == "PROCESSED"
        assert send_check(client, "c2", 1002, "sha_new", "completed", "success").json()["outcome"] == "PROCESSED"
        # Stale regression on old run id MUST NOT touch either run
        assert send_check(client, "c3", 1001, "sha_old", "in_progress", None).json()["outcome"] == "STALE_IGNORED"

    state = repo.get_repo(196309567, "ramgolladi1503-sys/poket-sandbox-test")["check_runs"]
    assert len(state) == 2
    assert state["1001:sha_old"]["conclusion"] == "failure"
    assert state["1002:sha_new"]["conclusion"] == "success"
    assert state["1002:sha_new"]["check_suite_id"] == 555
