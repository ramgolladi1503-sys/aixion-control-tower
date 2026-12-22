"""B04 Automated Remote Simulation Tests (SIMULATED — NOT cellular acceptance).

Exercises a real separate-process uvicorn backend with an isolated SQLite DB:
- Unauthenticated endpoint protection (HTTP 401).
- Outbound-only Mac agent -> pending approval -> remote reviewer decision -> consume.
- Conflicting decision, stale/missing fingerprint, expiry, and duplicate consume (HTTP 409).
- Real backend SIGTERM restart recovery preserving pending approval and fingerprint.
"""
from __future__ import annotations

import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _http_json(method: str, url: str, body: dict | None = None, headers: dict | None = None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Accept": "application/json", "Content-Type": "application/json", **(headers or {})},
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"detail": raw}


def _start_uvicorn(db_path: Path, port: int) -> subprocess.Popen:
    backend_dir = Path(__file__).resolve().parents[1]
    env = dict(os.environ)
    env.update(
        {
            "AIXION_ENV": "test",
            "AIXION_AUTH_ENABLED": "true",
            "AIXION_STORE_BACKEND": "sqlite",
            "AIXION_SQLITE_PATH": str(db_path),
            "AIXION_DATABASE_URL": "",
            "AIXION_DEV_SESSION_BOOTSTRAP": "true",
            "AIXION_DEV_BOOTSTRAP_SECRET": "b04-sim-bootstrap-secret-12345",
        }
    )
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(backend_dir),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    deadline = time.monotonic() + 15.0
    while time.monotonic() < deadline:
        try:
            st, data = _http_json("GET", f"http://127.0.0.1:{port}/health")
            if st == 200 and data.get("status") == "ok":
                return proc
        except OSError:
            pass
        time.sleep(0.2)
    proc.terminate()
    raise RuntimeError("uvicorn did not become healthy in time")


def _stop_uvicorn(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    proc.send_signal(signal.SIGTERM)
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)


def test_b04_simulated_remote_lifecycle_and_restart_recovery(tmp_path: Path) -> None:
    db_path = tmp_path / "b04_sim.sqlite3"
    port = _free_port()
    base = f"http://127.0.0.1:{port}"
    proc = _start_uvicorn(db_path, port)
    try:
        # 1. Unauthenticated endpoints MUST reject (401)
        assert _http_json("GET", f"{base}/approvals")[0] == 401
        assert _http_json("POST", f"{base}/agents/approvals", {})[0] == 401

        # 2. Reviewer auth + project + outbound-only Mac agent enrollment
        st, auth = _http_json(
            "POST", f"{base}/auth/dev-bootstrap", {},
            {"X-Aixion-Dev-Bootstrap-Secret": "b04-sim-bootstrap-secret-12345"},
        )
        assert st == 200
        rhdr = {"Authorization": f"Bearer {auth['access_token']}"}
        st, proj = _http_json("POST", f"{base}/projects", {"name": "B04 Remote Sim"}, rhdr)
        assert st in (200, 201)
        st, reg = _http_json(
            "POST", f"{base}/agents",
            {
                "display_name": "B04 Sim Antigravity",
                "provider": "ANTIGRAVITY",
                "allowed_project_ids": [proj["id"]],
                "allowed_actions": [
                    "CREATE_APPROVAL", "READ_APPROVAL_DECISION",
                    "CONSUME_APPROVAL_DECISION", "REPORT_APPROVAL_DELIVERY_FAILURE",
                    "EXPIRE_OWN_APPROVAL",
                ],
                "rate_limit_per_minute": 120,
            },
            rhdr,
        )
        assert st in (200, 201)
        ahdr = {
            "X-Aixion-Agent-Id": reg["agent"]["id"],
            "X-Aixion-Agent-Token": reg["agent_token"],
            "X-Aixion-Approval-Protocol": "1",
        }

        # 3. Mac outbound agent creates pending approval
        st, created = _http_json(
            "POST", f"{base}/agents/approvals",
            {
                "project_id": proj["id"],
                "title": "B04 Remote Sim: tool call",
                "summary": "Simulated remote approval",
                "agent_name": "Antigravity",
                "target_branch": "feat/b04",
                "files": [{"path": "antigravity://tool/run_command", "change_type": "tool_call", "diff": '{"CommandLine":"echo ok"}'}],
                "test_plan": ["Verify remote recovery"],
                "rollback_plan": "Deny if uncertain",
                "source_session_id": "b04-sim-sess-1",
                "source_invocation_id": "antigravity:v1:b04-sim-0001",
            },
            ahdr,
        )
        assert st == 200
        aid, fp = created["id"], created["review_fingerprint"]

        # 4. Real SIGTERM restart of backend server -> pending approval MUST persist with same fingerprint
        _stop_uvicorn(proc)
        proc = _start_uvicorn(db_path, port)

        st, recovered = _http_json("GET", f"{base}/approvals/{aid}", headers=rhdr)
        assert st == 200
        assert recovered["status"] == "PENDING_REVIEW"
        assert recovered["review_fingerprint"] == fp

        # 5. Stale/missing fingerprint rejected (409)
        assert _http_json("POST", f"{base}/approvals/{aid}/decision", {"decision": "approve"}, rhdr)[0] == 409
        assert _http_json("POST", f"{base}/approvals/{aid}/decision", {"decision": "approve", "review_fingerprint": "stale"}, rhdr)[0] == 409

        # 6. Remote reviewer approves; conflicting deny fails (409)
        st, approved = _http_json("POST", f"{base}/approvals/{aid}/decision", {"decision": "approve", "review_fingerprint": fp}, rhdr)
        assert st == 200 and approved["status"] == "APPROVED"
        assert _http_json("POST", f"{base}/approvals/{aid}/decision", {"decision": "deny", "review_fingerprint": fp}, rhdr)[0] == 409

        # 7. Mac agent consumes once; duplicate consume fails (409)
        st, consumed = _http_json("POST", f"{base}/agents/approvals/{aid}/consume", None, ahdr)
        assert st == 200 and consumed["consumed"] is True
        assert _http_json("POST", f"{base}/agents/approvals/{aid}/consume", None, ahdr)[0] == 409

        # 8. Separate request expires cleanly -> late decision & consume rejected (409)
        st, exp_req = _http_json(
            "POST", f"{base}/agents/approvals",
            {
                "project_id": proj["id"],
                "title": "B04 Remote Sim: expiry",
                "summary": "Verify expiry rejection",
                "agent_name": "Antigravity",
                "target_branch": "feat/b04",
                "files": [{"path": "antigravity://tool/run_command", "change_type": "tool_call", "diff": '{"CommandLine":"echo exp"}'}],
                "test_plan": ["Verify expiry"],
                "rollback_plan": "Deny if uncertain",
                "source_session_id": "b04-sim-sess-2",
                "source_invocation_id": "antigravity:v1:b04-sim-0002",
            },
            ahdr,
        )
        assert st == 200
        eid, efp = exp_req["id"], exp_req["review_fingerprint"]
        st, expired = _http_json("POST", f"{base}/agents/approvals/{eid}/expire", None, ahdr)
        assert st == 200 and expired["status"] == "EXPIRED"
        assert _http_json("POST", f"{base}/approvals/{eid}/decision", {"decision": "approve", "review_fingerprint": efp}, rhdr)[0] == 409
        assert _http_json("POST", f"{base}/agents/approvals/{eid}/consume", None, ahdr)[0] == 409
    finally:
        _stop_uvicorn(proc)
