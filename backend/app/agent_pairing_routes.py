from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field

from .agent_auth import register_external_agent, to_public_agent
from .agent_credential_models import AgentCreateWithCredentialPolicy
from .application_repository_access import (
    _postgres_auth_selected,
    application_repositories_for_request,
    external_agent_auth_repository_for_request,
    project_repository_for_request,
    workspace_id_for_request,
)
from .auth import require_owner
from .models import (
    AgentAction,
    AgentProvider,
    AuditEvent,
    AuthUser,
    ExternalAgentPublic,
    now_utc,
)
from .store import store

router = APIRouter(prefix="/agents/pairing-codes", tags=["agent-pairing"])
OwnerDependency = Depends(require_owner)

PAIRING_CODE_TTL_SECONDS = 300
EPHEMERAL_TOKEN_TTL_SECONDS = 120
ENTITY_TYPE = "agent_pairing_code"

PAIRING_CONNECTOR_ACTIONS: list[AgentAction] = [
    AgentAction.CREATE_APPROVAL,
    AgentAction.READ_APPROVAL_DECISION,
    AgentAction.CONSUME_APPROVAL_DECISION,
    AgentAction.REPORT_APPROVAL_DELIVERY_FAILURE,
    AgentAction.EXPIRE_OWN_APPROVAL,
]

_pairing_lock = threading.Lock()
# Ephemeral one-time credential handoff strictly in memory; never written to disk or logs.
_ephemeral_tokens: dict[str, tuple[str, datetime]] = {}


class PairingCodeCreateRequest(BaseModel):
    provider: AgentProvider
    project_id: str = Field(min_length=1, max_length=128)
    display_name: str = Field(min_length=1, max_length=120)


class PairingCodeCreateResponse(BaseModel):
    pairing_id: str
    code: str
    qr_payload: str
    provider: AgentProvider
    project_id: str
    display_name: str
    expires_at: str


class PairingCodeRedeemRequest(BaseModel):
    code: str = Field(min_length=8, max_length=256)
    device_label: str = Field(default="", max_length=120)


class PairingCodeRedeemResponse(BaseModel):
    pairing_id: str
    agent: ExternalAgentPublic
    paired_at: str
    device_label: str


class PairingCodeStatusResponse(BaseModel):
    pairing_id: str
    status: str
    expires_at: str
    agent_id: str | None = None
    agent_token: str | None = None


def _hash_code(code: str) -> str:
    return hashlib.sha256(code.strip().encode("utf-8")).hexdigest()


def _parse_iso(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _purge_expired_ephemeral_tokens(current_time: datetime) -> None:
    expired_ids = [
        pid for pid, (_, expires_at) in _ephemeral_tokens.items() if expires_at <= current_time
    ]
    for pid in expired_ids:
        _ephemeral_tokens.pop(pid, None)


def _ensure_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS agent_pairing_codes ("
        "pairing_id TEXT PRIMARY KEY, "
        "payload TEXT NOT NULL"
        ")"
    )


def _save_record(record: dict[str, Any]) -> None:
    with store._connect() as conn:
        _ensure_table(conn)
        conn.execute(
            "INSERT INTO agent_pairing_codes(pairing_id, payload) VALUES(?, ?) "
            "ON CONFLICT(pairing_id) DO UPDATE SET payload=excluded.payload",
            (record["pairing_id"], json.dumps(record)),
        )
        conn.commit()


def _get_record(pairing_id: str) -> dict[str, Any] | None:
    with store._connect() as conn:
        _ensure_table(conn)
        row = conn.execute(
            "SELECT payload FROM agent_pairing_codes WHERE pairing_id=?",
            (pairing_id,),
        ).fetchone()
    return json.loads(row[0]) if row else None


def _list_records() -> list[dict[str, Any]]:
    with store._connect() as conn:
        _ensure_table(conn)
        rows = conn.execute("SELECT payload FROM agent_pairing_codes").fetchall()
    return [json.loads(r[0]) for r in rows]


def _pg_connect(http_request: Request | None):
    """Return the lifespan-owned PostgreSQL connector when PG auth mode is active, else None.

    Fails closed (never silently falls back to SQLite) when PostgreSQL auth mode
    or production mode is selected.
    """
    if not _postgres_auth_selected("agent pairing repository access"):
        return None
    repositories = application_repositories_for_request(http_request)
    runtime = getattr(getattr(http_request, "app", None), "state", None)
    pg_runtime = getattr(runtime, "postgres_runtime", None)
    connect = getattr(pg_runtime, "connect", None)
    if connect is None or getattr(pg_runtime, "repositories", None) is not repositories:
        raise RuntimeError("PostgreSQL pairing connection is unavailable or mismatched")
    return connect


def _pg_save_record(connect, record: dict[str, Any]) -> None:
    from psycopg.types.json import Jsonb

    with connect() as conn:
        conn.execute(
            "INSERT INTO agent_pairing_codes("
            "pairing_id, workspace_id, code_hash, created_by_user_id, expires_at, "
            "used_at, credential_claimed, payload"
            ") VALUES(%s, %s, %s, %s, %s, %s, %s, %s) "
            "ON CONFLICT(pairing_id) DO UPDATE SET "
            "used_at=EXCLUDED.used_at, "
            "credential_claimed=EXCLUDED.credential_claimed, "
            "payload=EXCLUDED.payload",
            (
                record["pairing_id"],
                record["workspace_id"],
                record["code_hash"],
                record["created_by_user_id"],
                record["expires_at"],
                record.get("used_at"),
                bool(record.get("credential_claimed", False)),
                Jsonb(record),
            ),
        )


def _pg_get_record(connect, pairing_id: str) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT payload FROM agent_pairing_codes WHERE pairing_id=%s",
            (pairing_id,),
        ).fetchone()
    if row is None:
        return None
    data = row[0]
    return data if isinstance(data, dict) else json.loads(data)


