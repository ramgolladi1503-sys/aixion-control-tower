"""Governed Multi-Provider Handoff Foundation (PK-09A).

Provides a versioned, canonical `HandoffEnvelope` and durable fail-closed SQLite
state machine for Antigravity -> Codex (and future provider) handoffs.

Verified provider capability differences (2026-12-23, local machine):
- ANTIGRAVITY (`agy 1.6.3`):
  * Hook surface: `PreToolUse` (`.agents/hooks.json`), returns `auto_approve`/`allow`/`deny`.
  * Liveness lease: refreshes invocation heartbeat every 15 s during wait.
  * Non-interactive JSON mode: `agy --output-format json -p=...` -> `{conversation_id, status, response}`.
- CODEX (`codex-cli 0.167.0`):
  * Hook surface: `PermissionRequest` ONLY (`.codex/hooks.json`). Do NOT use `PreToolUse`
    because Codex docs state failed/timed-out `PreToolUse` may fail open without blocking.
  * Scope limit: commands permitted directly inside `-s workspace-write` do NOT emit `PermissionRequest`.
  * Invocation identity: `PermissionRequest` lacks documented `tool_use_id`; hook uses random per-callback ID.
  * Non-interactive CLI mode: `codex exec` (supports `--json`, `-m`, `-c`, `resume`, `fork`, `review`).

No arbitrary GUI session interception or universal OS sandboxing is assumed.
No plaintext tokens, API keys, or secrets are permitted inside `HandoffEnvelope`.
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HANDOFF_SCHEMA_VERSION = 1

PROVIDER_CAPABILITIES: dict[str, dict[str, Any]] = {
    "ANTIGRAVITY": {
        "hook_event": "PreToolUse",
        "supports_pause_resume_hook": True,
        "supports_non_interactive_exec": True,
        "supports_liveness_heartbeat": True,
        "fail_closed_hook": True,
        "verified_cli_version": "1.6.3",
    },
    "CODEX": {
        "hook_event": "PermissionRequest",
        "supports_pause_resume_hook": True,  # only when PermissionRequest is emitted
        "supports_non_interactive_exec": True,
        "supports_liveness_heartbeat": False,
        "fail_closed_hook": True,  # PermissionRequest only; never PreToolUse
        "verified_cli_version": "0.167.0",
    },
}

HANDOFF_STATES = frozenset({
    "PREPARED",
    "TARGET_ACKNOWLEDGED",
    "TARGET_RUNNING",
    "RESULT_SUBMITTED",
    "HUMAN_REVIEW_PENDING",
    "ACCEPTED",
    "REJECTED",
    "EXPIRED",
    "BLOCKED",
})

TERMINAL_STATES = frozenset({"ACCEPTED", "REJECTED", "EXPIRED", "BLOCKED"})

ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
    "PREPARED": frozenset({"TARGET_ACKNOWLEDGED", "EXPIRED", "BLOCKED", "REJECTED"}),
    "TARGET_ACKNOWLEDGED": frozenset({"TARGET_RUNNING", "EXPIRED", "BLOCKED", "REJECTED"}),
    "TARGET_RUNNING": frozenset({"RESULT_SUBMITTED", "EXPIRED", "BLOCKED", "REJECTED"}),
    "RESULT_SUBMITTED": frozenset({"HUMAN_REVIEW_PENDING", "EXPIRED", "BLOCKED", "REJECTED"}),
    "HUMAN_REVIEW_PENDING": frozenset({"ACCEPTED", "REJECTED", "EXPIRED", "BLOCKED"}),
    "ACCEPTED": frozenset(),
    "REJECTED": frozenset(),
    "EXPIRED": frozenset(),
    "BLOCKED": frozenset(),
}

_SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")
_UNREDACTED_SECRET_PATTERNS = (
    re.compile(r"\b(ghp|ghs|gho|ghu|github_pat)_[A-Za-z0-9_]{12,}\b"),
    re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_\-]{12,}\b"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._\-]{16,}\b", re.IGNORECASE),
)
_FORBIDDEN_SECRET_KEYS = frozenset({
    "token",
    "access_token",
    "refresh_token",
    "api_key",
    "password",
    "secret",
    "private_key",
    "authorization",
})


class HandoffError(Exception):
    """Fail-closed error raised on invalid, tampered, stale, or unauthorized handoffs."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class HandoffEnvelope:
    handoff_id: str
    version: int
    workspace_id: str
    project_id: str
    story_id: str
    task_id: str
    source_provider: str
    source_provider_version: str
    source_session_id: str
    target_provider: str
    context_packet_hash: str
    source_commit_sha: str
    scoped_objective: str
    allowed_artifacts: tuple[str, ...]
    expires_at: str
    provenance: dict[str, Any]
    target_provider_version: str | None = None
    target_session_id: str | None = None
    envelope_hash: str = ""

    def to_dict(self, include_hash: bool = True) -> dict[str, Any]:
        data = asdict(self)
        data["allowed_artifacts"] = list(self.allowed_artifacts)
        if not include_hash:
            data.pop("envelope_hash", None)
        return data


