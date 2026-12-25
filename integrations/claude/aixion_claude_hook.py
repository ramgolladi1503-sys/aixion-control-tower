#!/usr/bin/env python3
"""Fail-closed Claude Code PreToolUse / PermissionRequest hook backed by Poket.

Zero external dependencies. Reuses:
- integrations.aixion_deadline_http (strict deadline, default PoketBridge User-Agent)
- integrations.scope_contract_guard (pinned ScopeContract enforcement)

Important boundary:
- Applies to Claude Code agentic loops (CLI, IDE, Claude Desktop Code tab).
- Does NOT claim to intercept classic Claude Desktop chat/MCP approval dialogs.
- Never modifies ~/.claude/settings.json or claude_desktop_config.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import time
from typing import Any, Callable, Mapping
from urllib.parse import urlsplit

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from integrations.aixion_deadline_http import HttpResponse, request as deadline_request  # noqa: E402
from integrations.scope_contract_guard import check_scope_contract  # noqa: E402

MAX_INPUT_BYTES = 128 * 1024
MAX_CONFIG_BYTES = 16 * 1024
MAX_RESPONSE_BYTES = 256 * 1024
MAX_ARGUMENTS_BYTES = 48 * 1024
MAX_POLL_SECONDS = 15 * 60
POLL_INTERVAL_SECONDS = 2.0
REQUEST_TIMEOUT_SECONDS = 10.0
APPROVAL_PROTOCOL_VERSION = "1"
SUPPORTED_EVENTS = frozenset({"PreToolUse", "PermissionRequest"})
SENSITIVE_KEY_RE = re.compile(r"(token|secret|password|credential|private.?key|api.?key)", re.I)
SENSITIVE_VAL_RE = re.compile(
    r"(?:bearer\s+[A-Za-z0-9._~-]{8,}|(?:api[_-]?key|access[_-]?token|secret|password)\s*[:=]\s*[\"']?[A-Za-z0-9._~/-]{8,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)",
    re.I,
)


class ClaudeHookError(Exception):
    """Fail-closed hook configuration, schema, or transport error."""


def _has_sensitive_data(obj: Any) -> bool:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and SENSITIVE_KEY_RE.search(k):
                return True
            if _has_sensitive_data(v):
                return True
    elif isinstance(obj, list):
        return any(_has_sensitive_data(item) for item in obj)
    elif isinstance(obj, str):
        return bool(SENSITIVE_VAL_RE.search(obj))
    return False


def _validate_api_base(url: str) -> str:
    cleaned = url.strip().rstrip("/")
    parsed = urlsplit(cleaned)
    local_http = parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "localhost", "::1"}
    remote_https = parsed.scheme == "https" and bool(parsed.hostname)
    if (
        not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or not (local_http or remote_https)
    ):
        raise ClaudeHookError("Use HTTPS for remote APIs; HTTP allowed only on loopback")
    return cleaned


def load_config(config_path: Path) -> dict[str, Any]:
    """Load owner-only (0600) non-secret hook configuration."""
    if not os.path.lexists(config_path):
        raise ClaudeHookError("Config file is missing")
    fd = os.open(config_path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as stream:
        st = os.fstat(stream.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid():
            raise ClaudeHookError("Config must be a regular file owned by this user")
        if stat.S_IMODE(st.st_mode) & 0o077:
            raise ClaudeHookError("Config permissions must exclude group and other users (use 0600)")
        raw = stream.read(MAX_CONFIG_BYTES + 1)
    if len(raw) > MAX_CONFIG_BYTES:
        raise ClaudeHookError("Config file exceeds size limit")
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict):
        raise ClaudeHookError("Config must be a JSON object")
    for req in ("api_base_url", "agent_id", "project_id"):
        if not isinstance(data.get(req), str) or not data[req].strip():
            raise ClaudeHookError(f"Missing required config key: {req}")
    result: dict[str, Any] = {
        "api_base_url": _validate_api_base(data["api_base_url"]),
        "agent_id": data["agent_id"].strip(),
        "project_id": data["project_id"].strip(),
    }
    for opt in ("scope_contract_path", "scope_contract_sha256", "task_id"):
        if isinstance(data.get(opt), str) and data[opt].strip():
            result[opt] = data[opt].strip()
    if isinstance(data.get("scope_governed"), bool):
        result["scope_governed"] = data["scope_governed"]
    if isinstance(data.get("legacy_mode"), bool):
        result["legacy_mode"] = data["legacy_mode"]
    return result


def load_agent_token(environ: Mapping[str, str]) -> str:
    """Load agent token from private file (0600) or environment variable."""
    token_file = (environ.get("AIXION_AGENT_TOKEN_FILE") or "").strip()
    if token_file:
        p = Path(token_file)
        fd = os.open(p, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as stream:
            st = os.fstat(stream.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid():
                raise ClaudeHookError("Token file must be a regular file owned by this user")
            if stat.S_IMODE(st.st_mode) & 0o077:
                raise ClaudeHookError("Token file permissions must exclude group and other users")
            tok = stream.read(4096).decode("utf-8").strip()
        if not tok:
            raise ClaudeHookError("Token file is empty")
        return tok
    tok = (environ.get("AIXION_AGENT_TOKEN") or "").strip()
    if not tok:
        raise ClaudeHookError("Missing agent token")
    return tok


def format_decision(event_name: str, behavior: str, reason: str) -> dict[str, Any]:
    """Emit official Claude Code hookSpecificOutput JSON for allow/deny."""
    if behavior not in {"allow", "deny"}:
        behavior = "deny"
    if event_name == "PermissionRequest":
        return {
            "hookSpecificOutput": {
                "hookEventName": "PermissionRequest",
                "decision": {
                    "behavior": behavior,
                    "message": reason,
                },
            }
        }
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": behavior,
            "permissionDecisionReason": reason,
        }
    }


def _http_json(
    http_fn: Callable[..., HttpResponse],
    method: str,
    url: str,
    agent_id: str,
    token: str,
    payload: dict[str, Any] | None,
    timeout_s: float,
) -> tuple[int, dict[str, Any]]:
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "X-Aixion-Agent-Id": agent_id,
        "X-Aixion-Agent-Token": token,
        "X-Aixion-Approval-Protocol": APPROVAL_PROTOCOL_VERSION,
        "Accept": "application/json",
    }
    if body is not None:
        headers["Content-Type"] = "application/json"
    resp = http_fn(method, url, headers, body, timeout_s, MAX_RESPONSE_BYTES)
    data = json.loads(resp.body.decode("utf-8")) if resp.body else {}
    if not isinstance(data, dict):
        raise ClaudeHookError("Response is not a JSON object")
    return resp.status, data


def handle_event(
    payload: dict[str, Any],
    *,
    config: dict[str, Any],
    token: str,
    environ: Mapping[str, str] | None = None,
    http_fn: Callable[..., HttpResponse] = deadline_request,
    timeout_seconds: float = 600.0,
    poll_interval_seconds: float = POLL_INTERVAL_SECONDS,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """Process one Claude Code PreToolUse or PermissionRequest hook payload."""
    env = environ or {}
    event_name = str(payload.get("hook_event_name") or payload.get("hookEventName") or "").strip()
    if event_name not in SUPPORTED_EVENTS:
        return format_decision("PreToolUse", "deny", f"Unsupported hook event: {event_name!r}")

    tool_name = str(payload.get("tool_name") or payload.get("toolName") or "").strip()
    tool_input = payload.get("tool_input") if "tool_input" in payload else payload.get("toolInput", {})
    session_id = str(payload.get("session_id") or payload.get("sessionId") or "").strip()
    if not tool_name or not session_id:
        return format_decision(event_name, "deny", "Missing tool_name or session_id")
    if not isinstance(tool_input, (dict, list, str, int, float, bool, type(None))):
        return format_decision(event_name, "deny", "tool_input must be JSON-compatible")
    if _has_sensitive_data(tool_input):
        return format_decision(
            event_name,
            "deny",
            "Tool arguments contain a secret-like field; redact before requesting approval",
        )

    scope_check = check_scope_contract(
        tool_name=tool_name,
        tool_args=tool_input,
        config=config,
        environ=env,
    )
    if not scope_check.allowed:
        return format_decision(
            event_name,
            "deny",
            f"ScopeContract denied ({scope_check.code}): {scope_check.reason}",
        )

    arg_bytes = json.dumps(tool_input, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if len(arg_bytes) > MAX_ARGUMENTS_BYTES:
        return format_decision(event_name, "deny", "Tool arguments exceed approval display limit")

    tool_use_id = str(payload.get("tool_use_id") or payload.get("toolUseId") or "").strip()
    inv_material = json.dumps(
        [session_id, event_name, tool_use_id, tool_name, tool_input],
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    invocation_id = "claude:v1:" + hashlib.sha256(inv_material).hexdigest()

    api_base = config["api_base_url"]
    agent_id = config["agent_id"]
    project_id = config["project_id"]

    # Create approval exactly once — never retry an ambiguous POST.
    try:
        status, created = _http_json(
            http_fn,
            "POST",
            f"{api_base}/agents/approvals",
            agent_id,
            token,
            {
                "project_id": project_id,
                "title": f"Claude Code approval: {tool_name}",
                "summary": f"Review {event_name} for {tool_name} before continuing.",
                "agent_name": "Claude Code",
                "target_branch": "current-workspace",
                "files": [{
                    "path": f"claude://tool/{tool_name[:120]}",
                    "change_type": "tool_call",
                    "diff": arg_bytes.decode("utf-8"),
                }],
                "test_plan": ["Confirm the tool and arguments match the intended task"],
                "rollback_plan": "Deny this request if uncertain. Approval authorizes only this displayed invocation.",
                "source_session_id": session_id,
                "source_invocation_id": invocation_id,
            },
            min(REQUEST_TIMEOUT_SECONDS, max(0.5, timeout_seconds)),
        )
    except Exception:
        return format_decision(event_name, "deny", "Approval request outcome ambiguous; failing closed")

    if status not in {200, 201}:
        return format_decision(event_name, "deny", f"Control Tower rejected approval creation (HTTP {status})")

    approval_id = str(created.get("id") or created.get("approval_id") or "").strip()
    if not approval_id:
        return format_decision(event_name, "deny", "Approval response missing ID; failing closed")

    deadline = time.monotonic() + min(MAX_POLL_SECONDS, max(0.1, timeout_seconds))
    next_heartbeat_at = 0.0  # send initial heartbeat immediately
    while time.monotonic() < deadline:
        now = time.monotonic()
        remaining = max(0.1, deadline - now)
        if now >= next_heartbeat_at:
            try:
                hb_status, _ = _http_json(
                    http_fn,
                    "POST",
                    f"{api_base}/agents/approvals/{approval_id}/heartbeat",
                    agent_id,
                    token,
                    {"source_invocation_id": invocation_id},
                    min(REQUEST_TIMEOUT_SECONDS, remaining),
                )
            except Exception:
                return format_decision(event_name, "deny", "Heartbeat failed; failing closed")
            if hb_status != 200:
                return format_decision(event_name, "deny", f"Heartbeat rejected (HTTP {hb_status}); failing closed")
            next_heartbeat_at = time.monotonic() + 15.0

        remaining = max(0.1, deadline - time.monotonic())
        try:
            poll_status, decision_data = _http_json(
                http_fn,
                "GET",
                f"{api_base}/agents/approvals/{approval_id}/decision",
                agent_id,
                token,
                None,
                min(REQUEST_TIMEOUT_SECONDS, remaining),
            )
        except Exception:
            return format_decision(event_name, "deny", "Decision poll failed; failing closed")
        if poll_status != 200:
            return format_decision(event_name, "deny", f"Decision poll HTTP {poll_status}; failing closed")
        ap_status = str(decision_data.get("status") or "").upper()
        if ap_status == "APPROVED":
            # One-time server-verified consume before allowing execution.
            consume_body: dict[str, Any] = {"source_invocation_id": invocation_id}
            approved_hash = decision_data.get("approved_payload_hash")
            if isinstance(approved_hash, str) and approved_hash:
                consume_body["approved_payload_hash"] = approved_hash
            try:
                c_status, _ = _http_json(
                    http_fn,
                    "POST",
                    f"{api_base}/agents/approvals/{approval_id}/consume",
                    agent_id,
                    token,
                    consume_body,
                    min(REQUEST_TIMEOUT_SECONDS, max(0.5, deadline - time.monotonic())),
                )
            except Exception:
                return format_decision(event_name, "deny", "Consume failed; failing closed")
            if c_status != 200:
                return format_decision(event_name, "deny", f"Consume rejected (HTTP {c_status}); failing closed")
            return format_decision(event_name, "allow", "Approved from Poket Control Tower")
        if ap_status in {"DENIED", "REJECTED", "REVISION_REQUESTED", "EXPIRED", "CANCELLED", "REVOKED", "BLOCKED", "FAILED"}:
            return format_decision(event_name, "deny", f"Control Tower decision: {ap_status}")
        sleep_fn(min(poll_interval_seconds, max(0.0, deadline - time.monotonic())))

    return format_decision(event_name, "deny", "Approval deadline expired; failing closed")


def resolve_config_path(explicit: Path | None, environ: Mapping[str, str]) -> Path:
    """Resolve 0600 config path from explicit --config or AIXION_CLAUDE_CONFIG env var.

    Never searches untrusted cwd paths or falls back to developer/global paths.
    """
    if explicit is not None:
        return explicit
    env_cfg = (environ.get("AIXION_CLAUDE_CONFIG") or environ.get("AIXION_HOOK_CONFIG") or "").strip()
    if env_cfg:
        return Path(env_cfg)
    raise ClaudeHookError("Missing hook config (pass --config or set AIXION_CLAUDE_CONFIG)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        required=False,
        default=None,
        type=Path,
        help="Path to 0600 non-secret config JSON (or set AIXION_CLAUDE_CONFIG)",
    )
    args = parser.parse_args(argv)
    event_name = "PreToolUse"
    try:
        raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        if len(raw) > MAX_INPUT_BYTES:
            raise ClaudeHookError("stdin payload exceeds size limit")
        payload = json.loads(raw.decode("utf-8"))
        if not isinstance(payload, dict):
            raise ClaudeHookError("stdin payload must be a JSON object")
        candidate_event = str(payload.get("hook_event_name") or payload.get("hookEventName") or "").strip()
        if candidate_event in SUPPORTED_EVENTS:
            event_name = candidate_event
        cfg_path = resolve_config_path(args.config, os.environ)
        cfg = load_config(cfg_path)
        tok = load_agent_token(os.environ)
        result = handle_event(payload, config=cfg, token=tok, environ=os.environ)
    except Exception as exc:
        result = format_decision(event_name, "deny", f"Poket Claude hook failed closed: {type(exc).__name__}")
    sys.stdout.write(json.dumps(result) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