def _append_audit(
    *,
    action: str,
    entity_type: str,
    entity_id: str,
    workspace_id: str | None,
    user: AuthUser,
    details: dict[str, Any],
    http_request: Request | None = None,
) -> None:
    event = AuditEvent(
        event_type=action,
        entity_type=entity_type,
        entity_id=entity_id,
        workspace_id=workspace_id,
        actor=user.email,
        details=details,
    )
    pg_conn = _pg_connect(http_request)
    if pg_conn is not None:
        from psycopg.types.json import Jsonb

        with pg_conn() as conn:
            conn.execute(
                "INSERT INTO audit_events(event_id,workspace_id,approval_id,entity_type,entity_id,"
                "event_type,actor,details,created_at,payload) "
                "VALUES(%s,%s,NULL,%s,%s,%s,%s,%s,%s,%s)",
                (
                    event.id,
                    event.workspace_id,
                    entity_type,
                    event.entity_id,
                    event.event_type,
                    event.actor,
                    Jsonb(event.details),
                    event.created_at,
                    Jsonb(event.model_dump(mode="json")),
                ),
            )
        return
    with store.atomic():
        store.audit_events.append(event)
        store.persist()


@router.post("", response_model=PairingCodeCreateResponse)
def create_pairing_code(
    payload: PairingCodeCreateRequest,
    user: AuthUser = OwnerDependency,
    http_request: Request = None,  # type: ignore[assignment]
) -> PairingCodeCreateResponse:
    workspace_id = workspace_id_for_request(user, http_request)
    if not workspace_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Workspace scope is required to issue pairing codes",
        )
    project_repo = project_repository_for_request(http_request)
    project = project_repo.get(payload.project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    if project.workspace_id != workspace_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Project does not belong to this workspace",
        )

    current_time = now_utc()
    expires_at = current_time + timedelta(seconds=PAIRING_CODE_TTL_SECONDS)
    pairing_id = f"pair_{secrets.token_hex(6)}"
    # >= 128 bits of cryptographic entropy; plaintext is returned once and never stored.
    plaintext_code = secrets.token_urlsafe(20)
    code_hash = _hash_code(plaintext_code)

    record = {
        "pairing_id": pairing_id,
        "code_hash": code_hash,
        "provider": payload.provider.value,
        "project_id": payload.project_id,
        "display_name": payload.display_name.strip(),
        "workspace_id": workspace_id,
        "created_by_user_id": user.id,
        "created_at": current_time.isoformat(),
        "expires_at": expires_at.isoformat(),
        "used_at": None,
        "redeemed_by_user_id": None,
        "device_label": None,
        "agent_id": None,
        "credential_claimed": False,
    }
    pg_conn = _pg_connect(http_request)
    if pg_conn is not None:
        with _pairing_lock:
            _purge_expired_ephemeral_tokens(current_time)
        _pg_save_record(pg_conn, record)
    else:
        with _pairing_lock:
            _purge_expired_ephemeral_tokens(current_time)
            _save_record(record)

    _append_audit(
        action="agent.pairing_code_created",
        entity_type=ENTITY_TYPE,
        entity_id=pairing_id,
        workspace_id=workspace_id,
        user=user,
        details={
            "provider": payload.provider.value,
            "project_id": payload.project_id,
            "expires_at": expires_at.isoformat(),
        },
        http_request=http_request,
    )
    qr_payload = json.dumps(
        {"v": 1, "pairing_id": pairing_id, "code": plaintext_code},
        separators=(",", ":"),
    )
    return PairingCodeCreateResponse(
        pairing_id=pairing_id,
        code=plaintext_code,
        qr_payload=qr_payload,
        provider=payload.provider,
        project_id=payload.project_id,
        display_name=payload.display_name.strip(),
        expires_at=expires_at.isoformat(),
    )


