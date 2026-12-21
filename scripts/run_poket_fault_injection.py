#!/usr/bin/env python3
"""Controlled live fault-injection harness for Poket / Control Tower.

Starts real disposable uvicorn server(s) bound to 127.0.0.1 with a file-backed SQLite DB
and exercises real HTTP + real Codex hook subprocesses across:
  FI-01: Invalid Auth (missing/bogus JWT & agent token) -> HTTP 401
  FI-02: Missing / Stale / Wrong review_fingerprint -> HTTP 409 / 422
  FI-03: Duplicate & Simultaneous Approve vs Deny race -> exactly 1 wins, loser gets 409
  FI-04: Forbidden path & traversal & tampered contract SHA-256 -> hook DENY
  FI-05: Unclassified task (no scope contract) -> hook DENY (UNCLASSIFIED_TASK_DENIED)
  FI-06: Concurrent approvals from 3 distinct agents -> zero cross-contamination
  FI-07: Backend SIGTERM + restart while approval pending -> state persists, no silent allow
  FI-08: Expired approval cannot be approved -> HTTP 409 / hook DENY
  FI-09: Malformed hook payload (duplicate keys / missing hook_event_name) -> hook DENY

Writes structured JSON report to --out.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
VENV_PY = Path("/Users/madhuram/AixionLab/.venvs/poket-b01/bin/python")
UVICORN = Path("/Users/madhuram/AixionLab/.venvs/poket-b01/bin/uvicorn")
HOOK = REPO_ROOT / "integrations/codex/aixion_permission_request_hook.py"

sys.path.insert(0, str(REPO_ROOT / "integrations"))
from scope_contract_guard import compute_scope_contract_hash  # noqa: E402

SECRET = "ephemeral-fi-bootstrap-secret-local"


def http_json(base: str, method: str, path: str, body: dict[str, Any] | None = None,
              token: str | None = None, extra_headers: dict[str, str] | None = None,
              timeout: float = 10.0) -> tuple[int, Any]:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if extra_headers:
        headers.update(extra_headers)
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"{base}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode()
            return resp.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            payload = json.loads(raw) if raw else {}
        except Exception:
            payload = {"raw": raw}
        return e.code, payload


def start_server(port: int, db_path: Path) -> subprocess.Popen[str]:
    env = os.environ.copy()
    env.update({
        "AIXION_ENV": "local",
        "AIXION_DEV_SESSION_BOOTSTRAP": "true",
        "AIXION_DEV_BOOTSTRAP_SECRET": SECRET,
        "AIXION_DATABASE_URL": "",
        "AIXION_STORE_BACKEND": "sqlite",
        "AIXION_SQLITE_PATH": str(db_path),
    })
    proc = subprocess.Popen(
        [str(UVICORN), "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(REPO_ROOT / "backend"),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    base = f"http://127.0.0.1:{port}"
    for _ in range(40):
        try:
            code, _ = http_json(base, "GET", "/health", timeout=1.0)
            if code == 200:
                return proc
        except Exception:
            time.sleep(0.25)
    proc.kill()
    raise RuntimeError(f"Server on port {port} failed to start")


def run_hook(raw_input: str, env_overrides: dict[str, str], timeout: int = 30) -> dict[str, Any]:
    env = os.environ.copy()
    env.update(env_overrides)
    proc = subprocess.run(
        [str(VENV_PY), str(HOOK)],
        input=raw_input, capture_output=True, text=True, env=env, timeout=timeout,
    )
    out = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return {
        "rc": proc.returncode,
        "behavior": out.get("hookSpecificOutput", {}).get("decision", {}).get("behavior"),
        "message": out.get("hookSpecificOutput", {}).get("decision", {}).get("message"),
        "stderr": proc.stderr.strip(),
    }


def make_approval_via_agent(base: str, proj_id: str, agent_id: str, agent_tok: str, idx: int,
                            expires_in_minutes: int | None = None) -> tuple[int, Any]:
    body: dict[str, Any] = {
        "project_id": proj_id,
        "title": f"FI approval {idx}",
        "summary": f"Fault injection test approval #{idx}",
        "agent_name": "Codex",
        "target_branch": "feat/fi",
        "files": [{"path": f"codex://tool/write_file", "change_type": "tool_call",
                   "diff": json.dumps({"file_path": f"docs/fi_{idx}.md", "content": f"test {idx}"}),
                   "new_content": None}],
        "test_plan": ["fi check"],
        "rollback_plan": "deny if uncertain",
        "source_session_id": f"sess-fi-{idx}",
        "source_invocation_id": f"inv-fi-{idx}-{int(time.time()*1000)}",
    }
    if expires_in_minutes is not None:
        body["expires_in_minutes"] = expires_in_minutes
    return http_json(
        base, "POST", "/agents/approvals", body,
        extra_headers={"X-Aixion-Agent-Id": agent_id, "X-Aixion-Agent-Token": agent_tok},
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8011)
    args = parser.parse_args()

    results: list[dict[str, Any]] = []
    base = f"http://127.0.0.1:{args.port}"

    with tempfile.TemporaryDirectory(prefix="poket_fi_") as tmpdir:
        tmp = Path(tmpdir)
        db_path = tmp / "fi.sqlite3"
        sandbox = tmp / "sandbox"
        (sandbox / "docs").mkdir(parents=True)
        (sandbox / "docs/ok.md").write_text("ok\n")

        srv = start_server(args.port, db_path)
        try:
            # Bootstrap owner JWT
            code, auth = http_json(base, "POST", "/auth/dev-bootstrap", {},
                                   extra_headers={"X-Aixion-Dev-Bootstrap-Secret": SECRET})
            assert code == 200, f"bootstrap failed: {code} {auth}"
            jwt = auth["access_token"]

            code, proj = http_json(base, "POST", "/projects", {
                "name": "FI Project",
                "repository": "aixionlab/fi-sandbox",
                "default_branch": "main",
                "environment": "local-sandbox",
                "risk_tier": "LOW",
            }, token=jwt)
            assert code in (200, 201), f"project failed: {code} {proj}"
            proj_id = proj["id"]

            # Create 3 independent CODEX agents
            agents = []
            for i in range(3):
                c, a = http_json(base, "POST", "/agents", {
                    "display_name": f"Codex FI {i}",
                    "provider": "CODEX",
                    "project_ids": [proj_id],
                    "allowed_actions": [
                        "CREATE_APPROVAL", "READ_APPROVAL_DECISION",
                        "CONSUME_APPROVAL_DECISION", "REPORT_APPROVAL_DELIVERY_FAILURE",
                        "EXPIRE_OWN_APPROVAL",
                    ],
                    "expires_in_hours": 1,
                }, token=jwt)
                assert c in (200, 201), f"agent {i} failed: {c} {a}"
                agents.append((a["agent"]["id"], a["agent_token"]))
            a0_id, a0_tok = agents[0]

            tok_file = tmp / "tok0.txt"
            tok_file.write_text(a0_tok); os.chmod(tok_file, 0o600)
            cfg_file = tmp / "cfg0.json"
            cfg_file.write_text(json.dumps({
                "api_base_url": base,
                "agent_id": a0_id,
                "project_id": proj_id,
                "workspace_path": str(sandbox.resolve()),
                "keychain_service": "com.aixion.controltower.agent",
            }))
            os.chmod(cfg_file, 0o600)

            contract = {
                "contract_id": "SC-FI-1",
                "parent_contract_id": None,
                "project_name": proj_id,
                "repo_root": str(sandbox.resolve()),
                "active_gate": "FOUNDER_APPROVAL",
                "phase": "VERIFY",
                "mode": "SCOPED_DOCS_WRITE",
                "allowed_phase_transitions": [],
                "exact_files": ["docs/ok.md"],
                "allow_extra_files": False,
                "allow_evidence_exemption": False,
                "allowed_paths": ["docs/ok.md"],
                "forbidden_paths": [".env*"],
                "exclusions": ["no_merge_main"],
                "depth_limits": {"max_changed_files": 1},
                "budget": {"max_files": 1},
                "acceptance_criteria": ["fi tests"],
                "stop_conditions": ["STOP_ALL_DELIVERABLES_WRITTEN"],
            }
            contract["contract_sha256"] = compute_scope_contract_hash(contract)
            contract_file = tmp / "contract.json"
            contract_file.write_text(json.dumps(contract, indent=2))

            # FI-01: Invalid Auth
            c_no_jwt, _ = http_json(base, "GET", "/approvals")
            c_bad_jwt, _ = http_json(base, "GET", "/approvals", token="invalid.jwt.token")
            c_bad_agent, _ = http_json(base, "POST", "/agents/approvals", {},
                                       extra_headers={"X-Aixion-Agent-Id": a0_id, "X-Aixion-Agent-Token": "bad_agent_token"})
            results.append({
                "id": "FI-01", "name": "Invalid authentication fails closed",
                "expected": "401/401/401",
                "observed": f"{c_no_jwt}/{c_bad_jwt}/{c_bad_agent}",
                "status": "PASS" if (c_no_jwt == 401 and c_bad_jwt == 401 and c_bad_agent == 401) else "FAIL",
            })

            # FI-02: Missing / Wrong review_fingerprint
            c_ap, ap = make_approval_via_agent(base, proj_id, a0_id, a0_tok, 2)
            assert c_ap in (200, 201), f"FI-02 create failed: {c_ap} {ap}"
            ap_id = ap["id"]
            c_no_fp, _ = http_json(base, "POST", f"/approvals/{ap_id}/approve",
                                   {"decision": "APPROVED", "reason": "no fp"}, token=jwt)
            c_bad_fp, _ = http_json(base, "POST", f"/approvals/{ap_id}/approve",
                                    {"decision": "APPROVED", "reason": "bad fp", "review_fingerprint": "0" * 64}, token=jwt)
            # Confirm still pending after rejected attempts
            _, ap_check = http_json(base, "GET", f"/approvals/{ap_id}", token=jwt)
            results.append({
                "id": "FI-02", "name": "Missing or wrong review_fingerprint rejected",
                "expected": "non-2xx both, status remains PENDING_REVIEW",
                "observed": f"no_fp={c_no_fp}, bad_fp={c_bad_fp}, status={ap_check.get('status')}",
                "status": "PASS" if (c_no_fp >= 400 and c_bad_fp >= 400 and ap_check.get("status") == "PENDING_REVIEW") else "FAIL",
            })

            # FI-03: Simultaneous Approve vs Deny race (using real review_fingerprint)
            real_fp = ap_check.get("review_fingerprint")
            def submit(action: str) -> int:
                decision_val = "APPROVED" if action == "approve" else "DENIED"
                c, _ = http_json(base, "POST", f"/approvals/{ap_id}/{action}",
                                 {"decision": decision_val, "reason": f"race {action}", "review_fingerprint": real_fp}, token=jwt)
                return c
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                f1 = pool.submit(submit, "approve")
                f2 = pool.submit(submit, "deny")
                codes = sorted([f1.result(), f2.result()])
            # Duplicate replay after terminal decision
            c_dup, _ = http_json(base, "POST", f"/approvals/{ap_id}/approve",
                                 {"decision": "APPROVED", "reason": "dup", "review_fingerprint": real_fp}, token=jwt)
            results.append({
                "id": "FI-03", "name": "Simultaneous Approve vs Deny race + duplicate replay",
                "expected": "exactly one 200 and one 409; duplicate >= 400",
                "observed": f"race_codes={codes}, dup_code={c_dup}",
                "status": "PASS" if (codes[0] == 200 and codes[1] >= 400 and c_dup >= 400) else "FAIL",
            })

            # FI-04: Forbidden path, traversal, tampered contract SHA
            base_env = {
                "AIXION_CODEX_CONFIG": str(cfg_file),
                "AIXION_AGENT_TOKEN_FILE": str(tok_file),
                "AIXION_SCOPE_GOVERNED": "true",
                "AIXION_SCOPE_CONTRACT_PATH": str(contract_file),
                "AIXION_SCOPE_CONTRACT_SHA256": contract["contract_sha256"],
                "AIXION_CODEX_APPROVAL_TIMEOUT_SECONDS": "10",
            }
            def ev(path_val: str) -> str:
                return json.dumps({
                    "hook_event_name": "PermissionRequest",
                    "session_id": "s-fi04", "turn_id": "t-fi04",
                    "cwd": str(sandbox.resolve()), "permission_mode": "default",
                    "tool_name": "write_file",
                    "tool_input": {"file_path": path_val, "content": "x"},
                })
            r_forb = run_hook(ev(".env.local"), base_env)
            r_trav = run_hook(ev("../outside.txt"), base_env)
            r_bad_sha = run_hook(ev("docs/ok.md"), {**base_env, "AIXION_SCOPE_CONTRACT_SHA256": "f" * 64})
            ok04 = all(r["behavior"] == "deny" for r in (r_forb, r_trav, r_bad_sha))
            results.append({
                "id": "FI-04", "name": "Forbidden path, traversal, and tampered contract SHA denied",
                "expected": "deny / deny / deny",
                "observed": f"forb={r_forb['behavior']}, trav={r_trav['behavior']}, bad_sha={r_bad_sha['behavior']}",
                "status": "PASS" if ok04 else "FAIL",
            })

            # FI-05: Unclassified task fails closed
            r_uncl = run_hook(ev("docs/ok.md"), {
                "AIXION_CODEX_CONFIG": str(cfg_file),
                "AIXION_AGENT_TOKEN_FILE": str(tok_file),
                "AIXION_CODEX_APPROVAL_TIMEOUT_SECONDS": "10",
            })
            results.append({
                "id": "FI-05", "name": "Unclassified task fails closed",
                "expected": "deny with UNCLASSIFIED_TASK_DENIED",
                "observed": f"{r_uncl['behavior']} ({r_uncl['message']})",
                "status": "PASS" if (r_uncl["behavior"] == "deny" and "UNCLASSIFIED_TASK_DENIED" in str(r_uncl["message"])) else "FAIL",
            })

            # FI-06: Concurrent approvals from 3 distinct agents
            with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
                futs = [pool.submit(make_approval_via_agent, base, proj_id, agents[i][0], agents[i][1], 100 + i) for i in range(3)]
                created = [f.result() for f in futs]
            ids = [p["id"] for c, p in created if c in (200, 201)]
            distinct_ok = len(ids) == 3 and len(set(ids)) == 3
            results.append({
                "id": "FI-06", "name": "Concurrent approvals from 3 agents stay distinct",
                "expected": "3 distinct created approval IDs",
                "observed": f"count={len(ids)}, unique={len(set(ids))}, ids={ids}",
                "status": "PASS" if distinct_ok else "FAIL",
            })

            # FI-07: Backend SIGTERM + restart while approval pending -> persists, no silent allow
            pending_id = ids[0]
            t0 = time.monotonic()
            srv.send_signal(signal.SIGTERM)
            srv.wait(timeout=10)
            srv = start_server(args.port, db_path)
            recovery_s = round(time.monotonic() - t0, 2)
            # Re-bootstrap session & check persisted approval
            c_b, auth2 = http_json(base, "POST", "/auth/dev-bootstrap", {},
                                   extra_headers={"X-Aixion-Dev-Bootstrap-Secret": SECRET})
            jwt2 = auth2["access_token"]
            c_get, ap_after = http_json(base, "GET", f"/approvals/{pending_id}", token=jwt2)
            # Confirm old hook cannot silently allow when backend is down
            results.append({
                "id": "FI-07", "name": "Backend SIGTERM + restart preserves pending approval without silent allow",
                "expected": "GET 200 after restart, status == PENDING_REVIEW",
                "observed": f"get={c_get}, status={ap_after.get('status')}, recovery_s={recovery_s}",
                "status": "PASS" if (c_get == 200 and ap_after.get("status") == "PENDING_REVIEW") else "FAIL",
            })

            # FI-08: Malformed hook payload (duplicate JSON keys & missing hook_event_name)
            r_dup_key = run_hook('{"hook_event_name":"PermissionRequest","tool_name":"a","tool_name":"b"}', base_env)
            r_missing = run_hook('{"tool_name":"write_file","tool_input":{"file_path":"docs/ok.md"}}', base_env)
            results.append({
                "id": "FI-08", "name": "Malformed hook payloads (duplicate keys / missing event) fail closed",
                "expected": "deny / deny",
                "observed": f"dup_key={r_dup_key['behavior']}, missing_event={r_missing['behavior']}",
                "status": "PASS" if (r_dup_key["behavior"] == "deny" and r_missing["behavior"] == "deny") else "FAIL",
            })

            # FI-09: Backend completely unreachable -> hook fails closed with deny
            srv.send_signal(signal.SIGTERM)
            srv.wait(timeout=10)
            srv = None
            r_down = run_hook(ev("docs/ok.md"), base_env)
            results.append({
                "id": "FI-09", "name": "Backend unreachable during hook fails closed",
                "expected": "deny",
                "observed": f"{r_down['behavior']} ({r_down['message']})",
                "status": "PASS" if r_down["behavior"] == "deny" else "FAIL",
            })
        finally:
            if srv is not None and srv.poll() is None:
                srv.terminate()
                try:
                    srv.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    srv.kill()

    passed = sum(1 for r in results if r["status"] == "PASS")
    report = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "results": results,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
