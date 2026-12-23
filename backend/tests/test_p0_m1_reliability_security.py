"""P0-M1 Vertical Slice 1: Reliability (A5) & Security (A6) Executable Tests.

Verifies fail-closed behavior for:
  (a) Pixel offline until approval expires -> EXPIRED, late/conflicting 409.
  (b) Restart while approval is pending -> persisted state survives reload,
      valid decision succeeds once, duplicate/conflicting replay returns 409.
  (c) Unauthenticated 401, revoked agent token 401, stale fingerprint 409.
  (d) Cross-workspace isolation -> workspace B cannot read or decide workspace A.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient

from app.main import app
from app.models import ApprovalStatus
from app.store import store


def _register_verified_owner(client: TestClient, email: str, password: str, workspace: str) -> tuple[str, str]:
    reg = client.post(
        "/auth/register",
        json={
            "email": email,
            "password": password,
            "display_name": f"Owner {workspace}",
            "workspace_name": workspace,
        },
    )
    assert reg.status_code == 200, reg.text
    for user in store.users.values():
        if user.email == email:
            user.email_verified = True
            ws_id = user.workspace_id
            break
    else:
        raise AssertionError(f"User {email} missing after register")
    store.persist()
    login = client.post("/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    return login.json()["access_token"], ws_id


def _create_project_and_agent(client: TestClient, owner_token: str) -> tuple[str, str, str]:
    headers = {"Authorization": f"Bearer {owner_token}"}
    proj = client.post(
        "/projects",
        json={"name": "P0-M1 Test Project", "description": "Disposable A5/A6 slice"},
        headers=headers,
    )
    assert proj.status_code in (200, 201), proj.text
    project_id = proj.json()["id"]

    agent = client.post(
        "/agents",
        json={
            "provider": "ANTIGRAVITY",
            "display_name": "P0-M1 Agy Agent",
            "allowed_project_ids": [project_id],
            "allowed_actions": [
                "CREATE_APPROVAL",
                "READ_APPROVAL_DECISION",
                "CONSUME_APPROVAL_DECISION",
                "EXPIRE_OWN_APPROVAL",
            ],
        },
        headers=headers,
    )
    assert agent.status_code in (200, 201), agent.text
    agent_id = agent.json()["id"] if "id" in agent.json() else agent.json()["agent"]["id"]

    rot = client.post(f"/agents/{agent_id}/token/rotate", json={}, headers=headers)
    assert rot.status_code == 200, rot.text
    return project_id, agent_id, rot.json()["agent_token"]


def _create_agent_approval(client: TestClient, agent_id: str, agent_token: str, project_id: str, invocation_id: str) -> dict:
    resp = client.post(
        "/agents/approvals",
        json={
            "project_id": project_id,
            "title": "Antigravity approval: write_file",
            "summary": "Write disposable marker inside isolated workspace",
            "target_branch": "feat/poket-p0-m1-remote-control-tower",
            "files": [
                {
                    "path": "docs/disposable_marker.txt",
                    "change_type": "create",
                    "diff": "+p0-m1 disposable marker\n",
                    "new_content": "p0-m1 disposable marker\n",
                }
            ],
            "source_invocation_id": invocation_id,
            "risk_level": "MEDIUM",
            "ttl_seconds": 60,
        },
        headers={
            "X-Aixion-Agent-Id": agent_id,
            "X-Aixion-Agent-Token": agent_token,
        },
    )
    assert resp.status_code in (200, 201), resp.text
    return resp.json()


def test_p0_m1_offline_until_expiry_and_security_invariants():
    client = TestClient(app)
    owner_a, _ = _register_verified_owner(client, "p0m1-a@aixionlab.com", "P0m1!OwnerA#2026", "WS A")
    owner_b, _ = _register_verified_owner(client, "p0m1-b@aixionlab.com", "P0m1!OwnerB#2026", "WS B")
    project_id, agent_id, agent_token = _create_project_and_agent(client, owner_a)

    # Unauthenticated fails closed (401)
    assert client.get("/approvals").status_code == 401

    created = _create_agent_approval(client, agent_id, agent_token, project_id, "inv-p0m1-expiry-001")
    aid = created["id"]
    fp = created["review_fingerprint"]

    # Cross-workspace isolation: owner B cannot read or decide WS A's approval
    assert client.get(f"/approvals/{aid}", headers={"Authorization": f"Bearer {owner_b}"}).status_code in (403, 404)
    assert client.post(
        f"/approvals/{aid}/decision",
        json={"decision": "APPROVE", "reason": "cross-ws attempt", "review_fingerprint": fp},
        headers={"Authorization": f"Bearer {owner_b}"},
    ).status_code in (403, 404)

    # Stale fingerprint rejected (409)
    stale = client.post(
        f"/approvals/{aid}/decision",
        json={"decision": "APPROVE", "reason": "stale fp", "review_fingerprint": "sha256:review-v1:" + "0" * 64},
        headers={"Authorization": f"Bearer {owner_a}"},
    )
    assert stale.status_code == 409, stale.text

    # Simulate Pixel offline until approval expires
    record = store.approval_requests[aid]
    record.expires_at = datetime.now(timezone.utc) - timedelta(seconds=5)
    record.status = ApprovalStatus.EXPIRED
    store.persist()

    # Late approve & conflicting deny both fail closed (409)
    for decision in ("APPROVE", "DENY"):
        r = client.post(
            f"/approvals/{aid}/decision",
            json={"decision": decision, "reason": "after expiry", "review_fingerprint": fp},
            headers={"Authorization": f"Bearer {owner_a}"},
        )
        assert r.status_code == 409, (decision, r.status_code, r.text)

    # Revoke agent token -> subsequent probe returns 401
    rev = client.post(f"/agents/{agent_id}/token/revoke", json={}, headers={"Authorization": f"Bearer {owner_a}"})
    assert rev.status_code == 200, rev.text
    probe = client.get(
        f"/agents/approvals/{aid}/decision",
        headers={
            "X-Aixion-Agent-Id": agent_id,
            "X-Aixion-Agent-Token": agent_token,
        },
    )
    assert probe.status_code == 401, probe.text


def test_p0_m1_restart_recovery_while_pending_and_single_decision():
    client = TestClient(app)
    owner, _ = _register_verified_owner(client, "p0m1-r@aixionlab.com", "P0m1!Restart#2026", "WS Restart")
    project_id, agent_id, agent_token = _create_project_and_agent(client, owner)

    created = _create_agent_approval(client, agent_id, agent_token, project_id, "inv-p0m1-restart-001")
    aid = created["id"]
    fp = created["review_fingerprint"]
    assert created["status"] == "PENDING_REVIEW"

    # Persist and reload store to simulate process restart while approval is pending
    store.persist()
    store.load()

    reloaded = client.get(f"/approvals/{aid}", headers={"Authorization": f"Bearer {owner}"})
    assert reloaded.status_code == 200, reloaded.text
    assert reloaded.json()["status"] == "PENDING_REVIEW"
    assert reloaded.json()["review_fingerprint"] == fp

    # Single valid decision succeeds
    dec = client.post(
        f"/approvals/{aid}/decision",
        json={"decision": "APPROVE", "reason": "post-restart approve", "review_fingerprint": fp},
        headers={"Authorization": f"Bearer {owner}"},
    )
    assert dec.status_code == 200, dec.text
    assert dec.json()["status"] == "APPROVED"

    # Duplicate replay & conflicting deny return 409
    assert client.post(
        f"/approvals/{aid}/decision",
        json={"decision": "APPROVE", "reason": "replay", "review_fingerprint": fp},
        headers={"Authorization": f"Bearer {owner}"},
    ).status_code == 409
    assert client.post(
        f"/approvals/{aid}/decision",
        json={"decision": "DENY", "reason": "conflict", "review_fingerprint": fp},
        headers={"Authorization": f"Bearer {owner}"},
    ).status_code == 409
