from __future__ import annotations

import json
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app import agent_pairing_routes
from app.auth import _hash_secret
from app.main import app
from app.models import Project, User, UserRole, Workspace
from app.store import store


def _seed_owner(email: str, password: str, workspace_name: str) -> tuple[User, Workspace, Project]:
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
    ws = Workspace(
        id=f"ws_{secrets.token_hex(6)}",
        name=workspace_name,
        owner_user_id=user.id,
    )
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


def _login(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post("/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
def pairing_env(tmp_path, monkeypatch):
    db_path = tmp_path / "pairing_test.sqlite3"
    monkeypatch.setenv("AIXION_PROFILE", "test")
    monkeypatch.setenv("AIXION_AUTH_ENABLED", "true")
    monkeypatch.setenv("AIXION_TRUST_ENFORCEMENT", "true")
    monkeypatch.setenv("AIXION_DEV_SESSION_BOOTSTRAP", "false")
    monkeypatch.setenv("AIXION_DB_PATH", str(db_path))

    old_path = store.db_path
    store.db_path = db_path
    store._init_db()
    store.load()
    agent_pairing_routes._ephemeral_tokens.clear()

    pw = "PairingTest!2026#Safe"
    owner_a, ws_a, proj_a = _seed_owner("owner-a@aixionlab.com", pw, "Workspace A")
    owner_b, ws_b, proj_b = _seed_owner("owner-b@aixionlab.com", pw, "Workspace B")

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

    agent_pairing_routes._ephemeral_tokens.clear()
    store.db_path = old_path


def test_pairing_happy_path_one_time_token_and_no_plaintext_persisted(pairing_env):
    client: TestClient = pairing_env["client"]
    auth_a = _login(client, pairing_env["owner_a"].email, pairing_env["pw"])
    proj_a_id = pairing_env["proj_a"].id

    # 1. Mac issues pairing code
    issued = client.post(
        "/agents/pairing-codes",
        json={"provider": "ANTIGRAVITY", "project_id": proj_a_id, "display_name": "Mac Antigravity"},
        headers=auth_a,
    )
    assert issued.status_code == 200, issued.text
    body = issued.json()
    pairing_id = body["pairing_id"]
    code = body["code"]
    assert len(code) >= 24

    # 2. Phone redeems pairing code
    redeemed = client.post(
        "/agents/pairing-codes/redeem",
        json={"code": code, "device_label": "Pixel 10 Pro Fold"},
        headers=auth_a,
    )
    assert redeemed.status_code == 200, redeemed.text
    agent_id = redeemed.json()["agent"]["id"]
    assert redeemed.json()["agent"]["allowed_project_ids"] == [proj_a_id]

    # 3. Mac retrieves one-time credential
    status_1 = client.get(f"/agents/pairing-codes/{pairing_id}/status", headers=auth_a)
    assert status_1.status_code == 200, status_1.text
    assert status_1.json()["status"] == "PAIRED"
    agent_token = status_1.json()["agent_token"]
    assert agent_token

    # 4. Second poll returns NO token (single-use claim)
    status_2 = client.get(f"/agents/pairing-codes/{pairing_id}/status", headers=auth_a)
    assert status_2.status_code == 200, status_2.text
    assert status_2.json()["status"] == "CLAIMED"
    assert status_2.json()["agent_token"] is None

    # 5. Replay redemption returns HTTP 409
    replay = client.post(
        "/agents/pairing-codes/redeem",
        json={"code": code, "device_label": "Attacker Phone"},
        headers=auth_a,
    )
    assert replay.status_code == 409, replay.text

    # 6. Zero plaintext code or agent token persisted in SQLite tables
    with sqlite3.connect(pairing_env["db_path"]) as conn:
        kv_dump = "\n".join(r[0] for r in conn.execute("SELECT payload FROM kv_store").fetchall())
        pair_dump = "\n".join(
            r[0] for r in conn.execute("SELECT payload FROM agent_pairing_codes").fetchall()
        )
    assert code not in kv_dump and code not in pair_dump
    assert agent_token not in kv_dump and agent_token not in pair_dump

    # 7. Revoke paired agent -> token immediately rejected (HTTP 401)
    revoked = client.post(f"/agents/{agent_id}/token/revoke", headers=auth_a)
    assert revoked.status_code == 200, revoked.text
    after_revoke = client.post(
        "/agents/approvals",
        headers={
            "Authorization": f"Bearer {agent_token}",
            "X-Aixion-Protocol-Version": "1",
        },
        json={"project_id": proj_a_id, "title": "Should fail"},
    )
    assert after_revoke.status_code == 401, after_revoke.text


def test_pairing_expired_code_rejected_409(pairing_env):
    client: TestClient = pairing_env["client"]
    auth_a = _login(client, pairing_env["owner_a"].email, pairing_env["pw"])

    issued = client.post(
        "/agents/pairing-codes",
        json={
            "provider": "CODEX",
            "project_id": pairing_env["proj_a"].id,
            "display_name": "Mac Codex",
        },
        headers=auth_a,
    )
    assert issued.status_code == 200, issued.text
    pairing_id = issued.json()["pairing_id"]
    code = issued.json()["code"]

    # Force expiry in DB
    rec = agent_pairing_routes._get_record(pairing_id)
    assert rec is not None
    rec["expires_at"] = (datetime.now(timezone.utc) - timedelta(seconds=5)).isoformat()
    agent_pairing_routes._save_record(rec)

    resp = client.post(
        "/agents/pairing-codes/redeem",
        json={"code": code, "device_label": "Pixel"},
        headers=auth_a,
    )
    assert resp.status_code == 409, resp.text


def test_pairing_cross_workspace_redemption_and_status_rejected_403(pairing_env):
    client: TestClient = pairing_env["client"]
    auth_a = _login(client, pairing_env["owner_a"].email, pairing_env["pw"])
    auth_b = _login(client, pairing_env["owner_b"].email, pairing_env["pw"])

    issued = client.post(
        "/agents/pairing-codes",
        json={
            "provider": "ANTIGRAVITY",
            "project_id": pairing_env["proj_a"].id,
            "display_name": "Mac A",
        },
        headers=auth_a,
    )
    assert issued.status_code == 200, issued.text
    pairing_id = issued.json()["pairing_id"]
    code = issued.json()["code"]

    cross_redeem = client.post(
        "/agents/pairing-codes/redeem",
        json={"code": code, "device_label": "Other Workspace Phone"},
        headers=auth_b,
    )
    assert cross_redeem.status_code == 403, cross_redeem.text

    cross_status = client.get(f"/agents/pairing-codes/{pairing_id}/status", headers=auth_b)
    assert cross_status.status_code == 403, cross_status.text
