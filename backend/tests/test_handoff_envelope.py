"""Adversarial unit and integration tests for PK-09A multi-provider handoff foundation."""

from __future__ import annotations

import concurrent.futures
import dataclasses
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from integrations.handoff_envelope import (
    HandoffError,
    acknowledge_handoff,
    build_handoff_envelope,
    create_handoff,
    decide_handoff,
    get_handoff,
    list_handoff_events,
    request_human_review,
    start_target_run,
    submit_target_result,
)


def _now() -> datetime:
    return datetime(2026, 12, 23, 10, 0, 0, tzinfo=timezone.utc)


def _make_envelope(
    *,
    source_provider: str = "ANTIGRAVITY",
    target_provider: str = "CODEX",
    expires_delta_seconds: int = 300,
    source_commit_sha: str = "475aea9873e7de04b0c4a546883209165188b9c9",
    context_packet_hash: str = "sha256:111122223333444455556666777788889999aaaabbbbccccddddeeeeffff0000",
    handoff_id: str | None = None,
    provenance: dict | None = None,
    scoped_objective: str = "Implement narrow bounded PR check and report diff.",
):
    return build_handoff_envelope(
        handoff_id=handoff_id,
        workspace_id="ws_poket_01",
        project_id="proj_poket_01",
        story_id="story_09a",
        task_id="task_09a_01",
        source_provider=source_provider,
        source_provider_version="1.6.3",
        source_session_id="src_sess_001",
        target_provider=target_provider,
        context_packet_hash=context_packet_hash,
        source_commit_sha=source_commit_sha,
        scoped_objective=scoped_objective,
        allowed_artifacts=["integrations/handoff_envelope.py"],
        expires_at=(_now() + timedelta(seconds=expires_delta_seconds)).isoformat(),
        provenance=provenance or {"created_by": "owner_human"},
    )


def test_full_valid_lifecycle_and_restart_recovery(tmp_path: Path) -> None:
    db = tmp_path / "pk09a.sqlite3"
    env = _make_envelope()
    rec, ev1 = create_handoff(db, env, now=_now())
    assert rec.state == "PREPARED"
    assert rec.review_independence == "INDEPENDENT"
    assert ev1.startswith("hev_")

    rec, _ = acknowledge_handoff(
        db,
        env.handoff_id,
        target_provider="CODEX",
        target_provider_version="0.167.0",
        target_session_id="codex_sess_01",
        workspace_id="ws_poket_01",
        project_id="proj_poket_01",
        expected_context_packet_hash=env.context_packet_hash,
        expected_source_commit_sha=env.source_commit_sha,
        credential_active=True,
        now=_now() + timedelta(seconds=5),
    )
    # Acknowledgement is NEVER completion
    assert rec.state == "TARGET_ACKNOWLEDGED"
    assert rec.result_summary is None

    # Idempotent re-ack by same session is ignored safely
    rec_dup, ev_dup = acknowledge_handoff(
        db,
        env.handoff_id,
        target_provider="CODEX",
        target_provider_version="0.167.0",
        target_session_id="codex_sess_01",
        workspace_id="ws_poket_01",
        project_id="proj_poket_01",
        expected_context_packet_hash=env.context_packet_hash,
        expected_source_commit_sha=env.source_commit_sha,
        credential_active=True,
        now=_now() + timedelta(seconds=6),
    )
    assert rec_dup.state == "TARGET_ACKNOWLEDGED"
    assert ev_dup.startswith("hev_")

    rec, _ = start_target_run(
        db, env.handoff_id, target_provider="CODEX", target_session_id="codex_sess_01",
        now=_now() + timedelta(seconds=10),
    )
    assert rec.state == "TARGET_RUNNING"

    res_hash = "sha256:aaaabbbbccccddddeeeeffff0000111122223333444455556666777788889999"
    rec, _ = submit_target_result(
        db, env.handoff_id, target_provider="CODEX", target_session_id="codex_sess_01",
        result_summary="Created bounded diff and unit tests.", result_hash=res_hash,
        now=_now() + timedelta(seconds=30),
    )
    assert rec.state == "RESULT_SUBMITTED"

    rec, _ = request_human_review(db, env.handoff_id, actor="orchestrator", now=_now() + timedelta(seconds=35))
    assert rec.state == "HUMAN_REVIEW_PENDING"

    # Provider self-approval MUST be blocked
    with pytest.raises(HandoffError) as exc:
        decide_handoff(db, env.handoff_id, decision="ACCEPTED", human_actor="CODEX", now=_now() + timedelta(seconds=40))
    assert exc.value.code == "HUMAN_DECISION_REQUIRED"

    rec, _ = decide_handoff(
        db, env.handoff_id, decision="ACCEPTED", human_actor="owner_human",
        note="Verified diff and tests", now=_now() + timedelta(seconds=45),
    )
    assert rec.state == "ACCEPTED"
    assert rec.decided_by == "owner_human"

    # Restart recovery: fresh read sees exact durable state & event trail
    reloaded = get_handoff(db, env.handoff_id)
    assert reloaded is not None and reloaded.state == "ACCEPTED"
    events = list_handoff_events(db, env.handoff_id)
    assert [e["event_type"] for e in events] == [
        "handoff.prepared",
        "handoff.target_acknowledged",
        "handoff.ack_duplicate_ignored",
        "handoff.target_running",
        "handoff.result_submitted",
        "handoff.human_review_pending",
        "handoff.accepted",
    ]


