"""Evidence-backed, read-only provider session discovery & association (PK-10D).

Strict guarantees:
- NEVER reads `~/.codex`, `~/.agents`, Antigravity private stores, or chat transcripts.
- NEVER stores prompt text or conversation titles (drops `TITLE` column immediately).
- NEVER invokes `--resume`, `--conversation`, or any mutating provider command.
- Separates session association (`ASSOCIATED_VERIFIED | AMBIGUOUS | UNASSOCIATED | UNAVAILABLE`)
  from session liveness (`HISTORICAL_OR_OBSERVED | UNKNOWN` — never infers `RUNNING` or
  `RESUMABLE_VERIFIED` from timestamps or titles).
"""

from __future__ import annotations

import os
import re
import sqlite3
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .project_discovery import _ensure_tables, _stable_id, record_observed_session

ASSOCIATION_LEVELS = frozenset({
    "ASSOCIATED_VERIFIED",
    "UNASSOCIATED",
    "AMBIGUOUS",
    "UNAVAILABLE",
})

_UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I
)
_MODIFIED_RE = re.compile(r"^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}$")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_agy_conversations_table(raw_stdout: str) -> tuple[list[dict[str, Any]], int]:
    """Parse `agy conversations list` text output strictly, DROPPING the TITLE column.

    Returns `(observations, malformed_line_count)`.
    Only extracts: opaque UUID `id`, `modified_raw`, and `provider_status`.
    Never stores prompts, titles, or file sizes as secrets.
    """
    observations: list[dict[str, Any]] = []
    malformed = 0

    for line in raw_stdout.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if (
            stripped.startswith("Saved conversations:")
            or stripped.startswith("ID ")
            or stripped.startswith("ID\t")
            or stripped.startswith("---")
            or stripped.startswith("(")
        ):
            continue

        cols = re.split(r"\s{2,}", stripped)
        if len(cols) < 4:
            malformed += 1
            continue

        conv_id = cols[0].strip()
        modified = cols[2].strip()
        provider_status = cols[3].strip().lower()

        if not _UUID_RE.match(conv_id) or not _MODIFIED_RE.match(modified):
            malformed += 1
            continue

        # Explicitly drop cols[4] (TITLE) — never persist prompt text!
        observations.append({
            "provider": "ANTIGRAVITY",
            "provider_version": "1.6.3",
            "provider_session_id": conv_id.lower(),
            "last_activity_at": modified.replace(" ", "T") + ":00Z",
            "provider_raw_status": provider_status,
            # Historical/idle listing never proves RUNNING or RESUMABLE_VERIFIED
            "session_state": "DISCOVERED",
            "association_status": "UNASSOCIATED",
            "evidence_source": "agy_conversations_list",
            "evidence_reason": "agy conversations list emits no canonical workspace path; TITLE column dropped.",
            "confidence": "UNASSOCIATED_NO_WORKSPACE_PATH",
        })

    return observations, malformed


def classify_session_association(
    *,
    provider_workspace_path: str | None,
    confirmed_worktrees: list[dict[str, str]],
    allowlisted_roots: list[str],
    title_only_hint: str | None = None,
) -> dict[str, Any]:
    """Conservatively classify workspace association.

    Only returns `ASSOCIATED_VERIFIED` when the provider supplies a canonical
    workspace path inside allowlisted roots matching exactly one confirmed worktree.
    Title-only hints are NEVER sufficient for verified association.
    """
    if not provider_workspace_path or not provider_workspace_path.strip():
        if title_only_hint:
            return {
                "association_status": "AMBIGUOUS",
                "project_id": None,
                "reason": "Title-only text hint is insufficient for verified workspace association.",
            }
        return {
            "association_status": "UNASSOCIATED",
            "project_id": None,
            "reason": "Provider did not supply a canonical workspace path.",
        }

    cand_real = os.path.realpath(provider_workspace_path.strip())
    in_allowlist = False
    for root in allowlisted_roots:
        root_real = os.path.realpath(root)
        try:
            if os.path.commonpath([cand_real, root_real]) == root_real:
                in_allowlist = True
                break
        except ValueError:
            continue
    if not in_allowlist:
        return {
            "association_status": "UNASSOCIATED",
            "project_id": None,
            "reason": "Workspace path is outside allowlisted discovery roots (symlink/boundary guard).",
        }

    matches = {
        wt["project_id"]
        for wt in confirmed_worktrees
        if os.path.realpath(wt["canonical_path"]) == cand_real
    }
    if len(matches) == 1:
        return {
            "association_status": "ASSOCIATED_VERIFIED",
            "project_id": next(iter(matches)),
            "reason": "Provider-supplied canonical workspace path matches confirmed worktree.",
        }
    if len(matches) > 1:
        return {
            "association_status": "AMBIGUOUS",
            "project_id": None,
            "reason": "Multiple confirmed projects matched canonical workspace path.",
        }
    return {
        "association_status": "UNASSOCIATED",
        "project_id": None,
        "reason": "Canonical workspace path does not match any confirmed project worktree.",
    }