@router.post("/redeem", response_model=PairingCodeRedeemResponse)
def redeem_pairing_code(
    payload: PairingCodeRedeemRequest,
    user: AuthUser = OwnerDependency,
    http_request: Request = None,  # type: ignore[assignment]
) -> PairingCodeRedeemResponse:
    workspace_id = workspace_id_for_request(user, http_request)
    if not workspace_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Workspace scope is required to redeem pairing codes",
        )
    candidate_hash = _hash_code(payload.code)
    current_time = now_utc()

    pg_conn = _pg_connect(http_request)
    if pg_conn is not None:
        from psycopg.types.json import Jsonb

        with pg_conn() as conn:
            row = conn.execute(
                "SELECT pairing_id, payload FROM agent_pairing_codes "
                "WHERE code_hash=%s FOR UPDATE",
                (candidate_hash,),
            ).fetchone()
            if row is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Invalid pairing code",
                )
            raw_payload = row[1]
            matched = raw_payload if isinstance(raw_payload, dict) else json.loads(raw_payload)
            if not hmac.compare_digest(str(matched.get("code_hash", "")), candidate_hash):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Invalid pairing code",
                )
            if matched.get("workspace_id") != workspace_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Pairing code is not valid for this workspace",
                )
            if matched.get("used_at") is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Pairing code has already been used",
                )
            if _parse_iso(str(matched["expires_at"])) <= current_time:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Pairing code has expired",
                )

            agent_payload = AgentCreateWithCredentialPolicy(
                provider=AgentProvider(matched["provider"]),
                display_name=matched["display_name"],
                auth_type="API_KEY",
                allowed_project_ids=[matched["project_id"]],
                allowed_actions=PAIRING_CONNECTOR_ACTIONS,
                enabled=True,
            )
            registration = register_external_agent(
                agent_payload,
                user,
                http_request=http_request,
            )
            agent_public = registration.agent
            agent_token = registration.agent_token

            matched["used_at"] = current_time.isoformat()
            matched["redeemed_by_user_id"] = user.id
            matched["device_label"] = payload.device_label.strip()
            matched["agent_id"] = agent_public.id
            conn.execute(
                "UPDATE agent_pairing_codes SET used_at=%s, payload=%s WHERE pairing_id=%s",
                (matched["used_at"], Jsonb(matched), matched["pairing_id"]),
            )
        with _pairing_lock:
            _purge_expired_ephemeral_tokens(current_time)
            _ephemeral_tokens[matched["pairing_id"]] = (
                agent_token,
                current_time + timedelta(seconds=EPHEMERAL_TOKEN_TTL_SECONDS),
            )
    else:
        with _pairing_lock:
            _purge_expired_ephemeral_tokens(current_time)
            matched = None
            for rec in _list_records():
                if hmac.compare_digest(str(rec.get("code_hash", "")), candidate_hash):
                    matched = rec
            if matched is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Invalid pairing code",
                )
            if matched.get("workspace_id") != workspace_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Pairing code is not valid for this workspace",
                )
            if matched.get("used_at") is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Pairing code has already been used",
                )
            if _parse_iso(str(matched["expires_at"])) <= current_time:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Pairing code has expired",
                )

            agent_payload = AgentCreateWithCredentialPolicy(
                provider=AgentProvider(matched["provider"]),
                display_name=matched["display_name"],
                auth_type="API_KEY",
                allowed_project_ids=[matched["project_id"]],
                allowed_actions=PAIRING_CONNECTOR_ACTIONS,
                enabled=True,
            )
            registration = register_external_agent(
                agent_payload,
                user,
                http_request=http_request,
            )
            agent_public = registration.agent
            agent_token = registration.agent_token

            matched["used_at"] = current_time.isoformat()
            matched["redeemed_by_user_id"] = user.id
            matched["device_label"] = payload.device_label.strip()
            matched["agent_id"] = agent_public.id
            _save_record(matched)
            _ephemeral_tokens[matched["pairing_id"]] = (
                agent_token,
                current_time + timedelta(seconds=EPHEMERAL_TOKEN_TTL_SECONDS),
            )

    _append_audit(
        action="agent.paired",
        entity_type="external_agent",
        entity_id=agent_public.id,
        workspace_id=workspace_id,
        user=user,
        details={
            "pairing_id": matched["pairing_id"],
            "provider": agent_public.provider.value,
            "project_id": matched["project_id"],
            "device_label": payload.device_label.strip(),
        },
        http_request=http_request,
    )
    return PairingCodeRedeemResponse(
        pairing_id=matched["pairing_id"],
        agent=agent_public,
        paired_at=current_time.isoformat(),
        device_label=payload.device_label.strip(),
    )