@dataclass(frozen=True)
class HandoffRecord:
    handoff_id: str
    state: str
    envelope: HandoffEnvelope
    target_session_id: str | None
    target_provider_version: str | None
    result_summary: str | None
    result_hash: str | None
    review_independence: str
    decided_by: str | None
    decision_note: str | None
    updated_at: str


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _parse_iso(raw: str) -> datetime:
    dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def compute_envelope_hash(envelope_dict: dict[str, Any]) -> str:
    material = {k: v for k, v in envelope_dict.items() if k != "envelope_hash"}
    canonical = json.dumps(material, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256:" + hashlib.sha256(canonical).hexdigest()


def _check_no_secrets(obj: Any) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).strip().lower() in _FORBIDDEN_SECRET_KEYS:
                raise HandoffError("FORBIDDEN_SECRET_FIELD", f"Secret field '{k}' is not allowed in HandoffEnvelope")
            _check_no_secrets(v)
    elif isinstance(obj, (list, tuple)):
        for item in obj:
            _check_no_secrets(item)
    elif isinstance(obj, str):
        for pat in _UNREDACTED_SECRET_PATTERNS:
            if pat.search(obj):
                raise HandoffError("UNREDACTED_SECRET", "Unredacted secret material detected in HandoffEnvelope")


def build_handoff_envelope(
    *,
    workspace_id: str,
    project_id: str,
    story_id: str,
    task_id: str,
    source_provider: str,
    source_provider_version: str,
    source_session_id: str,
    target_provider: str,
    context_packet_hash: str,
    source_commit_sha: str,
    scoped_objective: str,
    allowed_artifacts: list[str] | tuple[str, ...],
    expires_at: str,
    provenance: dict[str, Any],
    handoff_id: str | None = None,
) -> HandoffEnvelope:
    src = source_provider.strip().upper()
    tgt = target_provider.strip().upper()
    if src not in PROVIDER_CAPABILITIES:
        raise HandoffError("UNSUPPORTED_SOURCE_PROVIDER", f"Unsupported source provider: {source_provider}")
    if tgt not in PROVIDER_CAPABILITIES:
        raise HandoffError("UNSUPPORTED_TARGET_PROVIDER", f"Unsupported target provider: {target_provider}")
    if not context_packet_hash.startswith("sha256:") or len(context_packet_hash) < 16:
        raise HandoffError("INVALID_PACKET_HASH", "context_packet_hash must be a sha256: digest")
    sha_norm = source_commit_sha.strip().lower()
    if not _SHA_RE.match(sha_norm):
        raise HandoffError("INVALID_SOURCE_SHA", "source_commit_sha must be a 7-40 hex git SHA")
    if not workspace_id.strip() or not project_id.strip() or not story_id.strip() or not task_id.strip():
        raise HandoffError("MISSING_IDENTITY", "workspace_id, project_id, story_id, and task_id are required")
    if not source_session_id.strip():
        raise HandoffError("MISSING_SOURCE_SESSION", "source_session_id is required")
    if not scoped_objective.strip():
        raise HandoffError("MISSING_OBJECTIVE", "scoped_objective is required")
    artifacts = tuple(str(a).strip() for a in allowed_artifacts if str(a).strip())
    if not artifacts:
        raise HandoffError("MISSING_ALLOWED_ARTIFACTS", "allowed_artifacts must be non-empty")

    # Validate ISO timestamp
    _parse_iso(expires_at)

    prov = dict(provenance or {})
    prov.setdefault("source_provider", src)
    prov.setdefault("target_provider", tgt)
    prov["review_independence"] = "INDEPENDENT" if src != tgt else "NON_INDEPENDENT"

    env = HandoffEnvelope(
        handoff_id=handoff_id or f"hoff_{secrets.token_hex(6)}",
        version=HANDOFF_SCHEMA_VERSION,
        workspace_id=workspace_id.strip(),
        project_id=project_id.strip(),
        story_id=story_id.strip(),
        task_id=task_id.strip(),
        source_provider=src,
        source_provider_version=source_provider_version.strip(),
        source_session_id=source_session_id.strip(),
        target_provider=tgt,
        context_packet_hash=context_packet_hash.strip(),
        source_commit_sha=sha_norm,
        scoped_objective=scoped_objective.strip(),
        allowed_artifacts=artifacts,
        expires_at=expires_at.strip(),
        provenance=prov,
    )
    _check_no_secrets(env.to_dict(include_hash=False))
    digest = compute_envelope_hash(env.to_dict(include_hash=False))
    return HandoffEnvelope(**{**asdict(env), "envelope_hash": digest})


