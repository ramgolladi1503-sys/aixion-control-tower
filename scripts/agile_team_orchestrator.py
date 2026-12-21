#!/usr/bin/env python3
"""Durable SQLite-backed Agile Team Orchestrator for Poket / Aixion Agent OS.

Enforces:
  CREATED -> PLANNED -> ASSIGNED -> RUNNING -> REVIEW -> QA -> FOUNDER_APPROVAL -> COMPLETED
with remediation loops (REVIEW|QA -> ASSIGNED) and explicit FAILED, BLOCKED, DENIED, CANCELLED states.

Never skips REVIEW, QA, or FOUNDER_APPROVAL. All state transitions and evidence hashes are
persisted atomically in SQLite so coordinator restarts preserve full state.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any


LIFECYCLE_STATES = frozenset(
    {
        "CREATED",
        "PLANNED",
        "ASSIGNED",
        "RUNNING",
        "REVIEW",
        "QA",
        "FOUNDER_APPROVAL",
        "COMPLETED",
        "FAILED",
        "BLOCKED",
        "DENIED",
        "CANCELLED",
    }
)

EXCEPTIONAL_STATES = frozenset({"FAILED", "BLOCKED", "DENIED", "CANCELLED"})

ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
    "CREATED": frozenset({"PLANNED"}) | EXCEPTIONAL_STATES,
    "PLANNED": frozenset({"ASSIGNED"}) | EXCEPTIONAL_STATES,
    "ASSIGNED": frozenset({"RUNNING"}) | EXCEPTIONAL_STATES,
    "RUNNING": frozenset({"REVIEW"}) | EXCEPTIONAL_STATES,
    "REVIEW": frozenset({"QA", "ASSIGNED"}) | EXCEPTIONAL_STATES,
    "QA": frozenset({"FOUNDER_APPROVAL", "ASSIGNED"}) | EXCEPTIONAL_STATES,
    "FOUNDER_APPROVAL": frozenset({"COMPLETED", "DENIED"}) | EXCEPTIONAL_STATES,
    "COMPLETED": frozenset(),
    "FAILED": frozenset({"ASSIGNED"}),
    "BLOCKED": frozenset({"ASSIGNED", "PLANNED"}),
    "DENIED": frozenset(),
    "CANCELLED": frozenset(),
}


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha256_canonical(data: Any) -> str:
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class AgileOrchestratorStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS agile_work_orders (
                    work_order_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    assigned_role TEXT NOT NULL,
                    assigned_agent TEXT NOT NULL,
                    scope_contract_json TEXT NOT NULL,
                    scope_contract_sha256 TEXT NOT NULL,
                    repository_path TEXT NOT NULL,
                    branch_name TEXT NOT NULL,
                    allowed_actions_json TEXT NOT NULL,
                    prohibited_actions_json TEXT NOT NULL,
                    dependencies_json TEXT NOT NULL,
                    lifecycle_state TEXT NOT NULL,
                    approval_refs_json TEXT NOT NULL,
                    evidence_refs_json TEXT NOT NULL,
                    retry_count INTEGER NOT NULL DEFAULT 0,
                    max_retries INTEGER NOT NULL DEFAULT 2,
                    last_error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS agile_transitions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    work_order_id TEXT NOT NULL,
                    from_state TEXT,
                    to_state TEXT NOT NULL,
                    role TEXT NOT NULL,
                    agent TEXT NOT NULL,
                    correlation_id TEXT,
                    note TEXT NOT NULL,
                    evidence_sha256 TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (work_order_id) REFERENCES agile_work_orders(work_order_id)
                );
                """
            )

    def create_work_order(
        self,
        *,
        work_order_id: str,
        project_id: str,
        title: str,
        description: str,
        scope_contract: dict[str, Any],
        repository_path: str,
        branch_name: str,
        allowed_actions: list[str],
        prohibited_actions: list[str],
        dependencies: list[str] | None = None,
        max_retries: int = 2,
        actor_role: str = "Product Owner",
        actor_agent: str = "founder",
        correlation_id: str | None = None,
    ) -> dict[str, Any]:
        contract_sha = sha256_canonical(scope_contract)
        now = utc_now()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO agile_work_orders (
                    work_order_id, project_id, title, description,
                    assigned_role, assigned_agent,
                    scope_contract_json, scope_contract_sha256,
                    repository_path, branch_name,
                    allowed_actions_json, prohibited_actions_json, dependencies_json,
                    lifecycle_state, approval_refs_json, evidence_refs_json,
                    retry_count, max_retries, last_error, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, NULL, ?, ?)
                """,
                (
                    work_order_id,
                    project_id,
                    title,
                    description,
                    "Product Owner",
                    "founder",
                    json.dumps(scope_contract, sort_keys=True),
                    contract_sha,
                    repository_path,
                    branch_name,
                    json.dumps(allowed_actions),
                    json.dumps(prohibited_actions),
                    json.dumps(dependencies or []),
                    "CREATED",
                    json.dumps([]),
                    json.dumps({}),
                    max_retries,
                    now,
                    now,
                ),
            )
            conn.execute(
                """
                INSERT INTO agile_transitions (
                    work_order_id, from_state, to_state, role, agent,
                    correlation_id, note, evidence_sha256, created_at
                ) VALUES (?, NULL, 'CREATED', ?, ?, ?, ?, ?, ?)
                """,
                (
                    work_order_id,
                    actor_role,
                    actor_agent,
                    correlation_id,
                    f"Work order created with frozen scope contract {contract_sha[:12]}",
                    contract_sha,
                    now,
                ),
            )
        return self.get_work_order(work_order_id)

    def transition(
        self,
        work_order_id: str,
        to_state: str,
        *,
        role: str,
        agent: str,
        note: str,
        correlation_id: str | None = None,
        evidence_updates: dict[str, Any] | None = None,
        approval_ref: dict[str, Any] | None = None,
        evidence_sha256: str | None = None,
        last_error: str | None = None,
        increment_retry: bool = False,
    ) -> dict[str, Any]:
        if to_state not in LIFECYCLE_STATES:
            raise ValueError(f"Unknown lifecycle state: {to_state!r}")

        now = utc_now()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM agile_work_orders WHERE work_order_id = ?",
                (work_order_id,),
            ).fetchone()
            if row is None:
                raise KeyError(f"Work order not found: {work_order_id}")

            from_state = row["lifecycle_state"]
            allowed = ALLOWED_TRANSITIONS.get(from_state, frozenset())
            if to_state not in allowed:
                raise ValueError(
                    f"Illegal lifecycle transition {from_state} -> {to_state} "
                    f"(allowed: {sorted(allowed)})"
                )

            evidence = json.loads(row["evidence_refs_json"])
            if evidence_updates:
                evidence.update(evidence_updates)

            approvals = json.loads(row["approval_refs_json"])
            if approval_ref:
                approvals.append(approval_ref)

            retry_count = int(row["retry_count"]) + (1 if increment_retry else 0)
            if increment_retry and retry_count > int(row["max_retries"]):
                raise ValueError(
                    f"Work order {work_order_id} exceeded max_retries={row['max_retries']}"
                )

            conn.execute(
                """
                UPDATE agile_work_orders
                SET lifecycle_state = ?,
                    assigned_role = ?,
                    assigned_agent = ?,
                    approval_refs_json = ?,
                    evidence_refs_json = ?,
                    retry_count = ?,
                    last_error = ?,
                    updated_at = ?
                WHERE work_order_id = ?
                """,
                (
                    to_state,
                    role,
                    agent,
                    json.dumps(approvals),
                    json.dumps(evidence, sort_keys=True),
                    retry_count,
                    last_error,
                    now,
                    work_order_id,
                ),
            )
            conn.execute(
                """
                INSERT INTO agile_transitions (
                    work_order_id, from_state, to_state, role, agent,
                    correlation_id, note, evidence_sha256, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    work_order_id,
                    from_state,
                    to_state,
                    role,
                    agent,
                    correlation_id,
                    note,
                    evidence_sha256,
                    now,
                ),
            )
        return self.get_work_order(work_order_id)

    def get_work_order(self, work_order_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM agile_work_orders WHERE work_order_id = ?",
                (work_order_id,),
            ).fetchone()
            if row is None:
                raise KeyError(f"Work order not found: {work_order_id}")
            transitions = conn.execute(
                "SELECT * FROM agile_transitions WHERE work_order_id = ? ORDER BY id ASC",
                (work_order_id,),
            ).fetchall()

        return {
            "work_order_id": row["work_order_id"],
            "project_id": row["project_id"],
            "title": row["title"],
            "description": row["description"],
            "assigned_role": row["assigned_role"],
            "assigned_agent": row["assigned_agent"],
            "scope_contract": json.loads(row["scope_contract_json"]),
            "scope_contract_sha256": row["scope_contract_sha256"],
            "repository_path": row["repository_path"],
            "branch_name": row["branch_name"],
            "allowed_actions": json.loads(row["allowed_actions_json"]),
            "prohibited_actions": json.loads(row["prohibited_actions_json"]),
            "dependencies": json.loads(row["dependencies_json"]),
            "lifecycle_state": row["lifecycle_state"],
            "approval_refs": json.loads(row["approval_refs_json"]),
            "evidence_refs": json.loads(row["evidence_refs_json"]),
            "retry_count": row["retry_count"],
            "max_retries": row["max_retries"],
            "last_error": row["last_error"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "transitions": [dict(t) for t in transitions],
        }
