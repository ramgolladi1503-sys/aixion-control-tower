"""Provider-neutral TaskContextPacket consumption adapter (PK-08A).

Supported invocation/acknowledgement surfaces (verified locally 2026-12-23):
- ANTIGRAVITY (`agy 1.6.2`): non-interactive JSON output (`--output-format json -p=...`)
  emitting `conversation_id`, `status`, and `response` (with workspace `.agents/hooks.json`).
- CODEX (`codex-cli 0.167.0`): supervised session with workspace `.codex/hooks.json`.

No arbitrary desktop GUI session interception is assumed.
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

SUPPORTED_PROVIDERS = frozenset({"ANTIGRAVITY", "CODEX"})

_UNREDACTED_SECRET_PATTERNS = (
    re.compile(r"\b(ghp|ghs|gho|ghu|github_pat)_[A-Za-z0-9_]{12,}\b"),
    re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_\-]{12,}\b"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
)


class ContextAdapterError(Exception):
    """Fail-closed error raised before or after provider packet handoff."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class ProviderAcknowledgement:
    task_id: str
    session_id: str
    packet_hash: str
    provider: str
    provider_version: str
    launch_mode: str
    outcome: str  # ACKNOWLEDGED | DUPLICATE_IGNORED


def compute_packet_hash(packet: dict[str, Any]) -> str:
    """Recompute canonical SHA-256 matching backend/app/delivery/context_packet.py."""
    material = {k: v for k, v in packet.items() if k != "packet_hash"}
    canonical = json.dumps(material, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256:" + hashlib.sha256(canonical).hexdigest()


def _contains_unredacted_secret(obj: Any) -> bool:
    raw = json.dumps(obj, sort_keys=True)
    return any(p.search(raw) for p in _UNREDACTED_SECRET_PATTERNS)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ensure_events_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS delivery_story_events (
            event_id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            story_id TEXT,
            event_type TEXT NOT NULL,
            actor TEXT NOT NULL,
            details_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )


def _find_existing_ack(
    db_path: Path, *, task_id: str, packet_hash: str
) -> dict[str, Any] | None:
    with sqlite3.connect(db_path, timeout=15.0) as conn:
        _ensure_events_table(conn)
        rows = conn.execute(
            "SELECT details_json FROM delivery_story_events "
            "WHERE event_type='context_packet.acknowledged'"
        ).fetchall()
    for (raw,) in rows:
        details = json.loads(raw)
        if details.get("task_id") == task_id and details.get("packet_hash") == packet_hash:
            return details
    return None


def _record_event(
    db_path: Path,
    *,
    project_id: str,
    story_id: str | None,
    event_type: str,
    actor: str,
    details: dict[str, Any],
) -> None:
    with sqlite3.connect(db_path, timeout=15.0) as conn:
        _ensure_events_table(conn)
        conn.execute(
            "INSERT INTO delivery_story_events"
            "(event_id, project_id, story_id, event_type, actor, details_json, created_at) "
            "VALUES(?, ?, ?, ?, ?, ?, ?)",
            (
                f"ev_{secrets.token_hex(6)}",
                project_id,
                story_id,
                event_type,
                actor,
                json.dumps(details, sort_keys=True),
                _now_iso(),
            ),
        )
        conn.commit()


def validate_packet_before_launch(
    packet: dict[str, Any],
    *,
    expected_project_id: str,
    expected_provider: str,
    now: datetime | None = None,
) -> str:
    """Strictly verify hash, scope, expiry, provider capability, and secret redaction."""
    provider = expected_provider.upper()
    if provider not in SUPPORTED_PROVIDERS:
        raise ContextAdapterError(
            "UNSUPPORTED_PROVIDER", f"Provider {expected_provider} is not supported"
        )
    if str(packet.get("provider", "")).upper() != provider:
        raise ContextAdapterError(
            "PROVIDER_MISMATCH", "Packet provider does not match target adapter"
        )
    if packet.get("project_id") != expected_project_id:
        raise ContextAdapterError(
            "CROSS_PROJECT_DENIED", "Packet project_id does not match authorized project"
        )
    provided_hash = packet.get("packet_hash")
    if not isinstance(provided_hash, str) or not provided_hash.startswith("sha256:"):
        raise ContextAdapterError("MISSING_PACKET_HASH", "Packet lacks valid sha256 packet_hash")
    recomputed = compute_packet_hash(packet)
    if provided_hash != recomputed:
        raise ContextAdapterError("INVALID_PACKET_HASH", "Packet hash verification failed (tampered)")

    expires_raw = packet.get("expires_at")
    if isinstance(expires_raw, str) and expires_raw:
        expires_at = datetime.fromisoformat(expires_raw.replace("Z", "+00:00"))
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        current = now or datetime.now(timezone.utc)
        if expires_at <= current:
            raise ContextAdapterError("PACKET_EXPIRED", "Packet authorization has expired")

    if _contains_unredacted_secret(packet):
        raise ContextAdapterError("UNREDACTED_SECRET", "Packet contains unredacted secret material")

    return provided_hash


def dispatch_context_packet(
    *,
    db_path: Path | str,
    packet: dict[str, Any],
    task_id: str,
    expected_project_id: str,
    provider: str,
    provider_version: str,
    launch_mode: str,
    runner: Callable[[dict[str, Any]], dict[str, Any]],
) -> ProviderAcknowledgement:
    """Validate, deduplicate, launch via supported runner, and require exact ack binding."""
    db = Path(db_path)
    project_id = str(packet.get("project_id") or expected_project_id)
    story_id = packet.get("story_id")

    try:
        packet_hash = validate_packet_before_launch(
            packet,
            expected_project_id=expected_project_id,
            expected_provider=provider,
        )
    except ContextAdapterError as exc:
        _record_event(
            db,
            project_id=project_id,
            story_id=story_id,
            event_type="context_packet.rejected",
            actor="context_adapter",
            details={"task_id": task_id, "code": exc.code, "provider": provider.upper()},
        )
        raise

    existing = _find_existing_ack(db, task_id=task_id, packet_hash=packet_hash)
    if existing is not None:
        return ProviderAcknowledgement(
            task_id=task_id,
            session_id=str(existing["session_id"]),
            packet_hash=packet_hash,
            provider=str(existing["provider"]),
            provider_version=str(existing["provider_version"]),
            launch_mode=str(existing["launch_mode"]),
            outcome="DUPLICATE_IGNORED",
        )

    result = runner(packet)
    session_id = str(result.get("session_id") or "").strip()
    ack_hash = str(result.get("packet_hash") or "").strip()
    ack_task_id = str(result.get("task_id") or "").strip()

    if not session_id or ack_hash != packet_hash or ack_task_id != task_id:
        _record_event(
            db,
            project_id=project_id,
            story_id=story_id,
            event_type="context_packet.ack_invalid",
            actor="context_adapter",
            details={"task_id": task_id, "provider": provider.upper(), "has_session_id": bool(session_id)},
        )
        raise ContextAdapterError(
            "MISSING_OR_MISMATCHED_ACK",
            "Provider failed to echo matching task_id, session_id, and packet_hash",
        )

    details = {
        "task_id": task_id,
        "session_id": session_id,
        "packet_hash": packet_hash,
        "provider": provider.upper(),
        "provider_version": provider_version,
        "launch_mode": launch_mode,
    }
    _record_event(
        db,
        project_id=project_id,
        story_id=story_id,
        event_type="context_packet.acknowledged",
        actor=provider.upper(),
        details=details,
    )
    return ProviderAcknowledgement(
        task_id=task_id,
        session_id=session_id,
        packet_hash=packet_hash,
        provider=provider.upper(),
        provider_version=provider_version,
        launch_mode=launch_mode,
        outcome="ACKNOWLEDGED",
    )
