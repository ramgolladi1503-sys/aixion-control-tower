"""Comprehensive B03 Desktop Companion & Shared Decision Authority tests.

Exercises the real FastAPI Control Tower backend with an isolated temporary
SQLite database, real reviewer authentication, real enrolled CODEX and
ANTIGRAVITY external agents, and the loopback desktop companion server/client.
"""
from __future__ import annotations

import json
import os
import sys
import threading
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_ROOT = Path(__file__).resolve().parents[2]
_BACKEND = _ROOT / "backend"
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from desktop.companion.client import CompanionError, DesktopCompanionClient, validate_api_base  # noqa: E402
from desktop.companion.server import create_server  # noqa: E402


@pytest.fixture()
def env_backend(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_path = tmp_path / "b03_test.sqlite3"
    monkeypatch.setenv("AIXION_ENV", "test")
    monkeypatch.setenv("AIXION_STORE_BACKEND", "sqlite")
    monkeypatch.setenv("AIXION_SQLITE_PATH", str(db_path))
    monkeypatch.setenv("AIXION_DATABASE_URL", "")
    monkeypatch.setenv("AIXION_DEV_SESSION_BOOTSTRAP", "true")
    monkeypatch.setenv("AIXION_DEV_BOOTSTRAP_SECRET", "b03-test-bootstrap-secret-12345")

    # Import backend modules against the isolated temp SQLite path
    import app.main as app_main

    with TestClient(app_main.app) as client:
        # Bootstrap owner/reviewer session
        auth = client.post(
            "/auth/dev-bootstrap",
            headers={"X-Aixion-Dev-Bootstrap-Secret": "b03-test-bootstrap-secret-12345"},
        )
        assert auth.status_code == 200, auth.text
        token = auth.json()["access_token"]
        hdr = {"Authorization": f"Bearer {token}"}

        p1 = client.post(
            "/projects",
            json={"name": "B03 Repo Alpha", "description": "Primary test repo"},
            headers=hdr,
        )
        assert p1.status_code in (200, 201), p1.text
        p2 = client.post(
            "/projects",
            json={"name": "B03 Repo Beta", "description": "Isolated second repo"},
            headers=hdr,
        )
        assert p2.status_code in (200, 201), p2.text
        project1_id = p1.json()["id"]
        project2_id = p2.json()["id"]

        def enroll(provider: str, project_id: str, name: str) -> tuple[str, str]:
            r = client.post(
                "/agents",
                json={
                    "display_name": name,
                    "provider": provider,
                    "allowed_project_ids": [project_id],
                    "allowed_actions": [
                        "CREATE_APPROVAL",
                        "READ_APPROVAL_DECISION",
                        "CONSUME_APPROVAL_DECISION",
                        "REPORT_APPROVAL_DELIVERY_FAILURE",
                        "EXPIRE_OWN_APPROVAL",
                    ],
                    "rate_limit_per_minute": 120,
                },
                headers=hdr,
            )
            assert r.status_code in (200, 201), r.text
            data = r.json()
            return data["agent"]["id"], data["agent_token"]

        codex_p1 = enroll("CODEX", project1_id, "B03 Codex P1")
        agy_p1 = enroll("ANTIGRAVITY", project1_id, "B03 Antigravity P1")
        codex_p2 = enroll("CODEX", project2_id, "B03 Codex P2")

        def create_tool_approval(
            agent_id: str,
            agent_token: str,
            project_id: str,
            provider: str,
            session_id: str,
            invocation_id: str,
            command: str,
        ) -> dict:
            scheme = "codex" if provider == "CODEX" else "antigravity"
            r = client.post(
                "/agents/approvals",
                json={
                    "project_id": project_id,
                    "title": f"{provider} approval: run_command",
                    "summary": "B03 test tool invocation",
                    "agent_name": provider.title(),
                    "target_branch": "current-workspace",
                    "files": [
                        {
                            "path": f"{scheme}://tool/run_command",
                            "change_type": "tool_call",
                            "diff": json.dumps({"command": command}),
                        }
                    ],
                    "test_plan": ["Verify exact invocation"],
                    "rollback_plan": "Deny if uncertain",
                    "source_session_id": session_id,
                    "source_invocation_id": invocation_id,
                },
                headers={
                    "X-Aixion-Agent-Id": agent_id,
                    "X-Aixion-Agent-Token": agent_token,
                    "X-Aixion-Approval-Protocol": "1",
                },
            )
            assert r.status_code == 200, r.text
            return r.json()

        def consume(agent_id: str, agent_token: str, approval_id: str):
            return client.post(
                f"/agents/approvals/{approval_id}/consume",
                headers={
                    "X-Aixion-Agent-Id": agent_id,
                    "X-Aixion-Agent-Token": agent_token,
                    "X-Aixion-Approval-Protocol": "1",
                },
            )

        yield {
            "client": client,
            "hdr": hdr,
            "token": token,
            "project1_id": project1_id,
            "project2_id": project2_id,
            "codex_p1": codex_p1,
            "agy_p1": agy_p1,
            "codex_p2": codex_p2,
            "create_tool_approval": create_tool_approval,
            "consume": consume,
            "db_path": db_path,
        }


def test_validate_api_base_rejects_insecure_remote_urls() -> None:
    assert validate_api_base("http://127.0.0.1:8000/") == "http://127.0.0.1:8000"
    assert validate_api_base("https://control.example.com") == "https://control.example.com"
    for bad in [
        "http://example.com:8000",
        "https://user:pass@example.com",
        "https://control.example.com?x=1",
        "https://control.example.com#frag",
    ]:
        with pytest.raises(ValueError):
            validate_api_base(bad)


def test_client_requires_explicit_confirmation_and_fingerprint() -> None:
    c = DesktopCompanionClient("http://127.0.0.1:8000", "tok")
    with pytest.raises(ValueError, match="Explicit review confirmation"):
        c.decide_approval("approval_0123456789ab", decision="approve", review_fingerprint="fp", confirmed_review=False)
    with pytest.raises(ValueError, match="review_fingerprint"):
        c.decide_approval("approval_0123456789ab", decision="deny", review_fingerprint="")
    with pytest.raises(ValueError, match="decision must be"):
        c.decide_approval("approval_0123456789ab", decision="maybe", review_fingerprint="fp")


def test_companion_http_server_proxies_and_hides_token() -> None:
    class StubClient:
        def __init__(self) -> None:
            self.api_base_url = "http://127.0.0.1:8000"
            self._access_token = "SUPER_SECRET_REVIEWER_TOKEN"

        def list_approvals(self):
            return [{"id": "approval_0123456789ab", "status": "PENDING_REVIEW", "title": "Test", "source_provider": "CODEX", "project_id": "proj", "files": [], "review_fingerprint": "fp1"}]

        def get_approval(self, aid):
            return {"id": aid, "status": "PENDING_REVIEW"}

        def decide_approval(self, aid, *, decision, review_fingerprint, reason="", confirmed_review=False):
            if decision == "approve" and not confirmed_review:
                raise ValueError("Explicit review confirmation is required before approving")
            return {"id": aid, "status": "APPROVED" if decision == "approve" else "DENIED"}

    srv = create_server(StubClient(), port=0)  # type: ignore[arg-type]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{srv.server_port}"
    try:
        html = urllib.request.urlopen(f"{base}/").read().decode("utf-8")
        assert "Poket Desktop Companion" in html
        assert "SUPER_SECRET_REVIEWER_TOKEN" not in html
        items = json.loads(urllib.request.urlopen(f"{base}/api/approvals").read().decode("utf-8"))
        assert items[0]["id"] == "approval_0123456789ab"
        # Bad ID rejected
        with pytest.raises(urllib.error.HTTPError) as exc:
            urllib.request.urlopen(f"{base}/api/approvals/bad-id")
        assert exc.value.code == 400
        # Unconfirmed approve rejected
        req = urllib.request.Request(
            f"{base}/api/approvals/approval_0123456789ab/decision",
            data=json.dumps({"decision": "approve", "review_fingerprint": "fp1", "confirmed_review": False}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as exc2:
            urllib.request.urlopen(req)
        assert exc2.value.code == 400
    finally:
        srv.shutdown()
        srv.server_close()
        t.join(timeout=2)


@pytest.mark.parametrize("provider,agent_key", [("CODEX", "codex_p1"), ("ANTIGRAVITY", "agy_p1")])
def test_race_phone_approves_first_desktop_loses(env_backend, provider: str, agent_key: str) -> None:
    c = env_backend["client"]
    hdr = env_backend["hdr"]
    aid_agent, tok_agent = env_backend[agent_key]
    created = env_backend["create_tool_approval"](
        aid_agent, tok_agent, env_backend["project1_id"], provider,
        f"sess-{provider.lower()}-r1", f"{provider.lower()}:v1:race-phone-first", f"echo {provider}"
    )
    aid = created["id"]
    fp = created["review_fingerprint"]

    # Phone approves first
    r_phone = c.post(f"/approvals/{aid}/decision", json={"decision": "approve", "review_fingerprint": fp}, headers=hdr)
    assert r_phone.status_code == 200, r_phone.text
    assert r_phone.json()["status"] == "APPROVED"

    # Desktop attempts conflicting DENY -> MUST lose with 409
    r_desk = c.post(f"/approvals/{aid}/decision", json={"decision": "deny", "review_fingerprint": fp}, headers=hdr)
    assert r_desk.status_code == 409, r_desk.text

    # Both clients refresh to the same authoritative APPROVED state
    assert c.get(f"/approvals/{aid}", headers=hdr).json()["status"] == "APPROVED"

    # Provider consumes exactly once; duplicate consume fails closed (409)
    c1 = env_backend["consume"](aid_agent, tok_agent, aid)
    assert c1.status_code == 200 and c1.json()["consumed"] is True
    c2 = env_backend["consume"](aid_agent, tok_agent, aid)
    assert c2.status_code == 409


@pytest.mark.parametrize("provider,agent_key", [("CODEX", "codex_p1"), ("ANTIGRAVITY", "agy_p1")])
def test_race_desktop_denies_first_phone_loses(env_backend, provider: str, agent_key: str) -> None:
    c = env_backend["client"]
    hdr = env_backend["hdr"]
    aid_agent, tok_agent = env_backend[agent_key]
    created = env_backend["create_tool_approval"](
        aid_agent, tok_agent, env_backend["project1_id"], provider,
        f"sess-{provider.lower()}-r2", f"{provider.lower()}:v1:race-desktop-first", f"echo {provider}-deny"
    )
    aid = created["id"]
    fp = created["review_fingerprint"]

    # Desktop denies first
    r_desk = c.post(f"/approvals/{aid}/decision", json={"decision": "deny", "review_fingerprint": fp}, headers=hdr)
    assert r_desk.status_code == 200, r_desk.text
    assert r_desk.json()["status"] == "DENIED"

    # Phone attempts conflicting APPROVE -> MUST lose with 409
    r_phone = c.post(f"/approvals/{aid}/decision", json={"decision": "approve", "review_fingerprint": fp}, headers=hdr)
    assert r_phone.status_code == 409, r_phone.text

    # Authoritative refresh matches DENIED
    assert c.get(f"/approvals/{aid}", headers=hdr).json()["status"] == "DENIED"

    # Provider consume MUST be rejected
    c1 = env_backend["consume"](aid_agent, tok_agent, aid)
    assert c1.status_code == 409


def test_stale_and_missing_fingerprint_rejected(env_backend) -> None:
    c = env_backend["client"]
    hdr = env_backend["hdr"]
    aid_agent, tok_agent = env_backend["codex_p1"]
    created = env_backend["create_tool_approval"](
        aid_agent, tok_agent, env_backend["project1_id"], "CODEX",
        "sess-fp", "codex:v1:fp-check", "echo fp"
    )
    aid = created["id"]

    assert c.post(f"/approvals/{aid}/decision", json={"decision": "approve"}, headers=hdr).status_code == 409
    assert c.post(f"/approvals/{aid}/decision", json={"decision": "approve", "review_fingerprint": "sha256:review-v1:stale"}, headers=hdr).status_code == 409
    assert c.get(f"/approvals/{aid}", headers=hdr).json()["status"] == "PENDING_REVIEW"


def test_two_sessions_one_repo_and_two_projects_out_of_order(env_backend) -> None:
    c = env_backend["client"]
    hdr = env_backend["hdr"]
    codex1_id, codex1_tok = env_backend["codex_p1"]
    codex2_id, codex2_tok = env_backend["codex_p2"]

    s1 = env_backend["create_tool_approval"](codex1_id, codex1_tok, env_backend["project1_id"], "CODEX", "sess-A", "codex:v1:s1", "echo s1")
    s2 = env_backend["create_tool_approval"](codex1_id, codex1_tok, env_backend["project1_id"], "CODEX", "sess-B", "codex:v1:s2", "echo s2")
    p2 = env_backend["create_tool_approval"](codex2_id, codex2_tok, env_backend["project2_id"], "CODEX", "sess-C", "codex:v1:p2", "echo p2")

    # Answer out of order: p2 APPROVED, s2 DENIED, s1 APPROVED
    assert c.post(f"/approvals/{p2['id']}/decision", json={"decision": "approve", "review_fingerprint": p2["review_fingerprint"]}, headers=hdr).status_code == 200
    assert c.post(f"/approvals/{s2['id']}/decision", json={"decision": "deny", "review_fingerprint": s2["review_fingerprint"]}, headers=hdr).status_code == 200
    assert c.post(f"/approvals/{s1['id']}/decision", json={"decision": "approve", "review_fingerprint": s1["review_fingerprint"]}, headers=hdr).status_code == 200

    assert c.get(f"/approvals/{s1['id']}", headers=hdr).json()["status"] == "APPROVED"
    assert c.get(f"/approvals/{s2['id']}", headers=hdr).json()["status"] == "DENIED"
    assert c.get(f"/approvals/{p2['id']}", headers=hdr).json()["status"] == "APPROVED"

    # Cross-project consume MUST be denied (403 or 404)
    wrong = env_backend["consume"](codex1_id, codex1_tok, p2["id"])
    assert wrong.status_code in (403, 404)

    # Proper owners consume only their own approved requests
    assert env_backend["consume"](codex1_id, codex1_tok, s1["id"]).status_code == 200
    assert env_backend["consume"](codex1_id, codex1_tok, s2["id"]).status_code == 409
    assert env_backend["consume"](codex2_id, codex2_tok, p2["id"]).status_code == 200


def test_expired_approval_rejects_decision_and_consume(env_backend) -> None:
    c = env_backend["client"]
    hdr = env_backend["hdr"]
    aid_agent, tok_agent = env_backend["agy_p1"]
    created = env_backend["create_tool_approval"](
        aid_agent, tok_agent, env_backend["project1_id"], "ANTIGRAVITY",
        "sess-exp", "antigravity:v1:expired", "echo exp"
    )
    aid = created["id"]
    fp = created["review_fingerprint"]

    # Expire via the agent's own expire endpoint (server-authoritative)
    exp = c.post(
        f"/agents/approvals/{aid}/expire",
        headers={
            "X-Aixion-Agent-Id": aid_agent,
            "X-Aixion-Agent-Token": tok_agent,
            "X-Aixion-Approval-Protocol": "1",
        },
    )
    assert exp.status_code == 200, exp.text
    assert exp.json()["status"] == "EXPIRED"

    # Late desktop approve and late consume MUST both fail closed (409)
    assert c.post(f"/approvals/{aid}/decision", json={"decision": "approve", "review_fingerprint": fp}, headers=hdr).status_code == 409
    assert env_backend["consume"](aid_agent, tok_agent, aid).status_code == 409


def test_wrong_provider_and_bodyless_decision_rejected(env_backend) -> None:
    c = env_backend["client"]
    hdr = env_backend["hdr"]
    codex_id, codex_tok = env_backend["codex_p1"]
    agy_id, agy_tok = env_backend["agy_p1"]
    created = env_backend["create_tool_approval"](
        codex_id, codex_tok, env_backend["project1_id"], "CODEX",
        "sess-wrong-provider", "codex:v1:wrong-provider", "echo wp"
    )
    aid = created["id"]
    fp = created["review_fingerprint"]

    # Bodyless decision rejected
    assert c.post(f"/approvals/{aid}/decision", headers=hdr).status_code == 422

    # Approve properly, then verify mismatched provider agent CANNOT consume
    assert c.post(f"/approvals/{aid}/decision", json={"decision": "approve", "review_fingerprint": fp}, headers=hdr).status_code == 200
    wrong_consume = env_backend["consume"](agy_id, agy_tok, aid)
    assert wrong_consume.status_code in (403, 404, 409)

    # Proper owner consumes once; duplicate consume fails closed (409)
    assert env_backend["consume"](codex_id, codex_tok, aid).status_code == 200
    assert env_backend["consume"](codex_id, codex_tok, aid).status_code == 409
