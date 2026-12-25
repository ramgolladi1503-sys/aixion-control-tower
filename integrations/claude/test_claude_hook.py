"""Isolated unit tests for integrations.claude.aixion_claude_hook."""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from integrations.aixion_deadline_http import HttpResponse  # noqa: E402
from integrations.claude import aixion_claude_hook as hook  # noqa: E402
from integrations.scope_contract_guard import compute_scope_contract_hash  # noqa: E402


def _make_scoped_config(tmp_path: Path) -> dict:
    ws = tmp_path / "ws"
    ws.mkdir()
    contract = {
        "contract_id": "claude-test-001",
        "project_name": "project_test",
        "repo_root": str(ws),
        "active_gate": "CLAUDE_TEST",
        "phase": "unit",
        "mode": "SCOPED_DOCS_WRITE",
        "exact_files": ["marker.txt"],
        "allow_extra_files": False,
        "allow_shell_commands": False,
        "allowed_paths": ["marker.txt"],
        "forbidden_paths": [],
        "exclusions": [],
        "depth_limits": {},
        "budget": {},
        "acceptance_criteria": ["unit test"],
    }
    sha = compute_scope_contract_hash(contract)
    contract["contract_sha256"] = sha
    cpath = tmp_path / "scope_contract.json"
    cpath.write_text(json.dumps(contract), encoding="utf-8")
    os.chmod(cpath, 0o600)
    return {
        "api_base_url": "https://staging-poket.aixionlab.com",
        "agent_id": "agent_test",
        "project_id": "project_test",
        "scope_contract_path": str(cpath),
        "scope_contract_sha256": sha,
    }


def _json_resp(status: int, obj: dict) -> HttpResponse:
    return HttpResponse(status=status, headers={}, body=json.dumps(obj).encode("utf-8"))


def test_pre_tool_use_approve_and_consume(tmp_path: Path) -> None:
    cfg = _make_scoped_config(tmp_path)
    calls: list[tuple[str, str]] = []

    def fake_http(method, url, headers, body, timeout, max_bytes):
        calls.append((method, url))
        if method == "POST" and url.endswith("/agents/approvals"):
            return _json_resp(201, {"id": "approval_123456789abc"})
        if method == "POST" and url.endswith("/agents/approvals/approval_123456789abc/heartbeat"):
            return _json_resp(200, {"status": "ok"})
        if method == "GET" and url.endswith("/agents/approvals/approval_123456789abc/decision"):
            return _json_resp(200, {"id": "approval_123456789abc", "status": "APPROVED"})
        if method == "POST" and url.endswith("/agents/approvals/approval_123456789abc/consume"):
            return _json_resp(200, {"consumed": True})
        raise AssertionError(f"Unexpected call: {method} {url}")

    out = hook.handle_event(
        {
            "hook_event_name": "PreToolUse",
            "session_id": "sess_1",
            "tool_name": "Write",
            "tool_input": {"file_path": str(tmp_path / "ws" / "marker.txt"), "content": "ok"},
        },
        config=cfg,
        token="dummy_tok",
        http_fn=fake_http,
        poll_interval_seconds=0.0,
    )
    assert out["hookSpecificOutput"]["hookEventName"] == "PreToolUse"
    assert out["hookSpecificOutput"]["permissionDecision"] == "allow"
    assert len(calls) == 4


def test_permission_request_deny_schema(tmp_path: Path) -> None:
    cfg = _make_scoped_config(tmp_path)

    def fake_http(method, url, headers, body, timeout, max_bytes):
        if method == "POST" and url.endswith("/agents/approvals"):
            return _json_resp(201, {"id": "approval_deadbeef0001"})
        if method == "POST" and url.endswith("/heartbeat"):
            return _json_resp(200, {"status": "ok"})
        if method == "GET" and url.endswith("/decision"):
            return _json_resp(200, {"id": "approval_deadbeef0001", "status": "DENIED"})
        raise AssertionError("Must not call consume on DENIED")

    out = hook.handle_event(
        {
            "hook_event_name": "PermissionRequest",
            "session_id": "sess_2",
            "tool_name": "Write",
            "tool_input": {"file_path": str(tmp_path / "ws" / "marker.txt"), "content": "no"},
        },
        config=cfg,
        token="dummy_tok",
        http_fn=fake_http,
        poll_interval_seconds=0.0,
    )
    assert out["hookSpecificOutput"]["hookEventName"] == "PermissionRequest"
    assert out["hookSpecificOutput"]["decision"]["behavior"] == "deny"


def test_secret_field_and_scope_escape_block_before_http(tmp_path: Path) -> None:
    cfg = _make_scoped_config(tmp_path)

    def no_http(*args, **kwargs):
        raise AssertionError("HTTP must not be called")

    secret_out = hook.handle_event(
        {
            "hook_event_name": "PreToolUse",
            "session_id": "sess_3",
            "tool_name": "Write",
            "tool_input": {"file_path": str(tmp_path / "ws" / "marker.txt"), "api_key": "abc12345"},
        },
        config=cfg,
        token="dummy_tok",
        http_fn=no_http,
    )
    assert secret_out["hookSpecificOutput"]["permissionDecision"] == "deny"

    escape_out = hook.handle_event(
        {
            "hook_event_name": "PreToolUse",
            "session_id": "sess_4",
            "tool_name": "Write",
            "tool_input": {"file_path": "/etc/passwd", "content": "x"},
        },
        config=cfg,
        token="dummy_tok",
        http_fn=no_http,
    )
    assert escape_out["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert "PATH_ESCAPE" in escape_out["hookSpecificOutput"]["permissionDecisionReason"]


def test_ambiguous_post_fails_closed_without_retry(tmp_path: Path) -> None:
    cfg = _make_scoped_config(tmp_path)
    attempts = 0

    def timeout_http(*args, **kwargs):
        nonlocal attempts
        attempts += 1
        raise TimeoutError("HTTP request deadline exceeded")

    out = hook.handle_event(
        {
            "hook_event_name": "PreToolUse",
            "session_id": "sess_5",
            "tool_name": "Write",
            "tool_input": {"file_path": str(tmp_path / "ws" / "marker.txt"), "content": "x"},
        },
        config=cfg,
        token="dummy_tok",
        http_fn=timeout_http,
    )
    assert attempts == 1
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_load_config_rejects_world_readable_file(tmp_path: Path) -> None:
    p = tmp_path / "claude.json"
    p.write_text(json.dumps({
        "api_base_url": "https://staging-poket.aixionlab.com",
        "agent_id": "a",
        "project_id": "p",
    }), encoding="utf-8")
    os.chmod(p, 0o644)
    with pytest.raises(hook.ClaudeHookError, match="permissions"):
        hook.load_config(p)


def test_hooks_example_json_is_valid() -> None:
    example = Path(__file__).with_name("hooks.example.json")
    data = json.loads(example.read_text(encoding="utf-8"))
    assert "PreToolUse" in data["hooks"]
    assert "PermissionRequest" in data["hooks"]