@router.get("/{pairing_id}/status", response_model=PairingCodeStatusResponse)
def get_pairing_code_status(
    pairing_id: str,
    user: AuthUser = OwnerDependency,
    http_request: Request = None,  # type: ignore[assignment]
) -> PairingCodeStatusResponse:
    workspace_id = workspace_id_for_request(user, http_request)
    current_time = now_utc()

    pg_conn = _pg_connect(http_request)
    if pg_conn is not None:
        from psycopg.types.json import Jsonb

        with _pairing_lock:
            _purge_expired_ephemeral_tokens(current_time)
        with pg_conn() as conn:
            row = conn.execute(
                "SELECT payload FROM agent_pairing_codes WHERE pairing_id=%s FOR UPDATE",
                (pairing_id,),
            ).fetchone()
            if row is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Pairing code not found",
                )
            record = row[0] if isinstance(row[0], dict) else json.loads(row[0])
            if record.get("workspace_id") != workspace_id or record.get("created_by_user_id") != user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Not authorized to inspect this pairing code",
                )
            if record.get("used_at") is None:
                state = (
                    "EXPIRED"
                    if _parse_iso(str(record["expires_at"])) <= current_time
                    else "PENDING"
                )
                return PairingCodeStatusResponse(
                    pairing_id=pairing_id,
                    status=state,
                    expires_at=record["expires_at"],
                )
            with _pairing_lock:
                token_entry = _ephemeral_tokens.pop(pairing_id, None)
            one_time_token = token_entry[0] if token_entry is not None else None
            if one_time_token is not None and not record.get("credential_claimed"):
                record["credential_claimed"] = True
                conn.execute(
                    "UPDATE agent_pairing_codes SET credential_claimed=TRUE, payload=%s "
                    "WHERE pairing_id=%s",
                    (Jsonb(record), pairing_id),
                )
                return PairingCodeStatusResponse(
                    pairing_id=pairing_id,
                    status="PAIRED",
                    expires_at=record["expires_at"],
                    agent_id=record.get("agent_id"),
                    agent_token=one_time_token,
                )
            return PairingCodeStatusResponse(
                pairing_id=pairing_id,
                status="CLAIMED",
                expires_at=record["expires_at"],
                agent_id=record.get("agent_id"),
                agent_token=None,
            )

    with _pairing_lock:
        _purge_expired_ephemeral_tokens(current_time)
        record = _get_record(pairing_id)
        if record is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pairing code not found",
            )
        if record.get("workspace_id") != workspace_id or record.get("created_by_user_id") != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to inspect this pairing code",
            )
        if record.get("used_at") is None:
            state = (
                "EXPIRED"
                if _parse_iso(str(record["expires_at"])) <= current_time
                else "PENDING"
            )
            return PairingCodeStatusResponse(
                pairing_id=pairing_id,
                status=state,
                expires_at=record["expires_at"],
            )

        token_entry = _ephemeral_tokens.pop(pairing_id, None)
        one_time_token = token_entry[0] if token_entry is not None else None
        if one_time_token is not None and not record.get("credential_claimed"):
            record["credential_claimed"] = True
            _save_record(record)
            return PairingCodeStatusResponse(
                pairing_id=pairing_id,
                status="PAIRED",
                expires_at=record["expires_at"],
                agent_id=record.get("agent_id"),
                agent_token=one_time_token,
            )
        return PairingCodeStatusResponse(
            pairing_id=pairing_id,
            status="CLAIMED",
            expires_at=record["expires_at"],
            agent_id=record.get("agent_id"),
            agent_token=None,
        )
