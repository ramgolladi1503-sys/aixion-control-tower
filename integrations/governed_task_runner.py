"""Durable end-to-end governed task lifecycle runner (PK-08D Candidate B).

Proves:
  persisted TaskContextPacket -> PENDING_APPROVAL -> human decision (bound to exact
  task_id + session_id + packet_hash) -> APPROVED_RESUMED | DENIED_BLOCKED | TIMED_OUT_BLOCKED

Guarantees (fail-closed):
- Stale/mismatched task_id, session_id, or packet_hash NEVER resumes the pending action.
- DENY or timeout NEVER executes the pending action.
- Atomic SQLite state transitions prevent duplicate or conflicting decisions across restarts.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from .context_adapter import (
    ContextAdapterError,
    ProviderAcknowledgement,
    dispatch_context_packet,
)

TERMINAL_STATES = frozenset({"APPROVED_RESUMED", "DENIED_BLOCKED", "TIMED_OUT_BLOCKED"})


class GovernedTaskError(Exception):
    """Fail-closed error for governed task lifecycle violations."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class GovernedTaskRecord:
    task_id: str
    session_id: str
    packet_hash: str
    project_id: str
    provider: str
    state: str
    expires_at: str
    decision: str | None = None
    decided_by: str | None = None
    action_executed: bool = False


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS governed_task_runs (
            task_id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL,
            packet_hash TEXT NOT NULL,
            project_id TEXT NOT NULL,
            provider TEXT NOT NULL,
            state TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            decision TEXT,
            decided_by TEXT,
            action_executed INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL
        )
        """
    )


def _row_to_record(row: sqlite3.Row) -> GovernedTaskRecord:
    return GovernedTaskRecord(
        task_id=row["task_id"],
        session_id=row["session_id"],
        packet_hash=row["packet_hash"],
        project_id=row["project_id"],
        provider=row["provider"],
        state=row["state"],
        expires_at=row["expires_at"],
        decision=row["decision"],
        decided_by=row["decided_by"],
        action_executed=bool(row["action_executed"]),
    )


def get_task_record(db_path: Path | str, task_id: str) -> GovernedTaskRecord | None:
    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_table(conn)
        row = conn.execute(
            "SELECT * FROM governed_task_runs WHERE task_id=?", (task_id,)
        ).fetchone()
    return _row_to_record(row) if row else None


def open_pending_governed_task(
    *,
    db_path: Path | str,
    packet: dict[str, Any],
    task_id: str,
    expected_project_id: str,
    provider: str,
    provider_version: str,
    launch_mode: str,
    ack_runner: Callable[[dict[str, Any]], dict[str, Any]],
    approval_ttl_seconds: int = 300,
    now: datetime | None = None,
) -> tuple[ProviderAcknowledgement, GovernedTaskRecord]:
    """Validate/dispatch packet, capture durable ack, and persist PENDING_APPROVAL."""
    ack = dispatch_context_packet(
        db_path=db_path,
        packet=packet,
        task_id=task_id,
        expected_project_id=expected_project_id,
        provider=provider,
        provider_version=provider_version,
        launch_mode=launch_mode,
        runner=ack_runner,
    )
    current = now or _now_utc()
    expires_at = (current + timedelta(seconds=max(1, approval_ttl_seconds))).isoformat()
    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_table(conn)
        conn.execute(
            "INSERT OR IGNORE INTO governed_task_runs"
            "(task_id, session_id, packet_hash, project_id, provider, state, "
            "expires_at, action_executed, updated_at) "
            "VALUES(?, ?, ?, ?, ?, 'PENDING_APPROVAL', ?, 0, ?)",
            (
                ack.task_id,
                ack.session_id,
                ack.packet_hash,
                expected_project_id,
                ack.provider,
                expires_at,
                current.isoformat(),
            ),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM governed_task_runs WHERE task_id=?", (ack.task_id,)
        ).fetchone()
    assert row is not None
    return ack, _row_to_record(row)


def apply_decision_and_resolve(
    *,
    db_path: Path | str,
    task_id: str,
    expected_session_id: str,
    expected_packet_hash: str,
    decision: str,  # APPROVE | DENY
    decided_by: str,
    on_approved_resume: Callable[[GovernedTaskRecord], None],
    now: datetime | None = None,
) -> GovernedTaskRecord:
    """Atomically validate decision binding and resume ONLY on exact unexpired APPROVE."""
    normalized = decision.strip().upper()
    if normalized not in {"APPROVE", "DENY"}:
        raise GovernedTaskError("INVALID_DECISION", f"Unsupported decision: {decision}")

    current = now or _now_utc()
    db = Path(db_path)

    with sqlite3.connect(db, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_table(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT * FROM governed_task_runs WHERE task_id=?", (task_id,)
        ).fetchone()
        if row is None:
            conn.rollback()
            raise GovernedTaskError("TASK_NOT_FOUND", f"Unknown task_id: {task_id}")

        record = _row_to_record(row)

        # Replay / conflict protection
        if record.state in TERMINAL_STATES:
            conn.rollback()
            raise GovernedTaskError(
                "DUPLICATE_OR_CONFLICTING_DECISION",
                f"Task already in terminal state {record.state}",
            )

        # Strict session & packet_hash binding
        if record.session_id != expected_session_id:
            conn.rollback()
            raise GovernedTaskError(
                "SESSION_MISMATCH",
                "Decision session_id does not match pending provider session",
            )
        if record.packet_hash != expected_packet_hash:
            conn.rollback()
            raise GovernedTaskError(
                "PACKET_HASH_MISMATCH",
                "Decision packet_hash does not match pending TaskContextPacket",
            )

        # Timeout fail-closed
        expires_at = datetime.fromisoformat(record.expires_at.replace("Z", "+00:00"))
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= current:
            conn.execute(
                "UPDATE governed_task_runs SET state='TIMED_OUT_BLOCKED', decision='TIMEOUT', "
                "decided_by=?, action_executed=0, updated_at=? WHERE task_id=?",
                (decided_by, current.isoformat(), task_id),
            )
            conn.commit()
            raise GovernedTaskError(
                "APPROVAL_TIMED_OUT",
                "Pending approval expired; action blocked fail-closed",
            )

        if normalized == "DENY":
            conn.execute(
                "UPDATE governed_task_runs SET state='DENIED_BLOCKED', decision='DENY', "
                "decided_by=?, action_executed=0, updated_at=? WHERE task_id=?",
                (decided_by, current.isoformat(), task_id),
            )
            conn.commit()
            row2 = conn.execute(
                "SELECT * FROM governed_task_runs WHERE task_id=?", (task_id,)
            ).fetchone()
            return _row_to_record(row2)

        # Atomically claim APPROVED_RESUMED BEFORE invoking callback (prevents double execution on crash)
        conn.execute(
            "UPDATE governed_task_runs SET state='APPROVED_RESUMED', decision='APPROVE', "
            "decided_by=?, action_executed=1, updated_at=? WHERE task_id=?",
            (decided_by, current.isoformat(), task_id),
        )
        conn.commit()

    # Execute authorized continuation strictly after durable claim
    updated = get_task_record(db, task_id)
    assert updated is not None
    on_approved_resume(updated)
    return updated
