"""Feature-flagged authenticated HTTP surface for governed multi-provider handoffs (PK-09B).

Disabled by default. Enable only with `AIXION_HANDOFF_ROUTES_ENABLED=true`.
When disabled, every endpoint returns HTTP 404 without mutating state.
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field

from .agent_auth import require_external_agent
from .auth import require_roles, require_user
from .models import AuthUser, ExternalAgent, UserRole
from .settings import get_settings
from .workspace_access import workspace_id_for_user

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from integrations.handoff_envelope import (  # noqa: E402
    HandoffError,
    HandoffRecord,
    acknowledge_handoff,
    build_handoff_envelope,
    create_handoff,
    decide_handoff,
    get_handoff,
    list_handoff_events,
    list_handoffs,
    request_human_review,
    start_target_run,
    submit_target_result,
)

router = APIRouter(prefix="/handoffs", tags=["handoffs"])


def handoff_routes_enabled() -> bool:
    return os.getenv("AIXION_HANDOFF_ROUTES_ENABLED", "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _require_enabled() -> None:
    if not handoff_routes_enabled():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Handoff routes are disabled",
        )


def _db_path() -> Path:
    return Path(get_settings().db_path)


def _map_handoff_error(exc: HandoffError) -> HTTPException:
    if exc.code == "HANDOFF_NOT_FOUND":
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{exc.code}: {exc}")
    if exc.code == "REVOKED_CREDENTIAL":
        return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"{exc.code}: {exc}")
    if exc.code in {
        "WORKSPACE_OR_PROJECT_MISMATCH",
        "TARGET_PROVIDER_MISMATCH",
        "SESSION_MISMATCH",
        "HUMAN_DECISION_REQUIRED",
    }:
        return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"{exc.code}: {exc}")
    if exc.code in {
        "DUPLICATE_HANDOFF",
        "DUPLICATE_OR_CONFLICTING_CLAIM",
        "CONFLICTING_RESULT",
        "INVALID_TRANSITION",
        "HANDOFF_EXPIRED",
        "PACKET_HASH_MISMATCH",
        "STALE_SOURCE_SHA",
        "TAMPERED_ENVELOPE",
        "RESULT_HASH_MISMATCH",
    }:
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"{exc.code}: {exc}")
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"{exc.code}: {exc}")


def _public_record(record: HandoffRecord, event_id: str | None = None) -> dict[str, Any]:
    env = record.envelope
    payload: dict[str, Any] = {
        "handoff_id": record.handoff_id,
        "state": record.state,
        "version": env.version,
        "workspace_id": env.workspace_id,
        "project_id": env.project_id,
        "story_id": env.story_id,
        "task_id": env.task_id,
        "source_provider": env.source_provider,
        "source_provider_version": env.source_provider_version,
        "source_session_id": env.source_session_id,
        "target_provider": env.target_provider,
        "target_provider_version": record.target_provider_version,
        "target_session_id": record.target_session_id,
        "context_packet_hash": env.context_packet_hash,
        "source_commit_sha": env.source_commit_sha,
        "envelope_hash": env.envelope_hash,
        "scoped_objective": env.scoped_objective,
        "allowed_artifacts": list(env.allowed_artifacts),
        "expires_at": env.expires_at,
        "review_independence": record.review_independence,
        "result_summary": record.result_summary,
        "result_hash": record.result_hash,
        "decided_by": record.decided_by,
        "decision_note": record.decision_note,
        "updated_at": record.updated_at,
        # Acceptance never implies merge or release
        "merged": False,
        "released": False,
    }
    if event_id is not None:
        payload["event_id"] = event_id
    return payload


class HandoffCreateRequest(BaseModel):
    project_id: str = Field(min_length=1, max_length=128)
    story_id: str = Field(min_length=1, max_length=128)
    task_id: str = Field(min_length=1, max_length=128)
    source_provider: str = Field(min_length=1, max_length=32)
    source_provider_version: str = Field(min_length=1, max_length=64)
    source_session_id: str = Field(min_length=1, max_length=128)
    target_provider: str = Field(min_length=1, max_length=32)
    context_packet_hash: str = Field(min_length=16, max_length=128)
    source_commit_sha: str = Field(min_length=7, max_length=40)
    scoped_objective: str = Field(min_length=1, max_length=2000)
    allowed_artifacts: list[str] = Field(min_length=1, max_length=50)
    ttl_seconds: int = Field(default=300, ge=30, le=3600)
    handoff_id: str | None = Field(default=None, max_length=64)


class HandoffAckRequest(BaseModel):
    target_provider_version: str = Field(min_length=1, max_length=64)
    target_session_id: str = Field(min_length=1, max_length=128)
    project_id: str = Field(min_length=1, max_length=128)
    expected_context_packet_hash: str = Field(min_length=16, max_length=128)
    expected_source_commit_sha: str = Field(min_length=7, max_length=40)


class HandoffStartRequest(BaseModel):
    target_session_id: str = Field(min_length=1, max_length=128)


class HandoffResultRequest(BaseModel):
    target_session_id: str = Field(min_length=1, max_length=128)
    result_summary: str = Field(min_length=1, max_length=2000)
    result_hash: str = Field(min_length=16, max_length=128)


class HandoffDecisionRequest(BaseModel):
    decision: str = Field(pattern="^(ACCEPTED|REJECTED|BLOCKED)$")
    expected_result_hash: str = Field(min_length=16, max_length=128)
    expected_source_commit_sha: str = Field(min_length=7, max_length=40)
    note: str = Field(default="", max_length=1000)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_handoff_endpoint(
    payload: HandoffCreateRequest,
    user: AuthUser = Depends(require_roles(UserRole.OWNER, UserRole.MAINTAINER)),
) -> dict[str, Any]:
    _require_enabled()
    now = datetime.now(timezone.utc)
    ws_id = workspace_id_for_user(user)
    try:
        envelope = build_handoff_envelope(
            handoff_id=payload.handoff_id,
            workspace_id=ws_id,
            project_id=payload.project_id,
            story_id=payload.story_id,
            task_id=payload.task_id,
            source_provider=payload.source_provider,
            source_provider_version=payload.source_provider_version,
            source_session_id=payload.source_session_id,
            target_provider=payload.target_provider,
            context_packet_hash=payload.context_packet_hash,
            source_commit_sha=payload.source_commit_sha,
            scoped_objective=payload.scoped_objective,
            allowed_artifacts=payload.allowed_artifacts,
            expires_at=(now + timedelta(seconds=payload.ttl_seconds)).isoformat(),
            provenance={"created_by": user.id, "created_by_role": user.role.value},
        )
        record, ev_id = create_handoff(_db_path(), envelope, now=now)
    except HandoffError as exc:
        raise _map_handoff_error(exc) from exc
    return _public_record(record, event_id=ev_id)


@router.post("/{handoff_id}/acknowledge")
def acknowledge_handoff_endpoint(
    handoff_id: str,
    payload: HandoffAckRequest,
    agent: ExternalAgent = Depends(require_external_agent),
) -> dict[str, Any]:
    _require_enabled()
    provider_val = agent.provider.value if hasattr(agent.provider, "value") else str(agent.provider)
    if payload.project_id not in (agent.allowed_project_ids or []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="PROJECT_SCOPE_DENIED: External agent is not authorized for this project",
        )
    try:
        record, ev_id = acknowledge_handoff(
            _db_path(),
            handoff_id,
            target_provider=provider_val,
            target_provider_version=payload.target_provider_version,
            target_session_id=payload.target_session_id,
            workspace_id=agent.workspace_id,
            project_id=payload.project_id,
            expected_context_packet_hash=payload.expected_context_packet_hash,
            expected_source_commit_sha=payload.expected_source_commit_sha,
            credential_active=bool(agent.enabled),
        )
    except HandoffError as exc:
        raise _map_handoff_error(exc) from exc
    return _public_record(record, event_id=ev_id)


@router.post("/{handoff_id}/start")
def start_handoff_endpoint(
    handoff_id: str,
    payload: HandoffStartRequest,
    agent: ExternalAgent = Depends(require_external_agent),
) -> dict[str, Any]:
    _require_enabled()
    provider_val = agent.provider.value if hasattr(agent.provider, "value") else str(agent.provider)
    try:
        existing = get_handoff(_db_path(), handoff_id)
        if existing is None:
            raise HandoffError("HANDOFF_NOT_FOUND", f"Unknown handoff_id: {handoff_id}")
        if existing.envelope.workspace_id != agent.workspace_id:
            raise HandoffError("WORKSPACE_OR_PROJECT_MISMATCH", "Cross-workspace access denied")
        record, ev_id = start_target_run(
            _db_path(),
            handoff_id,
            target_provider=provider_val,
            target_session_id=payload.target_session_id,
        )
    except HandoffError as exc:
        raise _map_handoff_error(exc) from exc
    return _public_record(record, event_id=ev_id)


@router.post("/{handoff_id}/result")
def submit_handoff_result_endpoint(
    handoff_id: str,
    payload: HandoffResultRequest,
    agent: ExternalAgent = Depends(require_external_agent),
) -> dict[str, Any]:
    _require_enabled()
    provider_val = agent.provider.value if hasattr(agent.provider, "value") else str(agent.provider)
    try:
        existing = get_handoff(_db_path(), handoff_id)
        if existing is None:
            raise HandoffError("HANDOFF_NOT_FOUND", f"Unknown handoff_id: {handoff_id}")
        if existing.envelope.workspace_id != agent.workspace_id:
            raise HandoffError("WORKSPACE_OR_PROJECT_MISMATCH", "Cross-workspace access denied")
        record, ev_id = submit_target_result(
            _db_path(),
            handoff_id,
            target_provider=provider_val,
            target_session_id=payload.target_session_id,
            result_summary=payload.result_summary,
            result_hash=payload.result_hash,
        )
    except HandoffError as exc:
        raise _map_handoff_error(exc) from exc
    return _public_record(record, event_id=ev_id)


@router.post("/{handoff_id}/request-review")
def request_review_endpoint(
    handoff_id: str,
    user: AuthUser = Depends(require_roles(UserRole.OWNER, UserRole.MAINTAINER)),
) -> dict[str, Any]:
    _require_enabled()
    ws_id = workspace_id_for_user(user)
    try:
        existing = get_handoff(_db_path(), handoff_id)
        if existing is None:
            raise HandoffError("HANDOFF_NOT_FOUND", f"Unknown handoff_id: {handoff_id}")
        if existing.envelope.workspace_id != ws_id:
            raise HandoffError("WORKSPACE_OR_PROJECT_MISMATCH", "Cross-workspace access denied")
        record, ev_id = request_human_review(_db_path(), handoff_id, actor=user.id)
    except HandoffError as exc:
        raise _map_handoff_error(exc) from exc
    return _public_record(record, event_id=ev_id)


@router.post("/{handoff_id}/decision")
def decide_handoff_endpoint(
    handoff_id: str,
    payload: HandoffDecisionRequest,
    user: AuthUser = Depends(require_roles(UserRole.OWNER, UserRole.MAINTAINER)),
) -> dict[str, Any]:
    _require_enabled()
    ws_id = workspace_id_for_user(user)
    try:
        existing = get_handoff(_db_path(), handoff_id)
        if existing is None:
            raise HandoffError("HANDOFF_NOT_FOUND", f"Unknown handoff_id: {handoff_id}")
        if existing.envelope.workspace_id != ws_id:
            raise HandoffError("WORKSPACE_OR_PROJECT_MISMATCH", "Cross-workspace access denied")
        if existing.result_hash != payload.expected_result_hash:
            raise HandoffError(
                "RESULT_HASH_MISMATCH",
                "expected_result_hash does not match submitted target result hash",
            )
        if existing.envelope.source_commit_sha != payload.expected_source_commit_sha.strip().lower():
            raise HandoffError(
                "STALE_SOURCE_SHA",
                "expected_source_commit_sha does not match handoff envelope commit SHA",
            )
        # Always bind human_actor to authenticated user.id (never caller-supplied)
        record, ev_id = decide_handoff(
            _db_path(),
            handoff_id,
            decision=payload.decision,
            human_actor=user.id,
            note=payload.note,
        )
    except HandoffError as exc:
        raise _map_handoff_error(exc) from exc
    return _public_record(record, event_id=ev_id)


@router.get("")
def list_handoffs_endpoint(
    state: str | None = None,
    limit: int = 50,
    offset: int = 0,
    user: AuthUser = Depends(require_user),
) -> dict[str, Any]:
    _require_enabled()
    if limit < 1 or limit > 100 or offset < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="limit must be 1..100 and offset must be >= 0",
        )
    ws_id = workspace_id_for_user(user)
    try:
        items, total = list_handoffs(
            _db_path(),
            workspace_id=ws_id,
            state=state,
            limit=limit,
            offset=offset,
        )
    except HandoffError as exc:
        raise _map_handoff_error(exc) from exc
    return {
        "handoffs": [_public_record(r) for r in items],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/{handoff_id}")
def get_handoff_endpoint(
    handoff_id: str,
    user: AuthUser = Depends(require_user),
) -> dict[str, Any]:
    _require_enabled()
    record = get_handoff(_db_path(), handoff_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Handoff not found")
    if record.envelope.workspace_id != workspace_id_for_user(user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cross-workspace access denied")
    return _public_record(record)


@router.get("/{handoff_id}/events")
def list_handoff_events_endpoint(
    handoff_id: str,
    user: AuthUser = Depends(require_user),
) -> dict[str, Any]:
    _require_enabled()
    record = get_handoff(_db_path(), handoff_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Handoff not found")
    if record.envelope.workspace_id != workspace_id_for_user(user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cross-workspace access denied")
    return {
        "handoff_id": handoff_id,
        "state": record.state,
        "events": list_handoff_events(_db_path(), handoff_id),
    }
