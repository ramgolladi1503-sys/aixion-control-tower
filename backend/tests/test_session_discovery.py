"""Adversarial unit & HTTP tests for PK-10D read-only session discovery & association."""

from __future__ import annotations

import json
import os
import secrets
import sqlite3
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
from integrations.project_discovery import _ensure_tables, record_observed_session
from integrations.session_discovery import (
    classify_session_association,
    extract_codex_session_meta_from_file,
    match_cwd_to_confirmed_worktree,
    parse_agy_conversations_table,
    scan_codex_sessions_metadata,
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

        # Explicit opt-in flag OFF -> even include_codex_metadata=true keeps CODEX UNAVAILABLE
        monkeypatch.delenv("AIXION_CODEX_METADATA_SCAN_ENABLED", raising=False)
        rr = client.post("/discovery/sessions/refresh", json={"include_codex_metadata": True}, headers=hdrs)
        assert rr.status_code == 200
        assert any(p["provider"] == "CODEX" and p["association_status"] == "UNAVAILABLE" for p in rr.json()["providers"])

    store.db_path = old_path


def _seed_confirmed_worktree(db_path: Path, workspace_id: str, project_id: str, repo_id: str, path: Path) -> None:
    with sqlite3.connect(db_path) as conn:
        _ensure_tables(conn)
        conn.execute(
            "INSERT OR IGNORE INTO confirmed_projects("
            "project_id, workspace_id, repo_identity, display_name, confirmed_by, confirmed_at, evidence_source"
            ") VALUES(?, ?, ?, ?, 'owner', '2026-12-23T00:00:00Z', 'fixture')",
            (project_id, workspace_id, repo_id, project_id),
        )
        conn.execute(
            "INSERT OR IGNORE INTO discovered_worktrees("
            "worktree_identity, workspace_id, project_id, repo_identity, canonical_path, branch, head_sha, observed_at"
            ") VALUES(?, ?, ?, ?, ?, 'main', 'abc1234', '2026-12-23T00:00:00Z')",
            (f"wt_{project_id}", workspace_id, project_id, repo_id, str(path)),
        )
        conn.commit()


def test_codex_metadata_parser_drops_secrets_and_blocks_unsafe_files(tmp_path: Path) -> None:
    sessions_dir = tmp_path / "sessions"
    sessions_dir.mkdir()
    sessions_real = os.path.realpath(sessions_dir)
    outside = tmp_path / "outside.jsonl"
    outside.write_text('{"type":"session_meta","payload":{"id":"sess_escape_01","cwd":"/tmp"}}\n', encoding="utf-8")

    # 1. Valid header with sensitive base_instructions + sensitive line 2 transcript
    secret_instr = "DUMMY_BASE_INSTRUCTION_SECRET_XYZ_987"
    secret_body = "DUMMY_TRANSCRIPT_PROMPT_SECRET_ABC_654"
    good = sessions_dir / "good.jsonl"
    good.write_text(
        json.dumps({
            "type": "session_meta",
            "timestamp": "2026-12-23T10:00:00Z",
            "payload": {
                "id": "01a2a244-0000-7ea0-8a25-bb54d8c43ca0",
                "cwd": "/Users/madhuram/AixionLab/poket-delivery-wt",
                "cli_version": "0.167.0",
                "base_instructions": {"text": secret_instr},
                "creator_account_id": "ACCT_SECRET_DO_NOT_KEEP",
            },
        }) + "\n" + json.dumps({"type": "response_item", "payload": {"text": secret_body}}) + "\n",
        encoding="utf-8",
    )
    res = extract_codex_session_meta_from_file(good, authorized_root_real=sessions_real)
    assert res["ok"] is True
    assert res["outcome"] == "PARSED"
    assert res["provider_session_id"] == "01a2a244-0000-7ea0-8a25-bb54d8c43ca0"
    assert secret_instr not in str(res)
    assert secret_body not in str(res)
    assert "ACCT_SECRET_DO_NOT_KEEP" not in str(res)

    # 2. Malformed JSON
    bad_json = sessions_dir / "bad.jsonl"
    bad_json.write_text("{not valid json\n", encoding="utf-8")
    assert extract_codex_session_meta_from_file(bad_json, authorized_root_real=sessions_real)["outcome"] == "MALFORMED_JSON"

    # 3. Non-session_meta line 1 (must NOT read line 2 even if line 2 is session_meta)
    wrong_hdr = sessions_dir / "wrong_hdr.jsonl"
    wrong_hdr.write_text(
        json.dumps({"type": "response_item", "payload": {"text": secret_body}}) + "\n"
        + json.dumps({"type": "session_meta", "payload": {"id": "sess_line2_01", "cwd": "/tmp"}}) + "\n",
        encoding="utf-8",
    )
    assert extract_codex_session_meta_from_file(wrong_hdr, authorized_root_real=sessions_real)["outcome"] == "NO_SESSION_META_HEADER"

    # 4. Oversized line 1
    big = sessions_dir / "big.jsonl"
    big.write_text("{" + ("a" * 512) + "}\n", encoding="utf-8")
    assert extract_codex_session_meta_from_file(big, authorized_root_real=sessions_real, max_line_bytes=128)["outcome"] == "OVERSIZED_HEADER"

    # 5. Missing cwd
    no_cwd = sessions_dir / "nocwd.jsonl"
    no_cwd.write_text(json.dumps({"type": "session_meta", "payload": {"id": "sess_nocwd_01"}}) + "\n", encoding="utf-8")
    assert extract_codex_session_meta_from_file(no_cwd, authorized_root_real=sessions_real)["outcome"] == "NO_CWD"

    # 6. Symlink file
    sym = sessions_dir / "sym.jsonl"
    os.symlink(outside, sym)
    assert extract_codex_session_meta_from_file(sym, authorized_root_real=sessions_real)["outcome"] == "SYMLINK_SKIPPED"

    # 7. Hardlink file (st_nlink > 1)
    hl = sessions_dir / "hard.jsonl"
    os.link(good, hl)
    try:
        assert extract_codex_session_meta_from_file(hl, authorized_root_real=sessions_real)["outcome"] == "HARDLINK_SKIPPED"
    finally:
        hl.unlink(missing_ok=True)


def test_codex_cwd_matching_and_scan_isolation_no_secret_leak(tmp_path: Path) -> None:
    allowed = tmp_path / "allowed"
    evil_prefix = tmp_path / "allowed-evil"
    wt_a = allowed / "poket"
    sub_a = wt_a / "backend"
    wt_b = allowed / "other"
    sub_a.mkdir(parents=True)
    wt_b.mkdir(parents=True)
    evil_prefix.mkdir(parents=True)

    wts = [
        {"project_id": "proj_poket", "canonical_path": str(wt_a)},
        {"project_id": "proj_other", "canonical_path": str(wt_b)},
    ]

    # Exact & subdirectory match -> ASSOCIATED_VERIFIED with relative display path only
    exact = match_cwd_to_confirmed_worktree(cwd=str(wt_a), confirmed_worktrees=wts, allowlisted_roots=[str(allowed)])
    assert exact["association_status"] == "ASSOCIATED_VERIFIED"
    assert exact["confidence"] == "EXACT_CANONICAL_WORKTREE"
    assert exact["display_rel_path"] == "poket"

    sub = match_cwd_to_confirmed_worktree(cwd=str(sub_a), confirmed_worktrees=wts, allowlisted_roots=[str(allowed)])
    assert sub["association_status"] == "ASSOCIATED_VERIFIED"
    assert sub["confidence"] == "CONTAINING_CANONICAL_WORKTREE"
    assert sub["display_rel_path"] == "poket/backend"
    assert str(allowed) not in str(sub["display_rel_path"])

    # Prefix collision guard (/allowed-evil must NOT match /allowed)
    ev = match_cwd_to_confirmed_worktree(cwd=str(evil_prefix), confirmed_worktrees=wts, allowlisted_roots=[str(allowed)])
    assert ev["association_status"] == "UNASSOCIATED"
    assert ev["confidence"] == "UNASSOCIATED_OUTSIDE_ALLOWLIST"

    # Tie across two projects -> AMBIGUOUS
    tie = match_cwd_to_confirmed_worktree(
        cwd=str(wt_a),
        confirmed_worktrees=[
            {"project_id": "proj_1", "canonical_path": str(wt_a)},
            {"project_id": "proj_2", "canonical_path": str(wt_a)},
        ],
        allowlisted_roots=[str(allowed)],
    )
    assert tie["association_status"] == "AMBIGUOUS"

    # End-to-end scan into SQLite preserving existing Antigravity UNASSOCIATED row
    db_path = tmp_path / "scan.sqlite3"
    _seed_confirmed_worktree(db_path, "ws_1", "proj_poket", "github.com/org/poket", wt_a)
    record_observed_session(
        db_path=db_path,
        workspace_id="ws_1",
        project_id=None,
        provider="ANTIGRAVITY",
        provider_session_id="9a21e81e-1111-2222-3333-444455556666",
        session_state="DISCOVERED",
        evidence_source="agy_conversations_list",
        confidence="UNASSOCIATED_NO_WORKSPACE_PATH",
        last_observed_at="2026-12-23T09:00:00Z",
    )

    sessions_dir = tmp_path / "codex_sessions"
    sessions_dir.mkdir()
    secret_body = "NEVER_STORE_THIS_CODEX_PROMPT_SECRET_999"
    (sessions_dir / "s1.jsonl").write_text(
        json.dumps({
            "type": "session_meta",
            "payload": {
                "id": "codex-sess-0001-verified",
                "cwd": str(sub_a),
                "timestamp": "2026-12-23T12:00:00Z",
                "base_instructions": {"text": secret_body},
            },
        }) + "\n" + json.dumps({"type": "message", "text": secret_body}) + "\n",
        encoding="utf-8",
    )
    (sessions_dir / "s2.jsonl").write_text(
        json.dumps({
            "type": "session_meta",
            "payload": {"id": "codex-sess-0002-outside", "cwd": str(evil_prefix), "timestamp": "2026-12-23T12:01:00Z"},
        }) + "\n",
        encoding="utf-8",
    )

    r1 = scan_codex_sessions_metadata(
        db_path=db_path,
        workspace_id="ws_1",
        codex_sessions_dir=sessions_dir,
        allowlisted_roots=[str(allowed)],
    )
    assert r1["candidates"] == 2
    assert r1["parsed"] == 2
    assert r1["associated_verified_count"] == 1
    assert r1["unassociated_count"] == 1
    assert r1["by_project"] == {"proj_poket": 1}

    # Idempotent re-scan
    r2 = scan_codex_sessions_metadata(
        db_path=db_path,
        workspace_id="ws_1",
        codex_sessions_dir=sessions_dir,
        allowlisted_roots=[str(allowed)],
    )
    assert r2["associated_verified_count"] == 1

    # Verify DB contents: zero secret, zero absolute cwd, Antigravity row untouched, DISCOVERED state only
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute("SELECT provider, provider_session_id, project_id, session_state FROM discovered_sessions").fetchall()
        raw_dump = str(rows)
    assert secret_body not in raw_dump
    assert str(allowed) not in raw_dump
    assert len(rows) == 3  # 1 AGY + 2 CODEX
    assert all(r[3] == "DISCOVERED" for r in rows)
    assert any(r[0] == "ANTIGRAVITY" and r[2] is None for r in rows)
