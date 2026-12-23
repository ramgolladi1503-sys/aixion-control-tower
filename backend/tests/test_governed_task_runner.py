from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from integrations.context_adapter import compute_packet_hash
from integrations.governed_task_runner import (
    GovernedTaskError,
    apply_decision_and_resolve,
    get_task_record,
    open_pending_governed_task,
)


def _packet() -> dict:
    pkt = {
        "project_id": "proj_pk08d",
        "story_id": "story_pk08d",
        "role": "IMPLEMENTER",
        "provider": "ANTIGRAVITY",
        "objective_id": "obj_pk08d",
        "objective_version": 1,
        "objective_statement": "Prove fail-closed governed task lifecycle.",
        "requirement_refs": [],
        "architecture_constraints": [],
        "repository_full_name": "ramgolladi1503-sys/poket-sandbox-test",
        "commit_sha": "7d55a10fea728399e987ad98e2ac4bfe47057188",
        "acceptance_criteria": ["Marker created only on exact APPROVE"],
        "allowed_tools": [],
        "deliverables": ["marker"],
        "evidence_expectations": ["session_id", "packet_hash"],
        "source_revisions": {"objective_version": 1},
        "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
    }
    pkt["packet_hash"] = compute_packet_hash(pkt)
    return pkt


def _open(tmp_path: Path, task_id: str, ttl_s: int = 300):
    db = tmp_path / "pk08d.sqlite3"
    pkt = _packet()
    ack, rec = open_pending_governed_task(
        db_path=db,
        packet=pkt,
        task_id=task_id,
        expected_project_id="proj_pk08d",
        provider="ANTIGRAVITY",
        provider_version="1.6.2",
        launch_mode="agy_cli_json_readonly",
        approval_ttl_seconds=ttl_s,
        ack_runner=lambda p: {
            "task_id": task_id,
            "session_id": f"sess_{task_id}",
            "packet_hash": p["packet_hash"],
        },
    )
    return db, pkt, ack, rec


def test_negative_stale_or_mismatched_binding_never_resumes(tmp_path):
    db, pkt, ack, rec = _open(tmp_path, "task_mismatch")
    marker = tmp_path / "should_not_exist.txt"

    # Wrong session_id -> blocked, marker absent
    with pytest.raises(GovernedTaskError) as exc1:
        apply_decision_and_resolve(
            db_path=db,
            task_id="task_mismatch",
            expected_session_id="sess_wrong",
            expected_packet_hash=pkt["packet_hash"],
            decision="APPROVE",
            decided_by="founder",
            on_approved_resume=lambda _: marker.write_text("bad"),
        )
    assert exc1.value.code == "SESSION_MISMATCH"
    assert not marker.exists()

    # Wrong packet_hash -> blocked, marker absent
    with pytest.raises(GovernedTaskError) as exc2:
        apply_decision_and_resolve(
            db_path=db,
            task_id="task_mismatch",
            expected_session_id=ack.session_id,
            expected_packet_hash="sha256:stale",
            decision="APPROVE",
            decided_by="founder",
            on_approved_resume=lambda _: marker.write_text("bad"),
        )
    assert exc2.value.code == "PACKET_HASH_MISMATCH"
    assert not marker.exists()
    assert get_task_record(db, "task_mismatch").state == "PENDING_APPROVAL"


def test_negative_deny_and_timeout_never_execute_action(tmp_path):
    # Case 1: DENY
    db, pkt, ack, _ = _open(tmp_path, "task_deny")
    marker_deny = tmp_path / "deny.txt"
    res = apply_decision_and_resolve(
        db_path=db,
        task_id="task_deny",
        expected_session_id=ack.session_id,
        expected_packet_hash=pkt["packet_hash"],
        decision="DENY",
        decided_by="founder",
        on_approved_resume=lambda _: marker_deny.write_text("bad"),
    )
    assert res.state == "DENIED_BLOCKED"
    assert res.action_executed is False
    assert not marker_deny.exists()

    # Duplicate decision after DENY -> rejected
    with pytest.raises(GovernedTaskError) as dup:
        apply_decision_and_resolve(
            db_path=db,
            task_id="task_deny",
            expected_session_id=ack.session_id,
            expected_packet_hash=pkt["packet_hash"],
            decision="APPROVE",
            decided_by="founder",
            on_approved_resume=lambda _: marker_deny.write_text("bad"),
        )
    assert dup.value.code == "DUPLICATE_OR_CONFLICTING_DECISION"
    assert not marker_deny.exists()

    # Case 2: TIMEOUT
    db2, pkt2, ack2, _ = _open(tmp_path, "task_timeout", ttl_s=1)
    marker_to = tmp_path / "timeout.txt"
    future = datetime.now(timezone.utc) + timedelta(seconds=10)
    with pytest.raises(GovernedTaskError) as exc_to:
        apply_decision_and_resolve(
            db_path=db2,
            task_id="task_timeout",
            expected_session_id=ack2.session_id,
            expected_packet_hash=pkt2["packet_hash"],
            decision="APPROVE",
            decided_by="founder",
            on_approved_resume=lambda _: marker_to.write_text("bad"),
            now=future,
        )
    assert exc_to.value.code == "APPROVAL_TIMED_OUT"
    assert get_task_record(db2, "task_timeout").state == "TIMED_OUT_BLOCKED"
    assert not marker_to.exists()


def test_approve_resumes_once_and_restart_blocks_duplicate_execution(tmp_path):
    db, pkt, ack, _ = _open(tmp_path, "task_approve")
    marker = tmp_path / "approved.txt"
    runs = 0

    def execute(rec):
        nonlocal runs
        runs += 1
        marker.write_text(f"{rec.task_id}:{rec.session_id}")

    res = apply_decision_and_resolve(
        db_path=db,
        task_id="task_approve",
        expected_session_id=ack.session_id,
        expected_packet_hash=pkt["packet_hash"],
        decision="APPROVE",
        decided_by="founder",
        on_approved_resume=execute,
    )
    assert res.state == "APPROVED_RESUMED"
    assert res.action_executed is True
    assert marker.exists() and runs == 1

    # Simulated restart replay MUST NOT re-execute
    with pytest.raises(GovernedTaskError) as dup:
        apply_decision_and_resolve(
            db_path=db,
            task_id="task_approve",
            expected_session_id=ack.session_id,
            expected_packet_hash=pkt["packet_hash"],
            decision="APPROVE",
            decided_by="founder",
            on_approved_resume=execute,
        )
    assert dup.value.code == "DUPLICATE_OR_CONFLICTING_DECISION"
    assert runs == 1
