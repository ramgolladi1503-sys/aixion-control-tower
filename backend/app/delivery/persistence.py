from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DELIVERY_MIGRATION_ID = "20261223_delivery_github_mvp_v1"

SQLITE_MIGRATION_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS delivery_schema_migrations (
        migration_id TEXT PRIMARY KEY,
        applied_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS delivery_github_installations (
        installation_id INTEGER PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        account_login TEXT NOT NULL,
        active INTEGER NOT NULL DEFAULT 1,
        permissions_json TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS delivery_github_repos (
        installation_id INTEGER NOT NULL,
        repository_full_name TEXT NOT NULL,
        workspace_id TEXT NOT NULL,
        project_id TEXT NOT NULL,
        write_authorized INTEGER NOT NULL DEFAULT 0,
        active INTEGER NOT NULL DEFAULT 1,
        last_event_at TEXT,
        last_commit_sha TEXT,
        pr_refs_json TEXT NOT NULL DEFAULT '{}',
        check_runs_json TEXT NOT NULL DEFAULT '{}',
        PRIMARY KEY (installation_id, repository_full_name)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS delivery_github_webhook_deliveries (
        delivery_id TEXT PRIMARY KEY,
        installation_id INTEGER NOT NULL,
        event_type TEXT NOT NULL,
        outcome TEXT NOT NULL,
        received_at TEXT NOT NULL
    )
    """,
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
    """,
)

ROLLBACK_STATEMENTS: tuple[str, ...] = (
    "DROP TABLE IF EXISTS delivery_story_events",
    "DROP TABLE IF EXISTS delivery_github_webhook_deliveries",
    "DROP TABLE IF EXISTS delivery_github_repos",
    "DROP TABLE IF EXISTS delivery_github_installations",
    "DROP TABLE IF EXISTS delivery_schema_migrations",
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class SQLiteDeliveryRepository:
    """Durable SQLite adapter for local tests & staging rehearsal (never silent prod fallback)."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def migrate(self) -> None:
        with self._connect() as conn:
            for stmt in SQLITE_MIGRATION_STATEMENTS:
                conn.execute(stmt)
            conn.execute(
                "INSERT OR IGNORE INTO delivery_schema_migrations(migration_id, applied_at) VALUES(?, ?)",
                (DELIVERY_MIGRATION_ID, _now_iso()),
            )
            conn.commit()

    def rollback(self) -> None:
        with self._connect() as conn:
            for stmt in ROLLBACK_STATEMENTS:
                conn.execute(stmt)
            conn.commit()

    def upsert_installation(
        self,
        *,
        installation_id: int,
        workspace_id: str,
        account_login: str,
        permissions: dict[str, str],
        project_repo_map: dict[str, str],
        write_authorized: bool = False,
        active: bool = True,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO delivery_github_installations"
                "(installation_id, workspace_id, account_login, active, permissions_json, updated_at) "
                "VALUES(?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(installation_id) DO UPDATE SET "
                "workspace_id=excluded.workspace_id, account_login=excluded.account_login, "
                "active=excluded.active, permissions_json=excluded.permissions_json, "
                "updated_at=excluded.updated_at",
                (
                    installation_id,
                    workspace_id,
                    account_login,
                    1 if active else 0,
                    json.dumps(permissions),
                    _now_iso(),
                ),
            )
            for repo_full_name, project_id in project_repo_map.items():
                conn.execute(
                    "INSERT INTO delivery_github_repos"
                    "(installation_id, repository_full_name, workspace_id, project_id, "
                    "write_authorized, active, pr_refs_json, check_runs_json) "
                    "VALUES(?, ?, ?, ?, ?, 1, '{}', '{}') "
                    "ON CONFLICT(installation_id, repository_full_name) DO UPDATE SET "
                    "workspace_id=excluded.workspace_id, project_id=excluded.project_id, "
                    "write_authorized=excluded.write_authorized, active=1",
                    (
                        installation_id,
                        repo_full_name,
                        workspace_id,
                        project_id,
                        1 if write_authorized else 0,
                    ),
                )
            conn.commit()

    def get_installation(self, installation_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM delivery_github_installations WHERE installation_id=?",
                (installation_id,),
            ).fetchone()
        if row is None:
            return None
        return {
            "installation_id": row["installation_id"],
            "workspace_id": row["workspace_id"],
            "account_login": row["account_login"],
            "active": bool(row["active"]),
            "permissions": json.loads(row["permissions_json"]),
            "updated_at": row["updated_at"],
        }

    def set_installation_active(self, installation_id: int, active: bool) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE delivery_github_installations SET active=?, updated_at=? WHERE installation_id=?",
                (1 if active else 0, _now_iso(), installation_id),
            )
            conn.commit()

    def get_repo(self, installation_id: int, repository_full_name: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM delivery_github_repos WHERE installation_id=? AND repository_full_name=?",
                (installation_id, repository_full_name),
            ).fetchone()
        if row is None:
            return None
        return {
            "installation_id": row["installation_id"],
            "repository_full_name": row["repository_full_name"],
            "workspace_id": row["workspace_id"],
            "project_id": row["project_id"],
            "write_authorized": bool(row["write_authorized"]),
            "active": bool(row["active"]),
            "last_event_at": row["last_event_at"],
            "last_commit_sha": row["last_commit_sha"],
            "pr_refs": json.loads(row["pr_refs_json"]),
            "check_runs": json.loads(row["check_runs_json"]),
        }

    def set_repo_active(self, installation_id: int, repository_full_name: str, active: bool) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE delivery_github_repos SET active=? "
                "WHERE installation_id=? AND repository_full_name=?",
                (1 if active else 0, installation_id, repository_full_name),
            )
            conn.commit()

    def record_delivery_if_new(
        self,
        *,
        delivery_id: str,
        installation_id: int,
        event_type: str,
        outcome: str,
    ) -> bool:
        """Atomically claim delivery_id. Returns True if newly inserted, False if duplicate."""
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT OR IGNORE INTO delivery_github_webhook_deliveries"
                "(delivery_id, installation_id, event_type, outcome, received_at) "
                "VALUES(?, ?, ?, ?, ?)",
                (delivery_id, installation_id, event_type, outcome, _now_iso()),
            )
            conn.commit()
            return cur.rowcount == 1

    def update_repo_state(
        self,
        *,
        installation_id: int,
        repository_full_name: str,
        last_event_at: str,
        last_commit_sha: str | None,
        pr_refs: dict[str, Any],
        check_runs: dict[str, Any],
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE delivery_github_repos SET "
                "last_event_at=?, last_commit_sha=?, pr_refs_json=?, check_runs_json=? "
                "WHERE installation_id=? AND repository_full_name=?",
                (
                    last_event_at,
                    last_commit_sha,
                    json.dumps(pr_refs),
                    json.dumps(check_runs),
                    installation_id,
                    repository_full_name,
                ),
            )
            conn.commit()

    def append_event(
        self,
        *,
        event_id: str,
        project_id: str,
        story_id: str | None,
        event_type: str,
        actor: str,
        details: dict[str, Any],
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO delivery_story_events"
                "(event_id, project_id, story_id, event_type, actor, details_json, created_at) "
                "VALUES(?, ?, ?, ?, ?, ?, ?)",
                (event_id, project_id, story_id, event_type, actor, json.dumps(details), _now_iso()),
            )
            conn.commit()
