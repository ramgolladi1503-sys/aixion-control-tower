"""Evidence-backed, read-only provider session discovery & association (PK-10D / PK-10E).

Strict guarantees:
- Antigravity: uses documented `agy conversations list` text table; NEVER reads
  Antigravity private stores or chat transcripts; drops `TITLE` column immediately.
- Codex (PK-10E, OPT-IN & DISABLED BY DEFAULT): only when explicitly authorized and
  enabled via `AIXION_CODEX_METADATA_SCAN_ENABLED=true`, reads ONLY line 1
  (`type == "session_meta"`) of regular files inside `~/.codex/sessions` with
  `O_NOFOLLOW`, hardlink/symlink guards, strict byte caps, and a tight field allowlist
  (`id`/`session_id`, `cwd`, `timestamp`, `cli_version`). Immediately discards
  `base_instructions` and every other field. NEVER reads line 2+, prompts, responses,
  tool payloads, reasoning, credentials, or other `~/.codex` directories.
- NEVER invokes `--resume`, `--conversation`, `codex exec`, or any mutating provider command.
- Separates session association (`ASSOCIATED_VERIFIED | AMBIGUOUS | UNASSOCIATED | UNAVAILABLE`)
  from session liveness (`DISCOVERED` — never infers `RUNNING`, `CONNECTED`, or
  `RESUMABLE_VERIFIED` from historical metadata files or timestamps).
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import stat
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .project_discovery import _ensure_tables, record_observed_session

ASSOCIATION_LEVELS = frozenset({
    "ASSOCIATED_VERIFIED",
    "UNASSOCIATED",
    "AMBIGUOUS",
    "UNAVAILABLE",
})

DEFAULT_ALLOWLISTED_ROOTS = (
    "/Users/madhuram/AixionLab",
    "/Users/madhuram/Documents/ACT",
    "/Volumes/TradeBot",
)

CODEX_MAX_META_LINE_BYTES = 262_144  # 256 KiB cap for line 1 only
CODEX_MAX_FILES = 2_000
CODEX_MAX_SECONDS = 30.0

_UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I
)
_MODIFIED_RE = re.compile(r"^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}$")
_SAFE_SESSION_ID_RE = re.compile(r"^[A-Za-z0-9._:-]{6,128}$")
_SAFE_VERSION_RE = re.compile(r"^[0-9A-Za-z._-]{1,32}$")
_SAFE_ISO_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$")


def codex_metadata_scan_enabled() -> bool:
    return os.getenv("AIXION_CODEX_METADATA_SCAN_ENABLED", "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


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


def codex_provider_capability(*, opt_in_enabled: bool | None = None) -> dict[str, Any]:
    enabled = codex_metadata_scan_enabled() if opt_in_enabled is None else opt_in_enabled
    if enabled:
        return {
            "provider": "CODEX",
            "provider_version": "0.167.0",
            "association_status": "OPT_IN_METADATA_ONLY",
            "source_mechanism": "codex_session_meta_line1_readonly",
            "reason": (
                "Explicit opt-in enabled: reads line 1 (type=session_meta) of regular files "
                "under ~/.codex/sessions solely for opaque session_id, canonical cwd, and "
                "timestamp. Zero transcript lines, prompts, or base_instructions retained."
            ),
        }
    return {
        "provider": "CODEX",
        "provider_version": "0.167.0",
        "association_status": "UNAVAILABLE",
        "source_mechanism": "none_documented",
        "reason": (
            "codex-cli 0.167.0 exposes no documented non-interactive session-list API; "
            "opt-in ~/.codex/sessions metadata scan is disabled by default."
        ),
    }


def _is_within_dir(candidate_real: str, root_real: str) -> bool:
    try:
        return os.path.commonpath([candidate_real, root_real]) == root_real
    except ValueError:
        return False


def extract_codex_session_meta_from_file(
    path: Path | str,
    *,
    authorized_root_real: str,
    max_line_bytes: int = CODEX_MAX_META_LINE_BYTES,
) -> dict[str, Any]:
    """Read ONLY line 1 (`type == "session_meta"`) of a Codex JSONL session file.

    Returns `{ok, outcome, ...}` containing strictly allowlisted metadata fields
    (`provider_session_id`, `cwd`, `timestamp`, `cli_version`). Never returns raw
    lines, excerpts, `base_instructions`, or any transcript content.
    """
    p_str = str(path)
    try:
        st_l = os.lstat(p_str)
    except PermissionError:
        return {"ok": False, "outcome": "PERMISSION_DENIED"}
    except OSError:
        return {"ok": False, "outcome": "STAT_ERROR"}

    if stat.S_ISLNK(st_l.st_mode):
        return {"ok": False, "outcome": "SYMLINK_SKIPPED"}
    if not stat.S_ISREG(st_l.st_mode):
        return {"ok": False, "outcome": "NON_REGULAR_SKIPPED"}
    if st_l.st_nlink > 1:
        return {"ok": False, "outcome": "HARDLINK_SKIPPED"}

    real_path = os.path.realpath(p_str)
    if not _is_within_dir(real_path, authorized_root_real):
        return {"ok": False, "outcome": "SYMLINK_ESCAPE_SKIPPED"}

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    fd: int | None = None
    try:
        fd = os.open(p_str, flags)
        st_open = os.fstat(fd)
        if not stat.S_ISREG(st_open.st_mode):
            return {"ok": False, "outcome": "NON_REGULAR_SKIPPED"}
        if st_open.st_nlink > 1:
            return {"ok": False, "outcome": "HARDLINK_SKIPPED"}
        if st_open.st_dev != st_l.st_dev or st_open.st_ino != st_l.st_ino:
            return {"ok": False, "outcome": "CHANGED_DURING_READ"}

        # Bounded read of line 1 ONLY (never reads line 2+)
        chunks: list[bytes] = []
        total = 0
        found_nl = False
        while total <= max_line_bytes:
            want = min(65536, max_line_bytes + 1 - total)
            buf = os.read(fd, want)
            if not buf:
                break
            nl_idx = buf.find(b"\n")
            if nl_idx != -1:
                chunks.append(buf[:nl_idx])
                total += nl_idx
                found_nl = True
                break
            chunks.append(buf)
            total += len(buf)

        st_after = os.fstat(fd)
        if st_after.st_size != st_open.st_size or st_after.st_mtime_ns != st_open.st_mtime_ns:
            return {"ok": False, "outcome": "CHANGED_DURING_READ"}
        if total > max_line_bytes or (not found_nl and st_open.st_size > max_line_bytes):
            return {"ok": False, "outcome": "OVERSIZED_HEADER"}
        raw_line = b"".join(chunks)
    except PermissionError:
        return {"ok": False, "outcome": "PERMISSION_DENIED"}
    except OSError:
        return {"ok": False, "outcome": "READ_ERROR"}
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass

    if not raw_line:
        return {"ok": False, "outcome": "EMPTY_FILE"}

    try:
        obj = json.loads(raw_line.decode("utf-8", errors="strict"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {"ok": False, "outcome": "MALFORMED_JSON"}
    finally:
        raw_line = b""

    if not isinstance(obj, dict) or obj.get("type") != "session_meta":
        return {"ok": False, "outcome": "NO_SESSION_META_HEADER"}

    payload = obj.get("payload")
    if not isinstance(payload, dict):
        return {"ok": False, "outcome": "MALFORMED_META_PAYLOAD"}

    # Strict field allowlist — discard base_instructions and all other keys immediately
    raw_sid = payload.get("id") or payload.get("session_id")
    raw_cwd = payload.get("cwd")
    raw_ts = payload.get("timestamp") or obj.get("timestamp")
    raw_ver = payload.get("cli_version")
    obj.clear()
    payload.clear()

    if not isinstance(raw_sid, str) or not _SAFE_SESSION_ID_RE.match(raw_sid.strip()):
        return {"ok": False, "outcome": "MISSING_SESSION_ID"}
    if not isinstance(raw_cwd, str) or not raw_cwd.strip() or "\x00" in raw_cwd or len(raw_cwd) > 4096:
        return {"ok": False, "outcome": "NO_CWD"}

    ts = raw_ts.strip() if isinstance(raw_ts, str) and _SAFE_ISO_TS_RE.match(raw_ts.strip()) else _now_iso()
    cli_version = raw_ver.strip() if isinstance(raw_ver, str) and _SAFE_VERSION_RE.match(raw_ver.strip()) else "0.167.0"

    return {
        "ok": True,
        "outcome": "PARSED",
        "provider_session_id": raw_sid.strip(),
        "cwd": raw_cwd.strip(),
        "timestamp": ts,
        "cli_version": cli_version,
    }


def match_cwd_to_confirmed_worktree(
    *,
    cwd: str,
    confirmed_worktrees: list[dict[str, str]],
    allowlisted_roots: list[str],
) -> dict[str, Any]:
    """Match a canonical `cwd` to a confirmed project's allowlisted worktree.

    Uses `os.path.realpath` containment with strict directory-boundary checks.
    Prefers exact match, then unambiguous most-specific containing worktree.
    Returns `display_rel_path` (project-relative), never an absolute local path.
    """
    if not cwd or not cwd.strip():
        return {
            "association_status": "UNASSOCIATED",
            "project_id": None,
            "confidence": "UNASSOCIATED_NO_CWD",
            "display_rel_path": None,
        }

    cand_real = os.path.realpath(cwd.strip())
    if not any(_is_within_dir(cand_real, os.path.realpath(r)) for r in allowlisted_roots):
        return {
            "association_status": "UNASSOCIATED",
            "project_id": None,
            "confidence": "UNASSOCIATED_OUTSIDE_ALLOWLIST",
            "display_rel_path": None,
        }

    matches: list[tuple[int, str, str, str]] = []
    for wt in confirmed_worktrees:
        wt_path = wt.get("canonical_path") or ""
        proj_id = wt.get("project_id") or ""
        if not wt_path or not proj_id:
            continue
        wt_real = os.path.realpath(wt_path)
        if not any(_is_within_dir(wt_real, os.path.realpath(r)) for r in allowlisted_roots):
            continue
        if _is_within_dir(cand_real, wt_real):
            rel = os.path.relpath(cand_real, wt_real)
            wt_name = os.path.basename(wt_real.rstrip(os.sep)) or "worktree"
            disp = wt_name if rel == "." else f"{wt_name}/{rel}"
            matches.append((len(wt_real), proj_id, wt_real, disp))

    if not matches:
        return {
            "association_status": "UNASSOCIATED",
            "project_id": None,
            "confidence": "UNASSOCIATED_NO_WORKTREE_MATCH",
            "display_rel_path": None,
        }

    max_len = max(m[0] for m in matches)
    top = [m for m in matches if m[0] == max_len]
    proj_ids = {m[1] for m in top}
    if len(proj_ids) > 1:
        return {
            "association_status": "AMBIGUOUS",
            "project_id": None,
            "confidence": "AMBIGUOUS_MULTIPLE_WORKTREES",
            "display_rel_path": None,
        }

    _, chosen_proj, chosen_wt, chosen_disp = top[0]
    exact = cand_real == chosen_wt
    return {
        "association_status": "ASSOCIATED_VERIFIED",
        "project_id": chosen_proj,
        "confidence": "EXACT_CANONICAL_WORKTREE" if exact else "CONTAINING_CANONICAL_WORKTREE",
        "display_rel_path": chosen_disp,
    }


def _load_confirmed_worktrees(db_path: Path | str, *, workspace_id: str) -> list[dict[str, str]]:
    with sqlite3.connect(db_path, timeout=15.0) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_tables(conn)
        rows = conn.execute(
            "SELECT dw.project_id, dw.canonical_path "
            "FROM discovered_worktrees dw "
            "JOIN confirmed_projects cp "
            "  ON cp.workspace_id = dw.workspace_id AND cp.project_id = dw.project_id "
            "WHERE dw.workspace_id = ?",
            (workspace_id,),
        ).fetchall()
    return [{"project_id": r["project_id"], "canonical_path": r["canonical_path"]} for r in rows]


def scan_codex_sessions_metadata(
    *,
    db_path: Path | str,
    workspace_id: str,
    codex_sessions_dir: Path | str | None = None,
    allowlisted_roots: list[str] | None = None,
    max_files: int = CODEX_MAX_FILES,
    max_seconds: float = CODEX_MAX_SECONDS,
    max_line_bytes: int = CODEX_MAX_META_LINE_BYTES,
) -> dict[str, Any]:
    """Bounded, read-only metadata scan of `~/.codex/sessions`.

    Reads ONLY line 1 (`type == "session_meta"`) of regular files. Persists opaque
    session ID, association status, `DISCOVERED` state, and timestamp — never raw
    paths, prompts, transcripts, or `base_instructions`.
    """
    sessions_root = Path(codex_sessions_dir) if codex_sessions_dir is not None else Path.home() / ".codex" / "sessions"
    roots = list(allowlisted_roots) if allowlisted_roots is not None else list(DEFAULT_ALLOWLISTED_ROOTS)

    outcomes: dict[str, int] = {}
    by_project: dict[str, int] = {}
    candidates = 0
    parsed = 0
    associated = 0
    unassociated = 0
    ambiguous = 0
    blocked = 0

    def _bump(code: str) -> None:
        outcomes[code] = outcomes.get(code, 0) + 1

    if not sessions_root.exists() or not sessions_root.is_dir():
        _bump("SESSIONS_DIR_UNAVAILABLE")
        return {
            "provider": "CODEX",
            "provider_version": "0.167.0",
            "source_mechanism": "codex_session_meta_line1_readonly",
            "association_status": "UNAVAILABLE",
            "candidates": 0,
            "parsed": 0,
            "associated_verified_count": 0,
            "unassociated_count": 0,
            "ambiguous_count": 0,
            "blocked_count": 0,
            "outcomes": outcomes,
            "by_project": by_project,
        }

    root_real = os.path.realpath(sessions_root)
    confirmed_wts = _load_confirmed_worktrees(db_path, workspace_id=workspace_id)
    deadline = time.monotonic() + max(1.0, float(max_seconds))

    for dirpath, dirnames, filenames in os.walk(root_real, followlinks=False):
        if time.monotonic() >= deadline or candidates >= max_files:
            _bump("SCAN_LIMIT_REACHED")
            break
        dirnames.sort()
        for d in list(dirnames):
            dp = os.path.join(dirpath, d)
            if os.path.islink(dp):
                dirnames.remove(d)
                candidates += 1
                blocked += 1
                _bump("SYMLINK_DIR_SKIPPED")

        for fn in sorted(filenames):
            if time.monotonic() >= deadline or candidates >= max_files:
                _bump("SCAN_LIMIT_REACHED")
                break
            if not fn.endswith(".jsonl"):
                continue
            candidates += 1
            meta = extract_codex_session_meta_from_file(
                os.path.join(dirpath, fn),
                authorized_root_real=root_real,
                max_line_bytes=max_line_bytes,
            )
            if not meta.get("ok"):
                blocked += 1
                _bump(str(meta.get("outcome", "UNKNOWN_ERROR")))
                continue

            parsed += 1
            _bump("PARSED")
            match = match_cwd_to_confirmed_worktree(
                cwd=meta["cwd"],
                confirmed_worktrees=confirmed_wts,
                allowlisted_roots=roots,
            )
            status = match["association_status"]
            proj_id = match["project_id"]
            if status == "ASSOCIATED_VERIFIED" and proj_id:
                associated += 1
                by_project[proj_id] = by_project.get(proj_id, 0) + 1
            elif status == "AMBIGUOUS":
                ambiguous += 1
            else:
                unassociated += 1

            record_observed_session(
                db_path=db_path,
                workspace_id=workspace_id,
                project_id=proj_id if status == "ASSOCIATED_VERIFIED" else None,
                provider="CODEX",
                provider_session_id=meta["provider_session_id"],
                session_state="DISCOVERED",
                evidence_source="codex_session_meta_cwd",
                confidence=match["confidence"],
                last_observed_at=meta["timestamp"],
            )

    summary_status = "ASSOCIATED_VERIFIED" if associated > 0 else ("UNASSOCIATED" if parsed > 0 else "BLOCKED")
    return {
        "provider": "CODEX",
        "provider_version": "0.167.0",
        "source_mechanism": "codex_session_meta_line1_readonly",
        "association_status": summary_status,
        "candidates": candidates,
        "parsed": parsed,
        "associated_verified_count": associated,
        "unassociated_count": unassociated,
        "ambiguous_count": ambiguous,
        "blocked_count": blocked,
        "outcomes": outcomes,
        "by_project": by_project,
        "note": "Only line 1 (type=session_meta) read; zero prompts, transcripts, or absolute cwd persisted.",
    }


def refresh_provider_sessions_readonly(
    *,
    db_path: Path | str,
    workspace_id: str,
    agy_binary: str = "/Users/madhuram/.local/bin/agy",
    limit: int = 0,
    timeout_seconds: float = 15.0,
    include_codex_metadata: bool = False,
    codex_sessions_dir: Path | str | None = None,
    allowlisted_roots: list[str] | None = None,
) -> dict[str, Any]:
    """Read-only refresh using documented `agy conversations list` and optional opt-in Codex metadata."""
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

    codex_enabled = bool(include_codex_metadata) and codex_metadata_scan_enabled()
    codex_summary: dict[str, Any]
    unavailable_providers: list[str] = []
    if agy_status == "UNAVAILABLE":
        unavailable_providers.append("ANTIGRAVITY")

    if codex_enabled:
        codex_summary = scan_codex_sessions_metadata(
            db_path=db_path,
            workspace_id=workspace_id,
            codex_sessions_dir=codex_sessions_dir,
            allowlisted_roots=allowlisted_roots,
        )
        if codex_summary["association_status"] == "UNAVAILABLE":
            unavailable_providers.append("CODEX")
    else:
        codex_summary = codex_provider_capability(opt_in_enabled=False)
        unavailable_providers.append("CODEX")

    return {
        "workspace_id": workspace_id,
        "observed_at": observed_at,
        "associated_verified_count": int(codex_summary.get("associated_verified_count", 0)),
        "unassociated_count": len(agy_observations) + int(codex_summary.get("unassociated_count", 0)),
        "ambiguous_count": int(codex_summary.get("ambiguous_count", 0)),
        "blocked_count": int(codex_summary.get("blocked_count", 0)),
        "unavailable_providers": unavailable_providers,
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
            codex_summary,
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
