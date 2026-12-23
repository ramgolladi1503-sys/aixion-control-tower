"""Adversarial unit & HTTP tests for PK-10D read-only session discovery & association."""

from __future__ import annotations

import secrets
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.auth import _hash_secret
from app.main import app
from app.models import User, UserRole, Workspace
from app.store import store
from integrations.session_discovery import (
    classify_session_association,
    parse_agy_conversations_table,
)

SAMPLE_AGY_TABLE = """Saved conversations: 2 (total 1.3 MB)
ID                                    SIZE      MODIFIED          STATUS  TITLE
9a21e81e-1111-2222-3333-444455556666  672.0 KB  2026-12-10 21:25  idle    SECRET_PROMPT_TITLE_SHOULD_BE_DROPPED
bad-not-a-uuid                        100 KB    not-a-date        idle    malformed row
"""


def test_parse_agy_table_drops_titles_and_skips_malformed_rows() -> None:
    obs, malformed = parse_agy_conversations_table(SAMPLE_AGY_TABLE)
    assert len(obs) == 1
    assert malformed == 1
    row = obs[0]
    assert row["provider_session_id"] == "9a21e81e-1111-2222-3333-444455556666"
    assert row["association_status"] == "UNASSOCIATED"
    assert row["session_state"] == "DISCOVERED"  # never RUNNING or RESUMABLE_VERIFIED
    assert "SECRET_PROMPT_TITLE" not in str(row)


def test_classify_session_association_strict_boundaries(tmp_path: Path) -> None:
    root = tmp_path / "allowed"
    wt_a = root / "poket"
    wt_b = root / "mahabharata"
    outside = tmp_path / "outside"
    wt_a.mkdir(parents=True)
    wt_b.mkdir(parents=True)
    outside.mkdir(parents=True)

    wts = [
        {"project_id": "proj_poket", "canonical_path": str(wt_a)},
        {"project_id": "proj_maha", "canonical_path": str(wt_b)},
    ]

    # Exact verified match (fixture)
    ok = classify_session_association(
        provider_workspace_path=str(wt_a),
        confirmed_worktrees=wts,
        allowlisted_roots=[str(root)],
    )
    assert ok["association_status"] == "ASSOCIATED_VERIFIED"
    assert ok["project_id"] == "proj_poket"

    # Title-only hint -> AMBIGUOUS (never verified)
    amb = classify_session_association(
        provider_workspace_path=None,
        confirmed_worktrees=wts,
        allowlisted_roots=[str(root)],
        title_only_hint="Working on Poket",
    )
    assert amb["association_status"] == "AMBIGUOUS"
    assert amb["project_id"] is None

    # No path -> UNASSOCIATED
    un = classify_session_association(
        provider_workspace_path=None,
        confirmed_worktrees=wts,
        allowlisted_roots=[str(root)],
    )
    assert un["association_status"] == "UNASSOCIATED"

    # Outside allowlist / symlink escape -> UNASSOCIATED
    esc = classify_session_association(
        provider_workspace_path=str(outside),
        confirmed_worktrees=wts,
        allowlisted_roots=[str(root)],
    )
    assert esc["association_status"] == "UNASSOCIATED"

    # Duplicate project match -> AMBIGUOUS
    dup = classify_session_association(
        provider_workspace_path=str(wt_a),
        confirmed_worktrees=[
            {"project_id": "proj_1", "canonical_path": str(wt_a)},
            {"project_id": "proj_2", "canonical_path": str(wt_a)},
        ],
        allowlisted_roots=[str(root)],
    )
    assert dup["association_status"] == "AMBIGUOUS"


def test_discovery_sessions_http_flag_off_auth_and_isolation(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "sess_http.sqlite3"
    monkeypatch.setenv("AIXION_PROFILE", "test")
    monkeypatch.setenv("AIXION_AUTH_ENABLED", "true")
    monkeypatch.setenv("AIXION_TRUST_ENFORCEMENT", "true")
    monkeypatch.setenv("AIXION_DEV_SESSION_BOOTSTRAP", "false")
    monkeypatch.setenv("AIXION_DB_PATH", str(db_path))

    old_path = store.db_path
    store.db_path = db_path
    store._init_db()
    store.load()

    salt = secrets.token_hex(16)
    pw = "SessTest!2026#Safe"
    u = User(
        id=f"user_{secrets.token_hex(6)}",
        email="sess-a@aixionlab.com",
        display_name="WS A",
        role=UserRole.OWNER,
        password_hash=_hash_secret(pw, salt),
        password_salt=salt,
        email_verified=True,
    )
    ws = Workspace(id=f"ws_{secrets.token_hex(6)}", name="WS A", owner_user_id=u.id)
    u.workspace_id = ws.id
    with store.atomic():
        store.workspaces[ws.id] = ws
        store.users[u.id] = u
        store.persist()

    with TestClient(app) as client:
        hdrs = {"Authorization": f"Bearer {client.post('/auth/login', json={'email': u.email, 'password': pw}).json()['access_token']}"}

        monkeypatch.delenv("AIXION_DISCOVERY_ROUTES_ENABLED", raising=False)
        assert client.get("/discovery/sessions", headers=hdrs).status_code == 404

        monkeypatch.setenv("AIXION_DISCOVERY_ROUTES_ENABLED", "true")
        assert client.get("/discovery/sessions").status_code == 401
        r = client.get("/discovery/sessions", headers=hdrs)
        assert r.status_code == 200
        assert r.json()["associated_verified_count"] == 0
        assert any(p["provider"] == "CODEX" and p["association_status"] == "UNAVAILABLE" for p in r.json()["providers"])

    store.db_path = old_path