def codex_provider_capability() -> dict[str, Any]:
    return {
        "provider": "CODEX",
        "provider_version": "0.167.0",
        "association_status": "UNAVAILABLE",
        "source_mechanism": "none_documented",
        "reason": (
            "codex-cli 0.167.0 exposes no documented non-interactive session-list API; "
            "~/.codex is not accessed without separate explicit owner authorization."
        ),
    }


def refresh_provider_sessions_readonly(
    *,
    db_path: Path | str,
    workspace_id: str,
    agy_binary: str = "/Users/madhuram/.local/bin/agy",
    limit: int = 0,
    timeout_seconds: float = 15.0,
) -> dict[str, Any]:
    """Read-only refresh using documented `agy conversations list` (never resumes or reads private stores)."""
    observed_at = _now_iso()
    agy_observations: list[dict[str, Any]] = []
    malformed = 0
    agy_status = "UNAVAILABLE"
    agy_rc: int | None = None

    try:
        proc = subprocess.run(
            [agy_binary, "conversations", "list", "--limit", str(max(0, int(limit))), "--sort", "age"],
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
        agy_rc = proc.returncode
        if proc.returncode == 0:
            agy_observations, malformed = parse_agy_conversations_table(proc.stdout)
            agy_status = "UNASSOCIATED" if agy_observations else "EMPTY"
    except (OSError, subprocess.SubprocessError):
        agy_status = "UNAVAILABLE"

    # Persist idempotently in existing discovered_sessions table (project_id=None for UNASSOCIATED)
    for obs in agy_observations:
        record_observed_session(
            db_path=db_path,
            workspace_id=workspace_id,
            project_id=None,
            provider=obs["provider"],
            provider_session_id=obs["provider_session_id"],
            session_state=obs["session_state"],
            evidence_source=obs["evidence_source"],
            confidence=obs["confidence"],
            last_observed_at=obs["last_activity_at"],
        )

    return {
        "workspace_id": workspace_id,
        "observed_at": observed_at,
        "associated_verified_count": 0,
        "unassociated_count": len(agy_observations),
        "ambiguous_count": 0,
        "unavailable_providers": ["CODEX"] + (["ANTIGRAVITY"] if agy_status == "UNAVAILABLE" else []),
        "malformed_lines_skipped": malformed,
        "providers": [
            {
                "provider": "ANTIGRAVITY",
                "provider_version": "1.6.3",
                "source_mechanism": "agy conversations list --sort age",
                "exit_code": agy_rc,
                "association_status": agy_status,
                "observed_count": len(agy_observations),
                "note": "TITLE column dropped; no canonical workspace path provided by CLI.",
            },
            codex_provider_capability(),
        ],
    }


def list_workspace_sessions(db_path: Path | str, *, workspace_id: str) -> dict[str, Any]:
    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_tables(conn)
        rows = conn.execute(
            "SELECT provider, provider_session_id, project_id, session_state, "
            "evidence_source, confidence, last_observed_at "
            "FROM discovered_sessions WHERE workspace_id=? ORDER BY last_observed_at DESC",
            (workspace_id,),
        ).fetchall()

    items = [
        {
            "provider": r["provider"],
            "provider_session_id_prefix": str(r["provider_session_id"])[:8],
            "project_id": r["project_id"],
            "association_status": "ASSOCIATED_VERIFIED" if r["project_id"] else "UNASSOCIATED",
            "session_state": r["session_state"],
            "evidence_source": r["evidence_source"],
            "confidence": r["confidence"],
            "last_observed_at": r["last_observed_at"],
        }
        for r in rows
    ]
    return {
        "workspace_id": workspace_id,
        "total": len(items),
        "associated_verified_count": sum(1 for i in items if i["association_status"] == "ASSOCIATED_VERIFIED"),
        "unassociated_count": sum(1 for i in items if i["association_status"] == "UNASSOCIATED"),
        "providers": [
            {
                "provider": "ANTIGRAVITY",
                "provider_version": "1.6.3",
                "capability": "READ_ONLY_LIST_NO_WORKSPACE_PATH",
            },
            codex_provider_capability(),
        ],
        "sessions": items,
    }
