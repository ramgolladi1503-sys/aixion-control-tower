"""Adversarial unit, HTTP, and live safety tests for PK-10A discovery engine."""

from __future__ import annotations

import concurrent.futures
import os
import secrets
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.auth import _hash_secret
from app.main import app
from app.models import User, UserRole, Workspace
from app.store import store
from integrations.project_discovery import (
    DiscoveryError,
    decide_proposal,
    get_confirmed_project_detail,
    list_confirmed_projects,
    normalize_git_remote,
    record_observed_session,
    scan_allowlisted_roots,
)


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True)


def _init_repo(path: Path, remote: str | None = None) -> None:
    path.mkdir(parents=True, exist_ok=True)
    _git(path, "init", "-q", "-b", "main")
    _git(path, "config", "user.email", "test@aixionlab.com")
    _git(path, "config", "user.name", "Test")
    (path / "README.md").write_text("hello\n", encoding="utf-8")
    _git(path, "add", "README.md")
    _git(path, "commit", "-q", "-m", "init")
    if remote:
        _git(path, "remote", "add", "origin", remote)


def test_secret_bearing_and_ssh_remote_normalization() -> None:
    norm, redacted = normalize_git_remote("https://user:supersecret@github.com/org/repo.git")
    assert norm == "github.com/org/repo"
    assert redacted is True
    assert "supersecret" not in norm

    norm2, redacted2 = normalize_git_remote("git@github.com:org/repo.git")
    assert norm2 == "github.com/org/repo"
    assert redacted2 is False


def test_same_repo_two_worktrees_and_same_name_different_repos(tmp_path: Path) -> None:
    db = tmp_path / "disc.sqlite3"
    root = tmp_path / "scan_root"
    root.mkdir()

    # Case (a): Sentinel one repo across two worktrees
    sent_main = root / "sentinel-main"
    _init_repo(sent_main, "https://github.com/ram/sentinel.git")
    sent_wt = root / "sentinel-wt2"
    _git(sent_main, "worktree", "add", "-q", "-b", "feat/x", str(sent_wt))

    # Case (b): Two DIFFERENT repos sharing identical folder basename "app"
    _init_repo(root / "dir_a" / "app", "https://github.com/ram/mahabharata.git")
    _init_repo(root / "dir_b" / "app", "https://github.com/ram/poket.git")

    # Symlink escape outside root
    outside = tmp_path / "outside_secret_repo"
    _init_repo(outside, "https://github.com/ram/secret-outside.git")
    os.symlink(outside, root / "escaped_link")

    res = scan_allowlisted_roots(
        db_path=db, workspace_id="ws_1", actor="owner_1", roots=[str(root)], max_depth=3
    )
    by_repo = {p["repo_identity"]: p for p in res["proposals"]}
    assert "github.com/ram/sentinel" in by_repo
    assert by_repo["github.com/ram/sentinel"]["worktree_count"] == 2
    assert "github.com/ram/mahabharata" in by_repo
    assert "github.com/ram/poket" in by_repo
    assert by_repo["github.com/ram/mahabharata"]["project_id"] != by_repo["github.com/ram/poket"]["project_id"]
    assert "github.com/ram/secret-outside" not in by_repo
    assert any(s["reason"] == "SYMLINK_ESCAPE_SKIPPED" for s in res["skipped"])

    # Unreadable/missing root handled gracefully
    res2 = scan_allowlisted_roots(
        db_path=db, workspace_id="ws_1", actor="owner_1", roots=[str(tmp_path / "does_not_exist")]
    )
    assert any(s["reason"] == "MISSING" for s in res2["skipped"])

    # Confirm Sentinel and record BOTH providers in one workspace
    pid = by_repo["github.com/ram/sentinel"]["proposal_id"]
    conf = decide_proposal(db, pid, workspace_id="ws_1", actor="owner_1", action="CONFIRM")
    assert conf["status"] == "CONFIRMED"

    record_observed_session(
        db_path=db, workspace_id="ws_1", project_id=conf["project_id"],
        provider="ANTIGRAVITY", provider_session_id="agy_1",
        session_state="DISCOVERED", evidence_source="agy_conversations_list", confidence="MEDIUM",
    )
    record_observed_session(
        db_path=db, workspace_id="ws_1", project_id=conf["project_id"],
        provider="CODEX", provider_session_id="codex_1",
        session_state="UNKNOWN", evidence_source="manual_record", confidence="LOW",
    )
    detail = get_confirmed_project_detail(db, conf["project_id"], workspace_id="ws_1")
    assert len(detail["worktrees"]) == 2
    assert len(detail["observed_sessions"]) == 2
    assert {s["provider"] for s in detail["observed_sessions"]} == {"ANTIGRAVITY", "CODEX"}

    # Duplicate/concurrent refresh idempotency
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futs = [
            pool.submit(scan_allowlisted_roots, db_path=db, workspace_id="ws_1", actor="owner_1", roots=[str(root)], max_depth=3)
            for _ in range(2)
        ]
        for f in futs:
            assert f.result()["workspace_id"] == "ws_1"
    assert len(list_confirmed_projects(db, workspace_id="ws_1")) == 1