def test_wrong_provider_workspace_hash_sha_and_revoked_credential_fail_closed(tmp_path: Path) -> None:
    db = tmp_path / "pk09a_neg.sqlite3"
    env = _make_envelope()
    create_handoff(db, env, now=_now())

    cases = [
        dict(target_provider="ANTIGRAVITY", workspace_id="ws_poket_01", project_id="proj_poket_01",
             expected_context_packet_hash=env.context_packet_hash, expected_source_commit_sha=env.source_commit_sha,
             credential_active=True, expected_code="TARGET_PROVIDER_MISMATCH"),
        dict(target_provider="CODEX", workspace_id="ws_OTHER", project_id="proj_poket_01",
             expected_context_packet_hash=env.context_packet_hash, expected_source_commit_sha=env.source_commit_sha,
             credential_active=True, expected_code="WORKSPACE_OR_PROJECT_MISMATCH"),
        dict(target_provider="CODEX", workspace_id="ws_poket_01", project_id="proj_poket_01",
             expected_context_packet_hash="sha256:0000000000000000", expected_source_commit_sha=env.source_commit_sha,
             credential_active=True, expected_code="PACKET_HASH_MISMATCH"),
        dict(target_provider="CODEX", workspace_id="ws_poket_01", project_id="proj_poket_01",
             expected_context_packet_hash=env.context_packet_hash, expected_source_commit_sha="deadbeef",
             credential_active=True, expected_code="STALE_SOURCE_SHA"),
        dict(target_provider="CODEX", workspace_id="ws_poket_01", project_id="proj_poket_01",
             expected_context_packet_hash=env.context_packet_hash, expected_source_commit_sha=env.source_commit_sha,
             credential_active=False, expected_code="REVOKED_CREDENTIAL"),
    ]
    for case in cases:
        code = case.pop("expected_code")
        with pytest.raises(HandoffError) as exc:
            acknowledge_handoff(
                db, env.handoff_id, target_provider_version="0.167.0",
                target_session_id="codex_sess_x", now=_now() + timedelta(seconds=2), **case,
            )
        assert exc.value.code == code
    assert get_handoff(db, env.handoff_id).state == "PREPARED"


def test_expiry_secret_rejection_and_tampered_envelope(tmp_path: Path) -> None:
    db = tmp_path / "pk09a_sec.sqlite3"
    env = _make_envelope(expires_delta_seconds=10)
    create_handoff(db, env, now=_now())

    with pytest.raises(HandoffError) as exc:
        acknowledge_handoff(
            db, env.handoff_id, target_provider="CODEX", target_provider_version="0.167.0",
            target_session_id="codex_sess_exp", workspace_id="ws_poket_01", project_id="proj_poket_01",
            expected_context_packet_hash=env.context_packet_hash, expected_source_commit_sha=env.source_commit_sha,
            credential_active=True, now=_now() + timedelta(seconds=20),
        )
    assert exc.value.code == "HANDOFF_EXPIRED"
    assert get_handoff(db, env.handoff_id).state == "EXPIRED"

    with pytest.raises(HandoffError) as exc2:
        _make_envelope(provenance={"token": "should-never-be-allowed"})
    assert exc2.value.code == "FORBIDDEN_SECRET_FIELD"

    with pytest.raises(HandoffError) as exc3:
        _make_envelope(scoped_objective="Use ghp_1234567890abcdefghij to push")
    assert exc3.value.code == "UNREDACTED_SECRET"

    tampered = dataclasses.replace(env, scoped_objective="tampered objective")
    with pytest.raises(HandoffError) as exc4:
        create_handoff(db, tampered, now=_now())
    assert exc4.value.code == "TAMPERED_ENVELOPE"


def test_concurrent_claims_conflicting_result_denial_and_same_provider_provenance(tmp_path: Path) -> None:
    db = tmp_path / "pk09a_race.sqlite3"
    env = _make_envelope(source_provider="ANTIGRAVITY", target_provider="ANTIGRAVITY")
    rec, _ = create_handoff(db, env, now=_now())
    assert rec.review_independence == "NON_INDEPENDENT"

    def claim(sess: str):
        return acknowledge_handoff(
            db, env.handoff_id, target_provider="ANTIGRAVITY", target_provider_version="1.6.3",
            target_session_id=sess, workspace_id="ws_poket_01", project_id="proj_poket_01",
            expected_context_packet_hash=env.context_packet_hash, expected_source_commit_sha=env.source_commit_sha,
            credential_active=True, now=_now() + timedelta(seconds=1),
        )

    outcomes = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(claim, "sess_A"), pool.submit(claim, "sess_B")]
        for f in futs:
            try:
                outcomes.append(("OK", f.result()[0].target_session_id))
            except HandoffError as e:
                outcomes.append(("ERR", e.code))
    assert sum(1 for k, _ in outcomes if k == "OK") == 1
    assert sum(1 for k, v in outcomes if k == "ERR" and v == "DUPLICATE_OR_CONFLICTING_CLAIM") == 1

    winner = next(v for k, v in outcomes if k == "OK")
    start_target_run(db, env.handoff_id, target_provider="ANTIGRAVITY", target_session_id=winner, now=_now() + timedelta(seconds=2))
    submit_target_result(
        db, env.handoff_id, target_provider="ANTIGRAVITY", target_session_id=winner,
        result_summary="ok", result_hash="sha256:1111111111111111", now=_now() + timedelta(seconds=3),
    )
    with pytest.raises(HandoffError) as exc:
        submit_target_result(
            db, env.handoff_id, target_provider="ANTIGRAVITY", target_session_id=winner,
            result_summary="conflict", result_hash="sha256:2222222222222222", now=_now() + timedelta(seconds=4),
        )
    assert exc.value.code == "CONFLICTING_RESULT"

    # Cancellation / denial transitions
    rec_blk, _ = decide_handoff(db, env.handoff_id, decision="BLOCKED", human_actor="owner_human", now=_now() + timedelta(seconds=5))
    assert rec_blk.state == "BLOCKED"
