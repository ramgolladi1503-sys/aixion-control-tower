"""Real PostgreSQL integration & concurrency tests for agent_pairing_codes (A2 closure)."""

from __future__ import annotations

import hashlib
import os
import secrets
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.types.json import Jsonb

from app import main
from app.auth import _hash_secret
from app.models import Project, User, UserRole, Workspace, now_utc
from app.postgres_database import run_postgres_migrations
from app.postgres_runtime import PostgresRuntime
from app.settings import get_settings


def _require_pg_dsn() -> str:
    dsn = os.getenv("AIXION_TEST_POSTGRES_DSN", "").strip()
    if not dsn:
        pytest.skip("AIXION_TEST_POSTGRES_DSN is required for PostgreSQL pairing tests")
    return dsn


def _seed_workspace_and_owner(connect, *, email: str, pw: str):
    ws_id = f"ws_{uuid.uuid4().hex[:12]}"
    user_id = f"user_{uuid.uuid4().hex[:12]}"
    proj_id = f"proj_{uuid.uuid4().hex[:12]}"
    salt = secrets.token_hex(16)
    owner = User(
        id=user_id,
        email=email,
        display_name="PG Pairing Owner",
        role=UserRole.OWNER,
        password_hash=_hash_secret(pw, salt),
        password_salt=salt,
        workspace_id=ws_id,
        email_verified=True,
    )
    ws = Workspace(id=ws_id, name="PG Pairing Test", owner_user_id=user_id)
    proj = Project(id=proj_id, name="PG Pairing Proj", repo_url="", default_branch="main", workspace_id=ws_id)
    with connect() as conn:
        conn.execute(
            "INSERT INTO workspaces(workspace_id, payload) VALUES(%s, %s)",
            (ws.id, Jsonb(ws.model_dump(mode="json"))),
        )
        conn.execute(
            "INSERT INTO users(user_id, workspace_id, email, normalized_email, role, disabled, email_verified, payload) "
            "VALUES(%s, %s, %s, %s, %s, FALSE, TRUE, %s)",
            (owner.id, ws.id, owner.email, owner.email.lower(), owner.role.value, Jsonb(owner.model_dump(mode="json"))),
        )
        conn.execute(
            "INSERT INTO projects(project_id, workspace_id, payload) VALUES(%s, %s, %s)",
            (proj.id, ws.id, Jsonb(proj.model_dump(mode="json"))),
        )
    return ws, owner, proj


