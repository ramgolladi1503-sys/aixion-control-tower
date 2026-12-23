"""Read-only, opt-in Existing Project & Session Discovery Engine (PK-10A).

Design guarantees:
- Scans ONLY explicitly allowlisted roots (never crawls the entire disk or home dir).
- Strictly read-only: never modifies repositories, worktrees, or provider configs.
- Guards against symlink escape, unreadable roots, and secret-bearing Git remote URLs.
- Separates `project_id`, `workspace_id`, `repo_identity`, `worktree_identity`,
  `provider`, `provider_session_id`, and `observed_at`.
- Never conflates same-name folders belonging to different Git repositories.
- Never assumes a discovered/stale session is live or resumable (`RESUMABLE_VERIFIED`
  requires independent runtime proof).
- Requires explicit owner confirmation before persisting confirmed project groupings.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import sqlite3
import subprocess
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

SESSION_STATES = frozenset({
    "DISCOVERED",
    "RECENTLY_OBSERVED",
    "CONNECTED",
    "RESUMABLE_VERIFIED",
    "UNKNOWN",
})

PROPOSAL_STATUSES = frozenset({
    "PROPOSED",
    "CONFIRMED",
    "REJECTED",
    "CONFLICT_UNLINKED",
})

_SSH_REMOTE_RE = re.compile(r"^(?:[^@\s]+@)?([^:\s/]+):([^\s]+)$")


class DiscoveryError(Exception):
    """Fail-closed error for invalid discovery inputs or authorization violations."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _stable_id(prefix: str, material: str) -> str:
    return f"{prefix}_{hashlib.sha256(material.encode('utf-8')).hexdigest()[:12]}"


def normalize_git_remote(raw_url: str) -> tuple[str, bool]:
    """Normalize a Git remote URL to `host/path` without credentials or `.git`.

    Returns `(normalized_repo_identity, redacted_credentials)`.
    """
    cleaned = raw_url.strip()
    if not cleaned:
        return "", False

    redacted = False
    if "://" in cleaned:
        parts = urlsplit(cleaned)
        if parts.username is not None or parts.password is not None:
            redacted = True
        host = (parts.hostname or "").lower()
        path = parts.path.strip("/")
        if path.endswith(".git"):
            path = path[:-4]
        if not host or not path:
            return "", redacted
        return f"{host}/{path}".lower(), redacted

    ssh_match = _SSH_REMOTE_RE.match(cleaned)
    if ssh_match:
        # user@host:owner/repo.git -> never expose username if non-git
        user_prefix = cleaned.split("@", 1)[0] if "@" in cleaned else ""
        if user_prefix and user_prefix.lower() not in {"git"}:
            redacted = True
        host = ssh_match.group(1).lower()
        path = ssh_match.group(2).strip("/")
        if path.endswith(".git"):
            path = path[:-4]
        return f"{host}/{path}".lower(), redacted

    # Local path remote fallback
    return f"local:{_stable_id('path', os.path.realpath(cleaned))}", False


def _git_readonly(cwd: Path, args: list[str], timeout: float = 5.0) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0"},
        )
        if proc.returncode != 0:
            return None
        return proc.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def _is_within_root(candidate_real: str, root_real: str) -> bool:
    try:
        return os.path.commonpath([candidate_real, root_real]) == root_real
    except ValueError:
        return False


