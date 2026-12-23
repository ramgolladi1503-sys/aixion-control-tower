"""HTTP security and lifecycle tests for feature-flagged /handoffs routes (PK-09B)."""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.agent_auth import _hash_agent_token
from app.agent_credential_models import AgentCredentialRecord
from app.auth import _hash_secret
from app.main import app
from app.models import (
    AgentAction,
    AgentAuthType,
    AgentProvider,
    ExternalAgent,
    Project,
    User,
    UserRole,
    Workspace,
)
from app.store import store


def _seed_owner(email: str, password: str, workspace_name: str):
    salt = secrets.token_hex(16)
    user = User(
        id=f"user_{secrets.token_hex(6)}",
        email=email,
        display_name=email.split("@")[0],
        role=UserRole.OWNER,
        password_hash=_hash_secret(password, salt),
        password_salt=salt,
        email_verified=True,
    )
    ws = Workspace(id=f"ws_{secrets.token_hex(6)}", name=workspace_name, owner_user_id=user.id)
    user.workspace_id = ws.id
    proj = Project(
        id=f"proj_{secrets.token_hex(6)}",
        name=f"{workspace_name} Project",
        workspace_id=ws.id,
        created_by_user_id=user.id,
    )
    with store.atomic():
        store.workspaces[ws.id] = ws
        store.users[user.id] = user
        store.projects[proj.id] = proj
        store.persist()
    return user, ws, proj


def _seed_agent(workspace_id: str, project_id: str, provider: AgentProvider, enabled: bool = True):
    raw_token = f"aixion_agent_pk09b_{secrets.token_hex(12)}"
    agent = ExternalAgent(
        id=f"agent_{secrets.token_hex(6)}",
        provider=provider,
        display_name=f"Test {provider.value}",
        auth_type=AgentAuthType.API_KEY,
        secret_hash=_hash_agent_token(raw_token) if enabled else "",
        workspace_id=workspace_id,
        allowed_project_ids=[project_id],
        allowed_actions=[
            AgentAction.CREATE_APPROVAL,
            AgentAction.READ_APPROVAL_DECISION,
            AgentAction.CONSUME_APPROVAL_DECISION,
            AgentAction.REPORT_APPROVAL_DELIVERY_FAILURE,
            AgentAction.EXPIRE_OWN_APPROVAL,
        ],
        enabled=enabled,
    )
    cred = AgentCredentialRecord(
        agent_id=agent.id,
        token_expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        token_revoked_at=None if enabled else datetime.now(timezone.utc),
    )
    with store.atomic():
        store.external_agents[agent.id] = agent
        store.external_agent_credentials[agent.id] = cred
        store.persist()
    return agent, {"X-Aixion-Agent-Id": agent.id, "X-Aixion-Agent-Token": raw_token}