def _seed_owner(email: str, password: str, name: str):
    salt = secrets.token_hex(16)
    u = User(
        id=f"user_{secrets.token_hex(6)}",
        email=email,
        display_name=name,
        role=UserRole.OWNER,
        password_hash=_hash_secret(password, salt),
        password_salt=salt,
        email_verified=True,
    )
    ws = Workspace(id=f"ws_{secrets.token_hex(6)}", name=name, owner_user_id=u.id)
    u.workspace_id = ws.id
    with store.atomic():
        store.workspaces[ws.id] = ws
        store.users[u.id] = u
        store.persist()
    return u, ws


def test_discovery_http_flag_off_and_cross_workspace_isolation(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "disc_http.sqlite3"
    monkeypatch.setenv("AIXION_PROFILE", "test")
    monkeypatch.setenv("AIXION_AUTH_ENABLED", "true")
    monkeypatch.setenv("AIXION_TRUST_ENFORCEMENT", "true")
    monkeypatch.setenv("AIXION_DEV_SESSION_BOOTSTRAP", "false")
    monkeypatch.setenv("AIXION_DB_PATH", str(db_path))

    old_path = store.db_path
    store.db_path = db_path
    store._init_db()
    store.load()

    pw = "DiscTest!2026#Safe"
    owner_a, _ = _seed_owner("disc-a@aixionlab.com", pw, "WS A")
    owner_b, _ = _seed_owner("disc-b@aixionlab.com", pw, "WS B")

    repo_dir = tmp_path / "roots" / "demo_repo"
    _init_repo(repo_dir, "https://github.com/ram/demo-disc.git")

    with TestClient(app) as client:
        hdrs_a = {"Authorization": f"Bearer {client.post('/auth/login', json={'email': owner_a.email, 'password': pw}).json()['access_token']}"}
        hdrs_b = {"Authorization": f"Bearer {client.post('/auth/login', json={'email': owner_b.email, 'password': pw}).json()['access_token']}"}

        # Flag OFF -> 404
        monkeypatch.delenv("AIXION_DISCOVERY_ROUTES_ENABLED", raising=False)
        assert client.get("/discovery/projects", headers=hdrs_a).status_code == 404

        # Flag ON -> scan, cross-workspace blocked 403, confirm works
        monkeypatch.setenv("AIXION_DISCOVERY_ROUTES_ENABLED", "true")
        assert client.get("/discovery/projects").status_code == 401
        scan_r = client.post("/discovery/scan", headers=hdrs_a, json={"roots": [str(tmp_path / "roots")]})
        assert scan_r.status_code == 200
        prop_id = scan_r.json()["proposals"][0]["proposal_id"]

        assert client.post(f"/discovery/proposals/{prop_id}/confirm", headers=hdrs_b).status_code == 403
        conf_r = client.post(f"/discovery/proposals/{prop_id}/confirm", headers=hdrs_a)
        assert conf_r.status_code == 200 and conf_r.json()["status"] == "CONFIRMED"
        proj_id = conf_r.json()["project_id"]

        assert client.get(f"/discovery/projects/{proj_id}", headers=hdrs_b).status_code == 403
        assert client.get(f"/discovery/projects/{proj_id}", headers=hdrs_a).status_code == 200

    store.db_path = old_path