def _ensure_tables(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS discovery_proposals (
            proposal_id TEXT PRIMARY KEY,
            workspace_id TEXT NOT NULL,
            project_id TEXT NOT NULL,
            repo_identity TEXT NOT NULL,
            display_name TEXT NOT NULL,
            status TEXT NOT NULL,
            confidence TEXT NOT NULL,
            evidence_source TEXT NOT NULL,
            worktrees_json TEXT NOT NULL,
            redacted_credentials INTEGER NOT NULL DEFAULT 0,
            conflict_reason TEXT,
            observed_at TEXT NOT NULL,
            decided_by TEXT,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS confirmed_projects (
            project_id TEXT PRIMARY KEY,
            workspace_id TEXT NOT NULL,
            repo_identity TEXT NOT NULL,
            display_name TEXT NOT NULL,
            confirmed_by TEXT NOT NULL,
            confirmed_at TEXT NOT NULL,
            evidence_source TEXT NOT NULL,
            UNIQUE(workspace_id, repo_identity)
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS discovered_worktrees (
            worktree_identity TEXT PRIMARY KEY,
            workspace_id TEXT NOT NULL,
            project_id TEXT NOT NULL,
            repo_identity TEXT NOT NULL,
            canonical_path TEXT NOT NULL,
            branch TEXT,
            head_sha TEXT,
            observed_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS discovered_sessions (
            session_key TEXT PRIMARY KEY,
            workspace_id TEXT NOT NULL,
            project_id TEXT,
            provider TEXT NOT NULL,
            provider_session_id TEXT NOT NULL,
            session_state TEXT NOT NULL,
            evidence_source TEXT NOT NULL,
            confidence TEXT NOT NULL,
            last_observed_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS discovery_audit_events (
            event_id TEXT PRIMARY KEY,
            workspace_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            actor TEXT NOT NULL,
            details_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )


def _audit(
    conn: sqlite3.Connection,
    *,
    workspace_id: str,
    event_type: str,
    actor: str,
    details: dict[str, Any],
    now_iso: str,
) -> str:
    ev_id = f"dev_{secrets.token_hex(6)}"
    conn.execute(
        "INSERT INTO discovery_audit_events(event_id, workspace_id, event_type, actor, details_json, created_at) "
        "VALUES(?, ?, ?, ?, ?, ?)",
        (ev_id, workspace_id, event_type, actor, json.dumps(details, sort_keys=True), now_iso),
    )
    return ev_id


def _inspect_git_dir(candidate: Path) -> dict[str, Any] | None:
    dot_git = candidate / ".git"
    if not (dot_git.is_dir() or dot_git.is_file()):
        return None
    toplevel = _git_readonly(candidate, ["rev-parse", "--show-toplevel"])
    if not toplevel:
        return None
    common_dir = _git_readonly(candidate, ["rev-parse", "--path-format=absolute", "--git-common-dir"])
    if not common_dir:
        common_dir = _git_readonly(candidate, ["rev-parse", "--git-common-dir"]) or toplevel
    if not os.path.isabs(common_dir):
        common_dir = os.path.join(toplevel, common_dir)
    common_real = os.path.realpath(common_dir)
    top_real = os.path.realpath(toplevel)
    branch = _git_readonly(candidate, ["branch", "--show-current"]) or "DETACHED"
    head_sha = _git_readonly(candidate, ["rev-parse", "HEAD"]) or ""
    raw_remote = _git_readonly(candidate, ["remote", "get-url", "origin"]) or ""

    redacted = False
    if raw_remote:
        repo_identity, redacted = normalize_git_remote(raw_remote)
        confidence = "HIGH_REMOTE_ORIGIN"
    else:
        repo_identity = f"local:{_stable_id('repo', common_real)}"
        confidence = "MEDIUM_LOCAL_GIT_COMMON_DIR"

    return {
        "canonical_path": top_real,
        "worktree_identity": _stable_id("wt", top_real),
        "repo_identity": repo_identity,
        "display_name": Path(top_real).name,
        "branch": branch,
        "head_sha": head_sha[:40] if head_sha else "",
        "redacted_credentials": redacted,
        "confidence": confidence,
        "has_agents_dir": (Path(top_real) / ".agents").is_dir(),
        "has_codex_dir": (Path(top_real) / ".codex").is_dir(),
    }


def scan_allowlisted_roots(
    *,
    db_path: Path | str,
    workspace_id: str,
    actor: str,
    roots: list[str],
    max_depth: int = 2,
    max_entries: int = 200,
    timeout_seconds: float = 15.0,
) -> dict[str, Any]:
    """Read-only bounded scan of explicitly allowlisted roots."""
    if not workspace_id.strip():
        raise DiscoveryError("MISSING_WORKSPACE", "workspace_id is required")
    if not roots:
        raise DiscoveryError("MISSING_ROOTS", "At least one explicit allowlisted root is required")

    now_iso = _now_iso()
    deadline = time.monotonic() + max(1.0, float(timeout_seconds))
    skipped: list[dict[str, str]] = []
    seen_worktrees: set[str] = set()
    grouped: dict[str, dict[str, Any]] = {}
    scanned_count = 0

    for raw_root in roots:
        root_str = str(raw_root).strip()
        if not root_str:
            continue
        root_path = Path(root_str)
        if not os.path.exists(root_path):
            skipped.append({"path": root_str, "reason": "MISSING"})
            continue
        if not os.access(root_path, os.R_OK | os.X_OK):
            skipped.append({"path": root_str, "reason": "UNREADABLE"})
            continue

        root_real = os.path.realpath(root_path)
        queue: list[tuple[Path, int]] = [(Path(root_real), 0)]

        while queue and scanned_count < max_entries and time.monotonic() < deadline:
            cur_dir, depth = queue.pop(0)
            scanned_count += 1
            cur_real = os.path.realpath(cur_dir)

            if not _is_within_root(cur_real, root_real):
                skipped.append({"path": str(cur_dir), "reason": "SYMLINK_ESCAPE_SKIPPED"})
                continue

            info = _inspect_git_dir(Path(cur_real))
            if info is not None:
                if not _is_within_root(info["canonical_path"], root_real):
                    skipped.append({"path": str(cur_dir), "reason": "SYMLINK_ESCAPE_SKIPPED"})
                    continue
                wt_id = info["worktree_identity"]
                if wt_id not in seen_worktrees:
                    seen_worktrees.add(wt_id)
                    repo_id = info["repo_identity"]
                    proj_id = _stable_id("proj", f"{workspace_id}:{repo_id}")
                    bucket = grouped.setdefault(
                        repo_id,
                        {
                            "project_id": proj_id,
                            "repo_identity": repo_id,
                            "display_name": info["display_name"],
                            "confidence": info["confidence"],
                            "redacted_credentials": False,
                            "worktrees": [],
                        },
                    )
                    bucket["redacted_credentials"] = bucket["redacted_credentials"] or info["redacted_credentials"]
                    bucket["worktrees"].append({
                        "worktree_identity": wt_id,
                        "canonical_path": info["canonical_path"],
                        "branch": info["branch"],
                        "head_sha": info["head_sha"],
                        "has_agents_dir": info["has_agents_dir"],
                        "has_codex_dir": info["has_codex_dir"],
                    })
                # Do not recurse inside a discovered git worktree
                continue

            if depth >= max_depth:
                continue

            try:
                with os.scandir(cur_real) as it:
                    for entry in sorted(it, key=lambda e: e.name):
                        if entry.name.startswith("."):
                            continue
                        try:
                            if entry.is_symlink():
                                target_real = os.path.realpath(entry.path)
                                if not _is_within_root(target_real, root_real):
                                    skipped.append({"path": entry.path, "reason": "SYMLINK_ESCAPE_SKIPPED"})
                                    continue
                                if Path(target_real).is_dir():
                                    queue.append((Path(target_real), depth + 1))
                            elif entry.is_dir(follow_symlinks=False):
                                queue.append((Path(entry.path), depth + 1))
                        except OSError:
                            skipped.append({"path": entry.path, "reason": "UNREADABLE"})
            except OSError:
                skipped.append({"path": cur_real, "reason": "UNREADABLE"})

    proposals_out: list[dict[str, Any]] = []
    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_tables(conn)
        conn.execute("BEGIN IMMEDIATE")

        for repo_id, bucket in sorted(grouped.items()):
            proposal_id = _stable_id("dprop", f"{workspace_id}:{repo_id}")
            existing = conn.execute(
                "SELECT * FROM discovery_proposals WHERE proposal_id=?", (proposal_id,)
            ).fetchone()
            status = "PROPOSED"
            conflict_reason = None

            # Check if any worktree path was previously confirmed under a DIFFERENT repo_identity
            for wt in bucket["worktrees"]:
                prev_wt = conn.execute(
                    "SELECT repo_identity FROM discovered_worktrees WHERE worktree_identity=? AND workspace_id=?",
                    (wt["worktree_identity"], workspace_id),
                ).fetchone()
                if prev_wt is not None and prev_wt["repo_identity"] != repo_id:
                    status = "CONFLICT_UNLINKED"
                    conflict_reason = f"Path moved from {prev_wt['repo_identity']} to {repo_id}"
                    break

            if existing is not None and existing["status"] == "CONFIRMED" and status != "CONFLICT_UNLINKED":
                status = "CONFIRMED"
            elif existing is not None and existing["status"] == "REJECTED" and status != "CONFLICT_UNLINKED":
                status = "REJECTED"

            conn.execute(
                "INSERT INTO discovery_proposals("
                "proposal_id, workspace_id, project_id, repo_identity, display_name, status, "
                "confidence, evidence_source, worktrees_json, redacted_credentials, conflict_reason, "
                "observed_at, updated_at"
                ") VALUES(?, ?, ?, ?, ?, ?, ?, 'git_readonly_scan', ?, ?, ?, ?, ?) "
                "ON CONFLICT(proposal_id) DO UPDATE SET "
                "worktrees_json=excluded.worktrees_json, status=excluded.status, "
                "redacted_credentials=excluded.redacted_credentials, conflict_reason=excluded.conflict_reason, "
                "observed_at=excluded.observed_at, updated_at=excluded.updated_at",
                (
                    proposal_id,
                    workspace_id,
                    bucket["project_id"],
                    repo_id,
                    bucket["display_name"],
                    status,
                    bucket["confidence"],
                    json.dumps(bucket["worktrees"], sort_keys=True),
                    int(bucket["redacted_credentials"]),
                    conflict_reason,
                    now_iso,
                    now_iso,
                ),
            )

            for wt in bucket["worktrees"]:
                if status == "CONFLICT_UNLINKED":
                    continue
                conn.execute(
                    "INSERT INTO discovered_worktrees("
                    "worktree_identity, workspace_id, project_id, repo_identity, canonical_path, "
                    "branch, head_sha, observed_at"
                    ") VALUES(?, ?, ?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT(worktree_identity) DO UPDATE SET "
                    "branch=excluded.branch, head_sha=excluded.head_sha, observed_at=excluded.observed_at",
                    (
                        wt["worktree_identity"],
                        workspace_id,
                        bucket["project_id"],
                        repo_id,
                        wt["canonical_path"],
                        wt["branch"],
                        wt["head_sha"],
                        now_iso,
                    ),
                )

            _audit(
                conn,
                workspace_id=workspace_id,
                event_type="discovery.refreshed" if existing else "discovery.proposed",
                actor=actor,
                details={
                    "proposal_id": proposal_id,
                    "repo_identity": repo_id,
                    "worktree_count": len(bucket["worktrees"]),
                    "status": status,
                },
                now_iso=now_iso,
            )
            proposals_out.append({
                "proposal_id": proposal_id,
                "project_id": bucket["project_id"],
                "repo_identity": repo_id,
                "display_name": bucket["display_name"],
                "status": status,
                "confidence": bucket["confidence"],
                "worktree_count": len(bucket["worktrees"]),
                "worktrees": bucket["worktrees"],
                "redacted_credentials": bucket["redacted_credentials"],
                "conflict_reason": conflict_reason,
            })

        ev_scan = _audit(
            conn,
            workspace_id=workspace_id,
            event_type="discovery.scanned",
            actor=actor,
            details={
                "roots_count": len(roots),
                "scanned_dirs": scanned_count,
                "proposals_count": len(proposals_out),
                "skipped_count": len(skipped),
            },
            now_iso=now_iso,
        )
        conn.commit()

    return {
        "event_id": ev_scan,
        "workspace_id": workspace_id,
        "scanned_dirs": scanned_count,
        "proposals": proposals_out,
        "skipped": skipped,
        "observed_at": now_iso,
    }


def record_observed_session(
    *,
    db_path: Path | str,
    workspace_id: str,
    project_id: str | None,
    provider: str,
    provider_session_id: str,
    session_state: str,
    evidence_source: str,
    confidence: str,
    last_observed_at: str | None = None,
) -> dict[str, Any]:
    """Record read-only observed session metadata without claiming resumability."""
    prov = provider.strip().upper()
    state = session_state.strip().upper()
    if state not in SESSION_STATES:
        state = "UNKNOWN"
    observed = last_observed_at or _now_iso()
    session_key = _stable_id("sess", f"{workspace_id}:{prov}:{provider_session_id}")
    with sqlite3.connect(db_path, timeout=15.0) as conn:
        _ensure_tables(conn)
        conn.execute(
            "INSERT INTO discovered_sessions("
            "session_key, workspace_id, project_id, provider, provider_session_id, "
            "session_state, evidence_source, confidence, last_observed_at"
            ") VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(session_key) DO UPDATE SET "
            "project_id=excluded.project_id, session_state=excluded.session_state, "
            "evidence_source=excluded.evidence_source, confidence=excluded.confidence, "
            "last_observed_at=excluded.last_observed_at",
            (
                session_key,
                workspace_id,
                project_id,
                prov,
                provider_session_id.strip(),
                state,
                evidence_source.strip(),
                confidence.strip(),
                observed,
            ),
        )
        conn.commit()
    return {
        "session_key": session_key,
        "workspace_id": workspace_id,
        "project_id": project_id,
        "provider": prov,
        "provider_session_id": provider_session_id.strip(),
        "session_state": state,
        "evidence_source": evidence_source.strip(),
        "confidence": confidence.strip(),
        "last_observed_at": observed,
    }


def list_proposals(
    db_path: Path | str, *, workspace_id: str, status: str | None = None
) -> list[dict[str, Any]]:
    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_tables(conn)
        if status:
            rows = conn.execute(
                "SELECT * FROM discovery_proposals WHERE workspace_id=? AND status=? ORDER BY display_name",
                (workspace_id, status.strip().upper()),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM discovery_proposals WHERE workspace_id=? ORDER BY display_name",
                (workspace_id,),
            ).fetchall()
    return [
        {
            "proposal_id": r["proposal_id"],
            "workspace_id": r["workspace_id"],
            "project_id": r["project_id"],
            "repo_identity": r["repo_identity"],
            "display_name": r["display_name"],
            "status": r["status"],
            "confidence": r["confidence"],
            "evidence_source": r["evidence_source"],
            "worktrees": json.loads(r["worktrees_json"]),
            "redacted_credentials": bool(r["redacted_credentials"]),
            "conflict_reason": r["conflict_reason"],
            "observed_at": r["observed_at"],
            "decided_by": r["decided_by"],
            "updated_at": r["updated_at"],
        }
        for r in rows
    ]


def decide_proposal(
    db_path: Path | str,
    proposal_id: str,
    *,
    workspace_id: str,
    actor: str,
    action: str,  # CONFIRM | REJECT
) -> dict[str, Any]:
    norm = action.strip().upper()
    if norm not in {"CONFIRM", "REJECT"}:
        raise DiscoveryError("INVALID_ACTION", f"Unsupported action: {action}")
    now_iso = _now_iso()
    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_tables(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT * FROM discovery_proposals WHERE proposal_id=?", (proposal_id,)
        ).fetchone()
        if row is None:
            conn.rollback()
            raise DiscoveryError("PROPOSAL_NOT_FOUND", f"Unknown proposal_id: {proposal_id}")
        if row["workspace_id"] != workspace_id:
            conn.rollback()
            raise DiscoveryError("CROSS_WORKSPACE_DENIED", "Cross-workspace proposal access denied")
        if row["status"] == "CONFLICT_UNLINKED" and norm == "CONFIRM":
            conn.rollback()
            raise DiscoveryError("CONFLICT_UNRESOLVED", "Cannot confirm a conflicting unlinked proposal")

        new_status = "CONFIRMED" if norm == "CONFIRM" else "REJECTED"
        conn.execute(
            "UPDATE discovery_proposals SET status=?, decided_by=?, updated_at=? WHERE proposal_id=?",
            (new_status, actor, now_iso, proposal_id),
        )
        if new_status == "CONFIRMED":
            conn.execute(
                "INSERT INTO confirmed_projects("
                "project_id, workspace_id, repo_identity, display_name, confirmed_by, confirmed_at, evidence_source"
                ") VALUES(?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(workspace_id, repo_identity) DO UPDATE SET "
                "confirmed_by=excluded.confirmed_by, confirmed_at=excluded.confirmed_at",
                (
                    row["project_id"],
                    workspace_id,
                    row["repo_identity"],
                    row["display_name"],
                    actor,
                    now_iso,
                    row["evidence_source"],
                ),
            )
        ev_id = _audit(
            conn,
            workspace_id=workspace_id,
            event_type="discovery.confirmed" if new_status == "CONFIRMED" else "discovery.rejected",
            actor=actor,
            details={"proposal_id": proposal_id, "project_id": row["project_id"], "status": new_status},
            now_iso=now_iso,
        )
        conn.commit()
    return {
        "proposal_id": proposal_id,
        "project_id": row["project_id"],
        "repo_identity": row["repo_identity"],
        "status": new_status,
        "decided_by": actor,
        "event_id": ev_id,
        "updated_at": now_iso,
    }


def list_confirmed_projects(db_path: Path | str, *, workspace_id: str) -> list[dict[str, Any]]:
    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_tables(conn)
        rows = conn.execute(
            "SELECT * FROM confirmed_projects WHERE workspace_id=? ORDER BY display_name",
            (workspace_id,),
        ).fetchall()
        out = []
        for r in rows:
            wt_cnt = conn.execute(
                "SELECT COUNT(*) FROM discovered_worktrees WHERE workspace_id=? AND project_id=?",
                (workspace_id, r["project_id"]),
            ).fetchone()[0]
            sess_cnt = conn.execute(
                "SELECT COUNT(*) FROM discovered_sessions WHERE workspace_id=? AND project_id=?",
                (workspace_id, r["project_id"]),
            ).fetchone()[0]
            out.append({
                "project_id": r["project_id"],
                "workspace_id": r["workspace_id"],
                "repo_identity": r["repo_identity"],
                "display_name": r["display_name"],
                "confirmed_by": r["confirmed_by"],
                "confirmed_at": r["confirmed_at"],
                "evidence_source": r["evidence_source"],
                "worktree_count": wt_cnt,
                "observed_session_count": sess_cnt,
                "status": "CONFIRMED",
            })
    return out


def get_confirmed_project_detail(
    db_path: Path | str, project_id: str, *, workspace_id: str
) -> dict[str, Any]:
    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_tables(conn)
        row = conn.execute(
            "SELECT * FROM confirmed_projects WHERE project_id=?", (project_id,)
        ).fetchone()
        if row is None:
            raise DiscoveryError("PROJECT_NOT_FOUND", f"Unknown project_id: {project_id}")
        if row["workspace_id"] != workspace_id:
            raise DiscoveryError("CROSS_WORKSPACE_DENIED", "Cross-workspace project access denied")
        wts = [
            dict(w)
            for w in conn.execute(
                "SELECT worktree_identity, canonical_path, branch, head_sha, observed_at "
                "FROM discovered_worktrees WHERE workspace_id=? AND project_id=? ORDER BY canonical_path",
                (workspace_id, project_id),
            ).fetchall()
        ]
        sessions = [
            dict(s)
            for s in conn.execute(
                "SELECT provider, provider_session_id, session_state, evidence_source, confidence, last_observed_at "
                "FROM discovered_sessions WHERE workspace_id=? AND project_id=? ORDER BY last_observed_at DESC",
                (workspace_id, project_id),
            ).fetchall()
        ]
    return {
        "project_id": row["project_id"],
        "workspace_id": row["workspace_id"],
        "repo_identity": row["repo_identity"],
        "display_name": row["display_name"],
        "confirmed_by": row["confirmed_by"],
        "confirmed_at": row["confirmed_at"],
        "evidence_source": row["evidence_source"],
        "status": "CONFIRMED",
        "worktrees": wts,
        "observed_sessions": sessions,
    }