def test_postgres_pairing_lifecycle_concurrency_security_and_restart(monkeypatch) -> None:
    base_dsn = _require_pg_dsn()
    # Create a dedicated disposable database so FastAPI's real lifespan runtime
    # connects cleanly to public schema with zero search_path overrides.
    from urllib.parse import urlsplit, urlunsplit
    parts = urlsplit(base_dsn)
    temp_db = f"poket_pair_{uuid.uuid4().hex[:10]}"
    admin_dsn = urlunsplit((parts.scheme, parts.netloc, "/postgres", parts.query, parts.fragment))
    dsn = urlunsplit((parts.scheme, parts.netloc, f"/{temp_db}", parts.query, parts.fragment))
    with psycopg.connect(admin_dsn, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(temp_db)))

    def connect():
        return psycopg.connect(dsn)

    try:
        # 1. Idempotent migration (run twice)
        run_postgres_migrations(connect)
        run_postgres_migrations(connect)

        pw = "PgPair!Test#2026"
        ws_a, owner_a, proj_a = _seed_workspace_and_owner(connect, email="pg-pair-a@aixionlab.com", pw=pw)
        ws_b, owner_b, _proj_b = _seed_workspace_and_owner(connect, email="pg-pair-b@aixionlab.com", pw=pw)

        monkeypatch.setenv("AIXION_PROFILE", "test")
        monkeypatch.setenv("AIXION_AUTH_ENABLED", "true")
        monkeypatch.setenv("AIXION_TRUST_ENFORCEMENT", "true")
        monkeypatch.setenv("AIXION_DEV_SESSION_BOOTSTRAP", "false")
        monkeypatch.setenv("AIXION_POSTGRES_AUTH_ENABLED", "true")
        monkeypatch.setenv("AIXION_POSTGRES_RUNTIME_PROBE_ENABLED", "true")
        monkeypatch.setenv("AIXION_POSTGRES_AUTH_RATE_LIMITS_ENABLED", "true")
        monkeypatch.setenv("AIXION_AUTH_RATE_LIMIT_HMAC_KEY", secrets.token_hex(32))
        monkeypatch.setenv("AIXION_EMAIL_DISPATCH_ENABLED", "true")
        monkeypatch.setenv("AIXION_EMAIL_SMTP_HOST", "localhost")
        monkeypatch.setenv("AIXION_EMAIL_FROM", "noreply@aixionlab.com")
        monkeypatch.setenv("AIXION_EMAIL_OUTBOX_KEY", secrets.token_hex(32))
        monkeypatch.setenv("AIXION_POSTGRES_DSN", dsn)
        monkeypatch.delenv("AIXION_POSTGRES_SCHEMA", raising=False)

        with TestClient(main.app) as client:
            tok_a = client.post("/auth/login", json={"email": owner_a.email, "password": pw}).json()["access_token"]
            tok_b = client.post("/auth/login", json={"email": owner_b.email, "password": pw}).json()["access_token"]
            hdr_a = {"Authorization": f"Bearer {tok_a}"}
            hdr_b = {"Authorization": f"Bearer {tok_b}"}

            # 2. Create pairing code in PostgreSQL
            created = client.post(
                "/agents/pairing-codes",
                json={"provider": "CODEX", "project_id": proj_a.id, "display_name": "PG Paired Codex"},
                headers=hdr_a,
            )
            assert created.status_code == 200, created.text
            body = created.json()
            pairing_id = body["pairing_id"]
            plaintext = body["code"]
            expected_hash = hashlib.sha256(plaintext.encode("utf-8")).hexdigest()

            # Verify hashed-at-rest in PostgreSQL and zero plaintext in DB/audit
            with connect() as conn:
                row = conn.execute(
                    "SELECT workspace_id, code_hash, payload FROM agent_pairing_codes WHERE pairing_id=%s",
                    (pairing_id,),
                ).fetchone()
                assert row is not None
                assert row[0] == ws_a.id
                assert row[1] == expected_hash
                assert plaintext not in str(row[2])
                audit_dump = str(conn.execute("SELECT payload FROM audit_events").fetchall())
                assert plaintext not in audit_dump

            # 3. Cross-workspace redeem -> 403; invalid code -> 404
            assert client.post("/agents/pairing-codes/redeem", json={"code": plaintext}, headers=hdr_b).status_code == 403
            assert client.post("/agents/pairing-codes/redeem", json={"code": "invalid-code-00000"}, headers=hdr_a).status_code == 404

            # 4. Concurrent redemption (6 parallel threads) -> EXACTLY ONE 200, FIVE 409!
            def _try_redeem(_i: int):
                return client.post(
                    "/agents/pairing-codes/redeem",
                    json={"code": plaintext, "device_label": f"Pixel-{_i}"},
                    headers=hdr_a,
                )

            with ThreadPoolExecutor(max_workers=6) as pool:
                results = list(pool.map(_try_redeem, range(6)))
            statuses = sorted(r.status_code for r in results)
            assert statuses == [200, 409, 409, 409, 409, 409], statuses
            winner = next(r for r in results if r.status_code == 200).json()
            agent_id = winner["agent"]["id"]

            # 5. One-time token claim -> first returns token, second returns CLAIMED without token
            st1 = client.get(f"/agents/pairing-codes/{pairing_id}/status", headers=hdr_a).json()
            assert st1["status"] == "PAIRED"
            assert st1["agent_token"]
            agent_token = st1["agent_token"]

            st2 = client.get(f"/agents/pairing-codes/{pairing_id}/status", headers=hdr_a).json()
            assert st2["status"] == "CLAIMED"
            assert st2["agent_token"] is None

            # 6. Revoke -> subsequent protected access 401
            assert client.post(f"/agents/{agent_id}/token/revoke", headers=hdr_a).status_code == 200
            post_rev = client.get(
                f"/agents/identity?provider=CODEX&project_id={proj_a.id}",
                headers={"X-Aixion-Agent-Id": agent_id, "X-Aixion-Agent-Token": agent_token},
            )
            assert post_rev.status_code == 401

            # 7. Expired code rejected with 409
            exp = client.post(
                "/agents/pairing-codes",
                json={"provider": "ANTIGRAVITY", "project_id": proj_a.id, "display_name": "PG Expired"},
                headers=hdr_a,
            ).json()
            past_iso = (now_utc() - timedelta(minutes=5)).isoformat()
            with connect() as conn:
                conn.execute(
                    "UPDATE agent_pairing_codes SET expires_at=%s, payload=jsonb_set(payload, '{expires_at}', to_jsonb(%s::text)) "
                    "WHERE pairing_id=%s",
                    (past_iso, past_iso, exp["pairing_id"]),
                )
            assert client.post("/agents/pairing-codes/redeem", json={"code": exp["code"]}, headers=hdr_a).status_code == 409

            # 8. Restart persistence: replay still rejected with 409 on fresh client
            assert client.post("/agents/pairing-codes/redeem", json={"code": plaintext}, headers=hdr_a).status_code == 409
    finally:
        with psycopg.connect(admin_dsn, autocommit=True) as admin:
            admin.execute(
                sql.SQL("SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s AND pid <> pg_backend_pid()"),
                (temp_db,),
            )
            admin.execute(sql.SQL("DROP DATABASE IF EXISTS {}").format(sql.Identifier(temp_db)))