def _ensure_tables(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS provider_handoffs (
            handoff_id TEXT PRIMARY KEY,
            state TEXT NOT NULL,
            envelope_json TEXT NOT NULL,
            envelope_hash TEXT NOT NULL,
            target_session_id TEXT,
            target_provider_version TEXT,
            result_summary TEXT,
            result_hash TEXT,
            review_independence TEXT NOT NULL,
            decided_by TEXT,
            decision_note TEXT,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS provider_handoff_events (
            event_id TEXT PRIMARY KEY,
            handoff_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            actor TEXT NOT NULL,
            details_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )


def _append_event(
    conn: sqlite3.Connection,
    *,
    handoff_id: str,
    event_type: str,
    actor: str,
    details: dict[str, Any],
    now_iso: str,
) -> str:
    ev_id = f"hev_{secrets.token_hex(6)}"
    conn.execute(
        "INSERT INTO provider_handoff_events(event_id, handoff_id, event_type, actor, details_json, created_at) "
        "VALUES(?, ?, ?, ?, ?, ?)",
        (ev_id, handoff_id, event_type, actor, json.dumps(details, sort_keys=True), now_iso),
    )
    return ev_id


def _row_to_record(row: sqlite3.Row) -> HandoffRecord:
    raw = json.loads(row["envelope_json"])
    raw["allowed_artifacts"] = tuple(raw.get("allowed_artifacts") or ())
    env = HandoffEnvelope(**raw)
    return HandoffRecord(
        handoff_id=row["handoff_id"],
        state=row["state"],
        envelope=env,
        target_session_id=row["target_session_id"],
        target_provider_version=row["target_provider_version"],
        result_summary=row["result_summary"],
        result_hash=row["result_hash"],
        review_independence=row["review_independence"],
        decided_by=row["decided_by"],
        decision_note=row["decision_note"],
        updated_at=row["updated_at"],
    )


def _assert_transition(current_state: str, next_state: str) -> None:
    if next_state not in ALLOWED_TRANSITIONS.get(current_state, frozenset()):
        raise HandoffError(
            "INVALID_TRANSITION",
            f"Cannot transition handoff from {current_state} to {next_state}",
        )


def _verify_envelope_integrity(record: HandoffRecord) -> None:
    expected = compute_envelope_hash(record.envelope.to_dict(include_hash=False))
    if record.envelope.envelope_hash != expected:
        raise HandoffError("TAMPERED_ENVELOPE", "HandoffEnvelope hash verification failed")


def create_handoff(
    db_path: Path | str,
    envelope: HandoffEnvelope,
    *,
    now: datetime | None = None,
) -> tuple[HandoffRecord, str]:
    current = now or _now_utc()
    _check_no_secrets(envelope.to_dict(include_hash=False))
    if envelope.envelope_hash != compute_envelope_hash(envelope.to_dict(include_hash=False)):
        raise HandoffError("TAMPERED_ENVELOPE", "HandoffEnvelope hash mismatch on creation")
    if _parse_iso(envelope.expires_at) <= current:
        raise HandoffError("HANDOFF_EXPIRED", "Cannot prepare an already-expired handoff")

    independence = str(envelope.provenance.get("review_independence") or "NON_INDEPENDENT")
    now_iso = current.isoformat()

    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_tables(conn)
        conn.execute("BEGIN IMMEDIATE")
        existing = conn.execute(
            "SELECT handoff_id FROM provider_handoffs WHERE handoff_id=?", (envelope.handoff_id,)
        ).fetchone()
        if existing is not None:
            conn.rollback()
            raise HandoffError("DUPLICATE_HANDOFF", f"Handoff {envelope.handoff_id} already exists")

        conn.execute(
            "INSERT INTO provider_handoffs("
            "handoff_id, state, envelope_json, envelope_hash, review_independence, updated_at"
            ") VALUES(?, 'PREPARED', ?, ?, ?, ?)",
            (
                envelope.handoff_id,
                json.dumps(envelope.to_dict(include_hash=True), sort_keys=True),
                envelope.envelope_hash,
                independence,
                now_iso,
            ),
        )
        ev_id = _append_event(
            conn,
            handoff_id=envelope.handoff_id,
            event_type="handoff.prepared",
            actor=envelope.source_provider,
            details={
                "source_provider": envelope.source_provider,
                "target_provider": envelope.target_provider,
                "source_commit_sha": envelope.source_commit_sha,
                "context_packet_hash": envelope.context_packet_hash,
                "envelope_hash": envelope.envelope_hash,
            },
            now_iso=now_iso,
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM provider_handoffs WHERE handoff_id=?", (envelope.handoff_id,)
        ).fetchone()
    assert row is not None
    return _row_to_record(row), ev_id


def acknowledge_handoff(
    db_path: Path | str,
    handoff_id: str,
    *,
    target_provider: str,
    target_provider_version: str,
    target_session_id: str,
    workspace_id: str,
    project_id: str,
    expected_context_packet_hash: str,
    expected_source_commit_sha: str,
    credential_active: bool,
    now: datetime | None = None,
) -> tuple[HandoffRecord, str]:
    """Fail-closed target claim: PREPARED -> TARGET_ACKNOWLEDGED.

    Acknowledgement is NEVER treated as task completion.
    """
    current = now or _now_utc()
    now_iso = current.isoformat()
    tgt = target_provider.strip().upper()
    if tgt not in PROVIDER_CAPABILITIES:
        raise HandoffError("UNSUPPORTED_TARGET_PROVIDER", f"Unsupported provider: {target_provider}")
    if not target_session_id.strip():
        raise HandoffError("MISSING_TARGET_SESSION", "target_session_id is required")

    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_tables(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT * FROM provider_handoffs WHERE handoff_id=?", (handoff_id,)
        ).fetchone()
        if row is None:
            conn.rollback()
            raise HandoffError("HANDOFF_NOT_FOUND", f"Unknown handoff_id: {handoff_id}")

        record = _row_to_record(row)
        _verify_envelope_integrity(record)

        if not credential_active:
            conn.rollback()
            raise HandoffError("REVOKED_CREDENTIAL", "Target agent credential is revoked or inactive")

        if _parse_iso(record.envelope.expires_at) <= current:
            if record.state not in TERMINAL_STATES:
                conn.execute(
                    "UPDATE provider_handoffs SET state='EXPIRED', updated_at=? WHERE handoff_id=?",
                    (now_iso, handoff_id),
                )
                _append_event(
                    conn,
                    handoff_id=handoff_id,
                    event_type="handoff.expired",
                    actor="handoff_guard",
                    details={"reason": "expires_at_passed"},
                    now_iso=now_iso,
                )
                conn.commit()
            else:
                conn.rollback()
            raise HandoffError("HANDOFF_EXPIRED", "Handoff expired before target acknowledgement")

        if record.state == "TARGET_ACKNOWLEDGED":
            # Idempotent ONLY if exact same session/provider claims it again
            if record.target_session_id == target_session_id.strip() and record.envelope.target_provider == tgt:
                ev_id = _append_event(
                    conn,
                    handoff_id=handoff_id,
                    event_type="handoff.ack_duplicate_ignored",
                    actor=tgt,
                    details={"target_session_id": target_session_id.strip()},
                    now_iso=now_iso,
                )
                conn.commit()
                return record, ev_id
            conn.rollback()
            raise HandoffError("DUPLICATE_OR_CONFLICTING_CLAIM", "Handoff already claimed by another session")

        _assert_transition(record.state, "TARGET_ACKNOWLEDGED")

        env = record.envelope
        if env.target_provider != tgt:
            conn.rollback()
            raise HandoffError("TARGET_PROVIDER_MISMATCH", f"Expected {env.target_provider}, got {tgt}")
        if env.workspace_id != workspace_id or env.project_id != project_id:
            conn.rollback()
            raise HandoffError("WORKSPACE_OR_PROJECT_MISMATCH", "Workspace or project identity mismatch")
        if env.context_packet_hash != expected_context_packet_hash:
            conn.rollback()
            raise HandoffError("PACKET_HASH_MISMATCH", "context_packet_hash does not match handoff envelope")
        if env.source_commit_sha != expected_source_commit_sha.strip().lower():
            conn.rollback()
            raise HandoffError("STALE_SOURCE_SHA", "source_commit_sha does not match current authorized commit")

        conn.execute(
            "UPDATE provider_handoffs SET state='TARGET_ACKNOWLEDGED', target_session_id=?, "
            "target_provider_version=?, updated_at=? WHERE handoff_id=?",
            (target_session_id.strip(), target_provider_version.strip(), now_iso, handoff_id),
        )
        ev_id = _append_event(
            conn,
            handoff_id=handoff_id,
            event_type="handoff.target_acknowledged",
            actor=tgt,
            details={
                "target_provider": tgt,
                "target_provider_version": target_provider_version.strip(),
                "target_session_id": target_session_id.strip(),
                "note": "ACKNOWLEDGED_NOT_COMPLETE",
            },
            now_iso=now_iso,
        )
        conn.commit()
        row2 = conn.execute(
            "SELECT * FROM provider_handoffs WHERE handoff_id=?", (handoff_id,)
        ).fetchone()
    assert row2 is not None
    return _row_to_record(row2), ev_id


def start_target_run(
    db_path: Path | str,
    handoff_id: str,
    *,
    target_provider: str,
    target_session_id: str,
    now: datetime | None = None,
) -> tuple[HandoffRecord, str]:
    current = now or _now_utc()
    now_iso = current.isoformat()
    tgt = target_provider.strip().upper()
    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_tables(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM provider_handoffs WHERE handoff_id=?", (handoff_id,)).fetchone()
        if row is None:
            conn.rollback()
            raise HandoffError("HANDOFF_NOT_FOUND", f"Unknown handoff_id: {handoff_id}")
        record = _row_to_record(row)
        _assert_transition(record.state, "TARGET_RUNNING")
        if record.envelope.target_provider != tgt or record.target_session_id != target_session_id.strip():
            conn.rollback()
            raise HandoffError("SESSION_MISMATCH", "Only the acknowledged target session may start execution")
        if _parse_iso(record.envelope.expires_at) <= current:
            conn.execute(
                "UPDATE provider_handoffs SET state='EXPIRED', updated_at=? WHERE handoff_id=?",
                (now_iso, handoff_id),
            )
            conn.commit()
            raise HandoffError("HANDOFF_EXPIRED", "Handoff expired before execution start")
        conn.execute(
            "UPDATE provider_handoffs SET state='TARGET_RUNNING', updated_at=? WHERE handoff_id=?",
            (now_iso, handoff_id),
        )
        ev_id = _append_event(
            conn,
            handoff_id=handoff_id,
            event_type="handoff.target_running",
            actor=tgt,
            details={"target_session_id": target_session_id.strip()},
            now_iso=now_iso,
        )
        conn.commit()
        row2 = conn.execute("SELECT * FROM provider_handoffs WHERE handoff_id=?", (handoff_id,)).fetchone()
    assert row2 is not None
    return _row_to_record(row2), ev_id


def submit_target_result(
    db_path: Path | str,
    handoff_id: str,
    *,
    target_provider: str,
    target_session_id: str,
    result_summary: str,
    result_hash: str,
    now: datetime | None = None,
) -> tuple[HandoffRecord, str]:
    current = now or _now_utc()
    now_iso = current.isoformat()
    tgt = target_provider.strip().upper()
    if not result_hash.startswith("sha256:"):
        raise HandoffError("INVALID_RESULT_HASH", "result_hash must be a sha256: digest")
    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_tables(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM provider_handoffs WHERE handoff_id=?", (handoff_id,)).fetchone()
        if row is None:
            conn.rollback()
            raise HandoffError("HANDOFF_NOT_FOUND", f"Unknown handoff_id: {handoff_id}")
        record = _row_to_record(row)
        if record.state in {"RESULT_SUBMITTED", "HUMAN_REVIEW_PENDING"}:
            if record.result_hash == result_hash and record.target_session_id == target_session_id.strip():
                ev_id = _append_event(
                    conn,
                    handoff_id=handoff_id,
                    event_type="handoff.result_duplicate_ignored",
                    actor=tgt,
                    details={"result_hash": result_hash},
                    now_iso=now_iso,
                )
                conn.commit()
                return record, ev_id
            conn.rollback()
            raise HandoffError("CONFLICTING_RESULT", "Conflicting result already submitted for this handoff")
        _assert_transition(record.state, "RESULT_SUBMITTED")
        if record.envelope.target_provider != tgt or record.target_session_id != target_session_id.strip():
            conn.rollback()
            raise HandoffError("SESSION_MISMATCH", "Only the acknowledged target session may submit results")
        conn.execute(
            "UPDATE provider_handoffs SET state='RESULT_SUBMITTED', result_summary=?, "
            "result_hash=?, updated_at=? WHERE handoff_id=?",
            (result_summary.strip(), result_hash.strip(), now_iso, handoff_id),
        )
        ev_id = _append_event(
            conn,
            handoff_id=handoff_id,
            event_type="handoff.result_submitted",
            actor=tgt,
            details={"result_hash": result_hash.strip(), "target_session_id": target_session_id.strip()},
            now_iso=now_iso,
        )
        conn.commit()
        row2 = conn.execute("SELECT * FROM provider_handoffs WHERE handoff_id=?", (handoff_id,)).fetchone()
    assert row2 is not None
    return _row_to_record(row2), ev_id


def request_human_review(
    db_path: Path | str,
    handoff_id: str,
    *,
    actor: str,
    now: datetime | None = None,
) -> tuple[HandoffRecord, str]:
    current = now or _now_utc()
    now_iso = current.isoformat()
    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_tables(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM provider_handoffs WHERE handoff_id=?", (handoff_id,)).fetchone()
        if row is None:
            conn.rollback()
            raise HandoffError("HANDOFF_NOT_FOUND", f"Unknown handoff_id: {handoff_id}")
        record = _row_to_record(row)
        _assert_transition(record.state, "HUMAN_REVIEW_PENDING")
        conn.execute(
            "UPDATE provider_handoffs SET state='HUMAN_REVIEW_PENDING', updated_at=? WHERE handoff_id=?",
            (now_iso, handoff_id),
        )
        ev_id = _append_event(
            conn,
            handoff_id=handoff_id,
            event_type="handoff.human_review_pending",
            actor=actor,
            details={"review_independence": record.review_independence},
            now_iso=now_iso,
        )
        conn.commit()
        row2 = conn.execute("SELECT * FROM provider_handoffs WHERE handoff_id=?", (handoff_id,)).fetchone()
    assert row2 is not None
    return _row_to_record(row2), ev_id


def decide_handoff(
    db_path: Path | str,
    handoff_id: str,
    *,
    decision: str,  # ACCEPTED | REJECTED | BLOCKED
    human_actor: str,
    note: str = "",
    now: datetime | None = None,
) -> tuple[HandoffRecord, str]:
    """Final human-gated decision. Never allows provider self-approval."""
    current = now or _now_utc()
    now_iso = current.isoformat()
    target_state = decision.strip().upper()
    if target_state not in {"ACCEPTED", "REJECTED", "BLOCKED"}:
        raise HandoffError("INVALID_DECISION", f"Unsupported final decision: {decision}")
    actor = human_actor.strip()
    if not actor or actor.upper() in PROVIDER_CAPABILITIES or actor.lower().startswith("agent_"):
        raise HandoffError("HUMAN_DECISION_REQUIRED", "Only an authorized human actor may accept/reject a handoff")

    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_tables(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM provider_handoffs WHERE handoff_id=?", (handoff_id,)).fetchone()
        if row is None:
            conn.rollback()
            raise HandoffError("HANDOFF_NOT_FOUND", f"Unknown handoff_id: {handoff_id}")
        record = _row_to_record(row)
        _assert_transition(record.state, target_state)
        conn.execute(
            "UPDATE provider_handoffs SET state=?, decided_by=?, decision_note=?, updated_at=? "
            "WHERE handoff_id=?",
            (target_state, actor, note.strip(), now_iso, handoff_id),
        )
        ev_id = _append_event(
            conn,
            handoff_id=handoff_id,
            event_type=f"handoff.{target_state.lower()}",
            actor=actor,
            details={"decision": target_state, "review_independence": record.review_independence},
            now_iso=now_iso,
        )
        conn.commit()
        row2 = conn.execute("SELECT * FROM provider_handoffs WHERE handoff_id=?", (handoff_id,)).fetchone()
    assert row2 is not None
    return _row_to_record(row2), ev_id


def get_handoff(db_path: Path | str, handoff_id: str) -> HandoffRecord | None:
    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_tables(conn)
        row = conn.execute("SELECT * FROM provider_handoffs WHERE handoff_id=?", (handoff_id,)).fetchone()
    return _row_to_record(row) if row else None


def list_handoffs(
    db_path: Path | str,
    *,
    workspace_id: str,
    state: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[HandoffRecord], int]:
    """Workspace-scoped paginated listing ordered newest-first."""
    bounded_limit = max(1, min(100, int(limit)))
    bounded_offset = max(0, int(offset))
    state_filter = state.strip().upper() if state else None
    if state_filter is not None and state_filter not in HANDOFF_STATES:
        raise HandoffError("INVALID_STATE_FILTER", f"Unsupported handoff state filter: {state}")

    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_tables(conn)
        rows = conn.execute(
            "SELECT * FROM provider_handoffs ORDER BY updated_at DESC, rowid DESC"
        ).fetchall()

    matched: list[HandoffRecord] = []
    for row in rows:
        rec = _row_to_record(row)
        if rec.envelope.workspace_id != workspace_id:
            continue
        if state_filter is not None and rec.state != state_filter:
            continue
        matched.append(rec)

    total = len(matched)
    return matched[bounded_offset : bounded_offset + bounded_limit], total


def list_handoff_events(db_path: Path | str, handoff_id: str) -> list[dict[str, Any]]:
    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_tables(conn)
        rows = conn.execute(
            "SELECT * FROM provider_handoff_events WHERE handoff_id=? ORDER BY created_at, rowid",
            (handoff_id,),
        ).fetchall()
    return [
        {
            "event_id": r["event_id"],
            "handoff_id": r["handoff_id"],
            "event_type": r["event_type"],
            "actor": r["actor"],
            "details": json.loads(r["details_json"]),
            "created_at": r["created_at"],
        }
        for r in rows
    ]