def _login(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post("/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
def handoff_env(tmp_path, monkeypatch):
    db_path = tmp_path / "handoff_http_test.sqlite3"
    monkeypatch.setenv("AIXION_PROFILE", "test")
    monkeypatch.setenv("AIXION_AUTH_ENABLED", "true")
    monkeypatch.setenv("AIXION_TRUST_ENFORCEMENT", "true")
    monkeypatch.setenv("AIXION_DEV_SESSION_BOOTSTRAP", "false")
    monkeypatch.setenv("AIXION_DB_PATH", str(db_path))

    old_path = store.db_path
    store.db_path = db_path
    store._init_db()
    store.load()

    pw = "HandoffTest!2026#Safe"
    owner_a, ws_a, proj_a = _seed_owner("pk09b-a@aixionlab.com", pw, "Workspace A")
    owner_b, ws_b, proj_b = _seed_owner("pk09b-b@aixionlab.com", pw, "Workspace B")

    with TestClient(app) as client:
        yield {
            "client": client,
            "db_path": db_path,
            "pw": pw,
            "owner_a": owner_a,
            "ws_a": ws_a,
            "proj_a": proj_a,
            "owner_b": owner_b,
            "ws_b": ws_b,
            "proj_b": proj_b,
        }

    store.db_path = old_path


def test_handoff_routes_disabled_by_default_return_404(handoff_env, monkeypatch) -> None:
    monkeypatch.delenv("AIXION_HANDOFF_ROUTES_ENABLED", raising=False)
    client = handoff_env["client"]
    hdrs = _login(client, handoff_env["owner_a"].email, handoff_env["pw"])
    r = client.post(
        "/handoffs",
        headers=hdrs,
        json={
            "project_id": handoff_env["proj_a"].id,
            "story_id": "story_1",
            "task_id": "task_1",
            "source_provider": "ANTIGRAVITY",
            "source_provider_version": "1.6.3",
            "source_session_id": "src_1",
            "target_provider": "CODEX",
            "context_packet_hash": "sha256:11112222333344445555666677778888",
            "source_commit_sha": "f94ddf851493ba1bf6911cd0c616eb43e25cd96e",
            "scoped_objective": "Write harmless marker",
            "allowed_artifacts": ["handoff_result.txt"],
        },
    )
    assert r.status_code == 404
    assert "disabled" in r.json()["detail"].lower()


def test_full_http_handoff_lifecycle_and_security_guards(handoff_env, monkeypatch) -> None:
    monkeypatch.setenv("AIXION_HANDOFF_ROUTES_ENABLED", "true")
    client = handoff_env["client"]
    owner_a = handoff_env["owner_a"]
    ws_a = handoff_env["ws_a"]
    proj_a = handoff_env["proj_a"]
    owner_hdrs = _login(client, owner_a.email, handoff_env["pw"])
    other_hdrs = _login(client, handoff_env["owner_b"].email, handoff_env["pw"])

    _, codex_hdrs = _seed_agent(ws_a.id, proj_a.id, AgentProvider.CODEX, enabled=True)
    _, agy_hdrs = _seed_agent(ws_a.id, proj_a.id, AgentProvider.ANTIGRAVITY, enabled=True)
    _, revoked_hdrs = _seed_agent(ws_a.id, proj_a.id, AgentProvider.CODEX, enabled=False)

    pkt_hash = "sha256:" + hashlib.sha256(b"pk09b-packet").hexdigest()
    src_sha = "f94ddf851493ba1bf6911cd0c616eb43e25cd96e"
    res_hash = "sha256:" + hashlib.sha256(b"PK09B_CODEX_OK").hexdigest()

    # 1. Create handoff
    cr = client.post(
        "/handoffs",
        headers=owner_hdrs,
        json={
            "project_id": proj_a.id,
            "story_id": "story_09b",
            "task_id": "task_09b",
            "source_provider": "ANTIGRAVITY",
            "source_provider_version": "1.6.3",
            "source_session_id": "src_sess_09b",
            "target_provider": "CODEX",
            "context_packet_hash": pkt_hash,
            "source_commit_sha": src_sha,
            "scoped_objective": "Write handoff_result.txt marker",
            "allowed_artifacts": ["handoff_result.txt"],
            "ttl_seconds": 300,
        },
    )
    assert cr.status_code == 201, cr.text
    hid = cr.json()["handoff_id"]
    assert cr.json()["state"] == "PREPARED"
    assert cr.json()["merged"] is False and cr.json()["released"] is False

    # 2. Cross-workspace GET rejected 403; workspace-scoped list hides cross-tenant records
    assert client.get(f"/handoffs/{hid}", headers=other_hdrs).status_code == 403
    lst_a = client.get("/handoffs?state=PREPARED&limit=10&offset=0", headers=owner_hdrs)
    assert lst_a.status_code == 200
    assert lst_a.json()["total"] == 1 and lst_a.json()["handoffs"][0]["handoff_id"] == hid
    lst_b = client.get("/handoffs?state=PREPARED&limit=10&offset=0", headers=other_hdrs)
    assert lst_b.status_code == 200 and lst_b.json()["total"] == 0

    # 3. Revoked agent ack rejected 401
    r_rev = client.post(
        f"/handoffs/{hid}/acknowledge",
        headers=revoked_hdrs,
        json={
            "target_provider_version": "0.167.0",
            "target_session_id": "codex_s1",
            "project_id": proj_a.id,
            "expected_context_packet_hash": pkt_hash,
            "expected_source_commit_sha": src_sha,
        },
    )
    assert r_rev.status_code == 401

    # 4. Wrong target provider rejected 403
    r_wrong = client.post(
        f"/handoffs/{hid}/acknowledge",
        headers=agy_hdrs,
        json={
            "target_provider_version": "1.6.3",
            "target_session_id": "agy_s1",
            "project_id": proj_a.id,
            "expected_context_packet_hash": pkt_hash,
            "expected_source_commit_sha": src_sha,
        },
    )
    assert r_wrong.status_code == 403

    # 5. Stale SHA rejected 409
    r_stale = client.post(
        f"/handoffs/{hid}/acknowledge",
        headers=codex_hdrs,
        json={
            "target_provider_version": "0.167.0",
            "target_session_id": "codex_s1",
            "project_id": proj_a.id,
            "expected_context_packet_hash": pkt_hash,
            "expected_source_commit_sha": "deadbeef",
        },
    )
    assert r_stale.status_code == 409

    # 6. Valid ack -> start -> result -> request-review
    r_ack = client.post(
        f"/handoffs/{hid}/acknowledge",
        headers=codex_hdrs,
        json={
            "target_provider_version": "0.167.0",
            "target_session_id": "codex_s1",
            "project_id": proj_a.id,
            "expected_context_packet_hash": pkt_hash,
            "expected_source_commit_sha": src_sha,
        },
    )
    assert r_ack.status_code == 200 and r_ack.json()["state"] == "TARGET_ACKNOWLEDGED"

    r_start = client.post(
        f"/handoffs/{hid}/start",
        headers=codex_hdrs,
        json={"target_session_id": "codex_s1"},
    )
    assert r_start.status_code == 200 and r_start.json()["state"] == "TARGET_RUNNING"

    r_res = client.post(
        f"/handoffs/{hid}/result",
        headers=codex_hdrs,
        json={
            "target_session_id": "codex_s1",
            "result_summary": "Wrote harmless marker.",
            "result_hash": res_hash,
        },
    )
    assert r_res.status_code == 200 and r_res.json()["state"] == "RESULT_SUBMITTED"

    r_req = client.post(f"/handoffs/{hid}/request-review", headers=owner_hdrs)
    assert r_req.status_code == 200 and r_req.json()["state"] == "HUMAN_REVIEW_PENDING"

    # 7. Provider cannot self-accept (401/403)
    r_self = client.post(
        f"/handoffs/{hid}/decision",
        headers=codex_hdrs,
        json={
            "decision": "ACCEPTED",
            "expected_result_hash": res_hash,
            "expected_source_commit_sha": src_sha,
        },
    )
    assert r_self.status_code in (401, 403)

    # 8. Wrong result hash rejected 409
    r_bad_res = client.post(
        f"/handoffs/{hid}/decision",
        headers=owner_hdrs,
        json={
            "decision": "ACCEPTED",
            "expected_result_hash": "sha256:00000000000000000000000000000000",
            "expected_source_commit_sha": src_sha,
        },
    )
    assert r_bad_res.status_code == 409

    # 9. Valid human decision -> ACCEPTED (not merged/released)
    r_dec = client.post(
        f"/handoffs/{hid}/decision",
        headers=owner_hdrs,
        json={
            "decision": "ACCEPTED",
            "expected_result_hash": res_hash,
            "expected_source_commit_sha": src_sha,
            "note": "Verified disposable marker.",
        },
    )
    assert r_dec.status_code == 200
    assert r_dec.json()["state"] == "ACCEPTED"
    assert r_dec.json()["decided_by"] == owner_a.id
    assert r_dec.json()["merged"] is False and r_dec.json()["released"] is False

    # 10. Duplicate/conflicting decision rejected 409
    r_dup = client.post(
        f"/handoffs/{hid}/decision",
        headers=owner_hdrs,
        json={
            "decision": "REJECTED",
            "expected_result_hash": res_hash,
            "expected_source_commit_sha": src_sha,
        },
    )
    assert r_dup.status_code == 409

    # 11. Event audit trail intact
    r_ev = client.get(f"/handoffs/{hid}/events", headers=owner_hdrs)
    assert r_ev.status_code == 200
    types = [e["event_type"] for e in r_ev.json()["events"]]
    assert types == [
        "handoff.prepared",
        "handoff.target_acknowledged",
        "handoff.target_running",
        "handoff.result_submitted",
        "handoff.human_review_pending",
        "handoff.accepted",
    ]
