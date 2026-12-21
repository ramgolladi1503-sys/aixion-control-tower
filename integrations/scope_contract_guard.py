"""Shared, zero-dependency fail-closed ScopeContract pre-tool guard for Poket hooks.

Enforces frozen ScopeContract identity, allowed/forbidden/exact paths, traversal and
symlink containment, deterministic dangerous shell commands, and terminal task state
before a hook creates an approval request or returns allow/auto_approve.

Limitations (honest boundary):
- Does NOT prevent arbitrary indirect file mutations performed inside an otherwise
  allowed shell script (requires OS/container filesystem sandboxing).
- Does NOT prevent execution if a worker bypasses the host hook configuration entirely.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import posixpath
import re
import unicodedata
from typing import Any
from urllib.parse import unquote

_UNANCHORED_WILDCARDS = frozenset({"*", "**", "**/*", "."})
_TERMINAL_TASK_STATES = frozenset({
    "DONE",
    "CANCELLED",
    "READY_FOR_PR",
    "DENIED",
    "EXPIRED",
    "FAILED",
})
_PATH_ARG_KEYS = frozenset({
    "path",
    "file_path",
    "filepath",
    "targetfile",
    "target_file",
    "absolutepath",
    "absolute_path",
    "source",
    "destination",
    "dest",
    "src",
    "old_path",
    "new_path",
    "filename",
})
_SHELL_TOOL_NAMES = frozenset({
    "run_command",
    "shell",
    "bash",
    "sh",
    "exec",
    "exec_command",
    "terminal",
    "local_shell",
})
_MUTATING_TOOL_HINTS = (
    "write",
    "edit",
    "replace",
    "delete",
    "remove",
    "unlink",
    "move",
    "rename",
    "mkdir",
    "patch",
    "create",
)
_DANGEROUS_SHELL_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\bgit\s+push\b.*\b(main|master)\b", "DIRECT_MAIN_OR_MASTER_PUSH"),
    (r"\bgit\s+push\b.*(--force|-f)\b", "FORCE_PUSH_DENIED"),
    (r"\bgit\s+reset\s+--hard\b", "HARD_RESET_DENIED"),
    (r"\bgit\s+merge\b", "AUTONOMOUS_MERGE_DENIED"),
    (r"\brm\s+-rf\s+(/|~|\$home|\.)(\s|$)", "DESTRUCTIVE_RM_DENIED"),
)


@dataclass(frozen=True)
class ScopeGuardResult:
    allowed: bool
    governed: bool
    code: str
    reason: str
    contract_sha256: str | None = None


def _canonical_sha256(data: Any) -> str:
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True, default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def compute_scope_contract_hash(contract: dict[str, Any]) -> str:
    """Matches aixion-agent-os/supervisor/scope_harness.py:ScopeContract.compute_hash()."""
    repo_root = str(contract.get("repo_root") or "")
    core = {
        "contract_id": contract.get("contract_id"),
        "parent_contract_id": contract.get("parent_contract_id"),
        "project_name": contract.get("project_name"),
        "repo_root": str(Path(repo_root).resolve()) if repo_root else "",
        "active_gate": contract.get("active_gate"),
        "phase": contract.get("phase"),
        "mode": contract.get("mode", "SCOPED_DOCS_WRITE"),
        "allowed_phase_transitions": sorted(contract.get("allowed_phase_transitions") or []),
        "exact_files": sorted(contract.get("exact_files") or []),
        "allow_extra_files": bool(contract.get("allow_extra_files", False)),
        "allow_evidence_exemption": bool(contract.get("allow_evidence_exemption", False)),
        "allowed_paths": sorted(contract.get("allowed_paths") or []),
        "forbidden_paths": sorted(contract.get("forbidden_paths") or []),
        "exclusions": list(contract.get("exclusions") or []),
        "depth_limits": dict(contract.get("depth_limits") or {}),
        "budget": dict(contract.get("budget") or {}),
        "acceptance_criteria": list(contract.get("acceptance_criteria") or []),
        "stop_conditions": sorted(
            contract.get("stop_conditions") or ["STOP_ALL_DELIVERABLES_WRITTEN"]
        ),
    }
    return _canonical_sha256(core)


def _normalize_path(raw_path: str, repo_root: Path | None) -> str:
    decoded = str(raw_path or "")
    for _ in range(2):
        nxt = unquote(decoded)
        if nxt == decoded:
            break
        decoded = nxt
    decoded = unicodedata.normalize("NFKC", decoded).replace("\\", "/")
    if "\x00" in decoded:
        return "../__null_byte_escape__"
    if repo_root is not None:
        root_resolved = repo_root.resolve()
        candidate = Path(decoded)
        if candidate.is_absolute():
            try:
                rel = candidate.resolve().relative_to(root_resolved).as_posix()
                return posixpath.normpath(rel)
            except ValueError:
                return "../__outside_repo_root__"
        norm = posixpath.normpath(decoded)
        if norm.startswith("./"):
            norm = norm[2:]
        if norm in {"", ".", ".."} or norm.startswith("../"):
            return norm
        full = root_resolved / norm
        if full.is_symlink() or full.exists():
            try:
                return full.resolve().relative_to(root_resolved).as_posix()
            except ValueError:
                return f"../__symlink_escape__/{full.name}"
        return norm
    norm = posixpath.normpath(decoded)
    return norm[2:] if norm.startswith("./") else norm


def _split_glob(pattern: str) -> tuple[str, str | None, bool]:
    raw = (pattern or "").strip().replace("\\", "/")
    if not raw or raw.startswith("/") or "\x00" in raw:
        return "", None, False
    if raw in _UNANCHORED_WILDCARDS or ".." in raw.split("/"):
        return "", None, False
    if raw.endswith("/**"):
        base = posixpath.normpath(raw[:-3]).lstrip("./").rstrip("/")
        if not base or base in _UNANCHORED_WILDCARDS or "*" in base:
            return "", None, False
        return base + "/", None, True
    if raw.endswith("/"):
        base = posixpath.normpath(raw.rstrip("/")).lstrip("./").rstrip("/")
        if not base or base in _UNANCHORED_WILDCARDS or "*" in base:
            return "", None, False
        return base + "/", None, True
    if "/*." in raw:
        base, ext = raw.rsplit("/*.", 1)
        base = posixpath.normpath(base).lstrip("./").rstrip("/")
        if not base or "*" in base or not ext or "*" in ext or "/" in ext:
            return "", None, False
        return base + "/", "." + ext.lower(), True
    if "*" in raw or "?" in raw:
        return "", None, False
    return posixpath.normpath(raw).lstrip("./"), None, True


def _matches_pattern(norm_path: str, pattern: str) -> bool:
    if norm_path in {"", ".", ".."} or norm_path.startswith("../") or norm_path.startswith("/"):
        return False
    pat = (pattern or "").strip()
    if pat.endswith("*") and "/" not in pat and "*" not in pat[:-1]:
        return posixpath.basename(norm_path).startswith(pat[:-1])
    prefix, ext, valid = _split_glob(pat)
    if not valid:
        return False
    if prefix.endswith("/"):
        dir_no_slash = prefix[:-1]
        in_dir = norm_path == dir_no_slash or norm_path.startswith(prefix)
        if not in_dir:
            return False
        return norm_path.lower().endswith(ext) if ext is not None else True
    return norm_path == prefix


def _extract_paths(args: Any) -> list[str]:
    found: list[str] = []
    if isinstance(args, dict):
        for key, value in args.items():
            low = str(key).lower()
            if low in _PATH_ARG_KEYS and isinstance(value, str) and value.strip():
                found.append(value.strip())
            elif isinstance(value, (dict, list)):
                found.extend(_extract_paths(value))
    elif isinstance(args, list):
        for item in args:
            found.extend(_extract_paths(item))
    return found


def _extract_command_text(tool_name: str, args: Any) -> str | None:
    low_tool = tool_name.strip().lower()
    if low_tool in _SHELL_TOOL_NAMES:
        if isinstance(args, str):
            return args
        if isinstance(args, dict):
            for key in ("command", "commandline", "cmd", "script"):
                for k, v in args.items():
                    if str(k).lower() == key:
                        if isinstance(v, list):
                            return " ".join(str(part) for part in v)
                        if isinstance(v, str):
                            return v
    return None


def _is_mutating_tool(tool_name: str, paths: list[str]) -> bool:
    low_tool = tool_name.strip().lower()
    if any(hint in low_tool for hint in _MUTATING_TOOL_HINTS):
        return True
    return bool(paths) and low_tool not in {"view_file", "read_file", "list_dir", "grep_search", "find_by_name"}


def _env_bool(env: dict[str, str], key: str) -> bool:
    return str(env.get(key, "")).strip().lower() in {"1", "true", "yes", "on"}


def check_scope_contract(
    *,
    tool_name: str,
    tool_args: Any,
    config: dict[str, Any] | None = None,
    environ: dict[str, str] | None = None,
) -> ScopeGuardResult:
    """Verify tool call against a trusted config/env-pinned frozen ScopeContract.

    Never reads a ScopeContract embedded inside tool_args.
    Returns ScopeGuardResult(allowed=False, ...) on any missing, invalid, or violating condition.
    """
    cfg = config or {}
    env = {} if environ is None else environ

    contract_path = str(
        cfg.get("scope_contract_path") or env.get("AIXION_SCOPE_CONTRACT_PATH") or ""
    ).strip()
    expected_sha = str(
        cfg.get("scope_contract_sha256") or env.get("AIXION_SCOPE_CONTRACT_SHA256") or ""
    ).strip().lower()
    explicitly_governed = bool(cfg.get("scope_governed")) or _env_bool(env, "AIXION_SCOPE_GOVERNED")
    task_state = str(cfg.get("task_state") or env.get("AIXION_TASK_STATE") or "").strip().upper()

    governed = explicitly_governed or bool(contract_path) or bool(expected_sha)
    if not governed:
        if task_state in _TERMINAL_TASK_STATES:
            return ScopeGuardResult(
                allowed=False,
                governed=False,
                code="TASK_STATE_TERMINAL",
                reason=f"Task state is terminal ({task_state}); tool action denied.",
            )
        return ScopeGuardResult(
            allowed=True,
            governed=False,
            code="LEGACY_UNSCOPED",
            reason="No ScopeContract configured (explicit legacy/unscoped mode).",
        )

    if task_state in _TERMINAL_TASK_STATES:
        return ScopeGuardResult(
            allowed=False,
            governed=True,
            code="TASK_STATE_TERMINAL",
            reason=f"Task state is terminal ({task_state}); governed tool action denied.",
            contract_sha256=expected_sha or None,
        )

    if not contract_path or not expected_sha:
        return ScopeGuardResult(
            allowed=False,
            governed=True,
            code="MISSING_SCOPE_CONTRACT",
            reason="Scope-governed task requires both pinned scope_contract_path and scope_contract_sha256.",
        )

    path_obj = Path(contract_path)
    if not path_obj.is_file() or path_obj.is_symlink():
        return ScopeGuardResult(
            allowed=False,
            governed=True,
            code="CONTRACT_UNAVAILABLE",
            reason="Pinned ScopeContract file is missing or is a symlink; failing closed.",
        )

    try:
        raw = json.loads(path_obj.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return ScopeGuardResult(
            allowed=False,
            governed=True,
            code="CONTRACT_UNREADABLE",
            reason="Pinned ScopeContract could not be parsed; failing closed.",
        )

    if not isinstance(raw, dict):
        return ScopeGuardResult(
            allowed=False,
            governed=True,
            code="CONTRACT_MALFORMED",
            reason="Pinned ScopeContract is not a JSON object; failing closed.",
        )

    stored_sha = str(raw.get("contract_sha256") or "").strip().lower()
    recomputed_sha = compute_scope_contract_hash(raw)
    if not stored_sha or stored_sha != recomputed_sha or recomputed_sha != expected_sha:
        return ScopeGuardResult(
            allowed=False,
            governed=True,
            code="CONTRACT_HASH_MISMATCH",
            reason="ScopeContract SHA-256 mismatch or substitution detected; failing closed.",
            contract_sha256=expected_sha,
        )

    cfg_project = str(cfg.get("project_id") or "").strip()
    contract_project = str(raw.get("project_name") or "").strip()
    if cfg_project and contract_project and cfg_project != contract_project:
        return ScopeGuardResult(
            allowed=False,
            governed=True,
            code="PROJECT_SCOPE_MISMATCH",
            reason=f"ScopeContract project '{contract_project}' does not match '{cfg_project}'.",
            contract_sha256=recomputed_sha,
        )

    cmd_text = _extract_command_text(tool_name, tool_args)
    if cmd_text is not None:
        lowered = cmd_text.lower()
        for pat, code in _DANGEROUS_SHELL_PATTERNS:
            if re.search(pat, lowered):
                return ScopeGuardResult(
                    allowed=False,
                    governed=True,
                    code=code,
                    reason=f"Shell command denied by deterministic scope policy ({code}).",
                    contract_sha256=recomputed_sha,
                )

    paths = _extract_paths(tool_args)
    if _is_mutating_tool(tool_name, paths):
        repo_root_str = str(raw.get("repo_root") or "")
        repo_root = Path(repo_root_str) if repo_root_str else None
        forbidden = list(raw.get("forbidden_paths") or [])
        allowed = list(raw.get("allowed_paths") or [])
        exact_files = list(raw.get("exact_files") or [])
        allow_extra = bool(raw.get("allow_extra_files", False))
        norm_exact = {_normalize_path(p, repo_root) for p in exact_files}

        for raw_p in paths:
            norm_p = _normalize_path(raw_p, repo_root)
            if norm_p in {"", ".", ".."} or norm_p.startswith("../") or norm_p.startswith("/"):
                return ScopeGuardResult(
                    allowed=False,
                    governed=True,
                    code="PATH_ESCAPE",
                    reason=f"Target path '{raw_p}' escapes repository root or contains traversal/symlink escape.",
                    contract_sha256=recomputed_sha,
                )
            if any(_matches_pattern(norm_p, fp) for fp in forbidden):
                return ScopeGuardResult(
                    allowed=False,
                    governed=True,
                    code="FORBIDDEN_PATH",
                    reason=f"Target path '{norm_p}' is forbidden by ScopeContract.",
                    contract_sha256=recomputed_sha,
                )
            if exact_files and not allow_extra and norm_p not in norm_exact:
                return ScopeGuardResult(
                    allowed=False,
                    governed=True,
                    code="OUT_OF_EXACT_FILES",
                    reason=f"Target path '{norm_p}' is outside ScopeContract exact_files.",
                    contract_sha256=recomputed_sha,
                )
            if allowed and not any(_matches_pattern(norm_p, ap) for ap in allowed):
                return ScopeGuardResult(
                    allowed=False,
                    governed=True,
                    code="OUT_OF_ALLOWED_PATHS",
                    reason=f"Target path '{norm_p}' is outside ScopeContract allowed_paths.",
                    contract_sha256=recomputed_sha,
                )

    return ScopeGuardResult(
        allowed=True,
        governed=True,
        code="SCOPE_OK",
        reason="Tool action satisfies frozen ScopeContract pre-check.",
        contract_sha256=recomputed_sha,
    )
