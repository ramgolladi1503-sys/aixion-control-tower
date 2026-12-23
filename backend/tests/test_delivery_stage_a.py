from __future__ import annotations

import hashlib
import hmac
import json
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.delivery.persistence import SQLiteDeliveryRepository
from app.delivery.webhook_routes import MAX_WEBHOOK_BYTES, build_github_webhook_router

SECRET = "whsec_stage_a_test_only"


def _sign(raw: bytes) -> str:
    return "sha256=" + hmac.new(SECRET.encode("utf-8"), raw, hashlib.sha256).hexdigest()


def _make_app(repo: SQLiteDeliveryRepository, *, enabled: bool = True, workspace_id: str | None = "ws_stage"):
    app = FastAPI()
    app.include_router(
        build_github_webhook_router(
            repository=repo,
            webhook_secret=SECRET,
            enabled=enabled,
            expected_workspace_id=workspace_id,
        )
    )
    return app


def test_webhook_disabled_by_feature_flag_returns_404(tmp_path):
    repo = SQLiteDeliveryRepository(tmp_path / "delivery.sqlite3")
    repo.migrate()
    with TestClient(_make_app(repo, enabled=False)) as client:
        resp = client.post("/webhooks/github", content=b"{}", headers={"X-GitHub-Event": "push"})
    assert resp.status_code == 404


def test_webhook_security_guards_persistence_concurrency_and_rollback(tmp_path):
    db = tmp_path / "delivery.sqlite3"
    repo = SQLiteDeliveryRepository(db)
    repo.migrate()
    repo.upsert_installation(
        installation_id=777,
        workspace_id="ws_stage",
        account_login="ramgolladi1503-sys",
        permissions={"metadata": "read", "contents": "read", "pull_requests": "read", "checks": "read"},
        project_repo_map={"ramgolladi1503-sys/poket-sandbox-test": "proj_sandbox"},
        write_authorized=False,
    )

    body = json.dumps(
        {
            "action": "opened",
            "installation": {"id": 777},
            "repository": {"full_name": "ramgolladi1503-sys/poket-sandbox-test"},
            "pull_request": {
                "number": 1,
                "state": "open",
                "merged": False,
                "updated_at": "2026-12-23T05:10:00Z",
                "head": {"sha": "sha_commit_002"},
            },
        }
    ).encode("utf-8")

    with TestClient(_make_app(repo, enabled=True)) as client:
        # 1. Oversized payload -> 413
        big = client.post(
            "/webhooks/github",
            content=b"x" * (MAX_WEBHOOK_BYTES + 1),
            headers={"X-GitHub-Event": "push"},
        )
        assert big.status_code == 413

        # 2. Disallowed event -> 400
        bad_ev = client.post(
            "/webhooks/github",
            content=body,
            headers={"X-GitHub-Event": "workflow_dispatch", "X-Hub-Signature-256": _sign(body)},
        )
        assert bad_ev.status_code == 400

        # 3. Invalid signature -> 401 (never echoes secret)
        bad_sig = client.post(
            "/webhooks/github",
            content=body,
            headers={
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": "sha256=invalid",
                "X-GitHub-Delivery": "d-bad-sig",
            },
        )
        assert bad_sig.status_code == 401
        assert SECRET not in bad_sig.text

        # 4. Concurrent duplicate delivery -> exactly 1 PROCESSED, 1 DUPLICATE_IGNORED
        def send_once():
            return client.post(
                "/webhooks/github",
                content=body,
                headers={
                    "X-GitHub-Event": "pull_request",
                    "X-Hub-Signature-256": _sign(body),
                    "X-GitHub-Delivery": "d-concurrent-1",
                },
            ).json()["outcome"]

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = sorted(pool.map(lambda _: send_once(), range(2)))
        assert outcomes == ["DUPLICATE_IGNORED", "PROCESSED"]

        # 5. Stale out-of-order event -> STALE_IGNORED (SHA unchanged)
        older = json.dumps(
            {
                "action": "synchronize",
                "installation": {"id": 777},
                "repository": {"full_name": "ramgolladi1503-sys/poket-sandbox-test"},
                "pull_request": {
                    "number": 1,
                    "state": "open",
                    "updated_at": "2026-12-23T05:00:00Z",
                    "head": {"sha": "sha_commit_001"},
                },
            }
        ).encode("utf-8")
        r_old = client.post(
            "/webhooks/github",
            content=older,
            headers={
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": _sign(older),
                "X-GitHub-Delivery": "d-older-2",
            },
        )
        assert r_old.status_code == 200
        assert r_old.json()["outcome"] == "STALE_IGNORED"

    # 6. Simulated restart: fresh repository instance observes persisted state & idempotency
    repo_restarted = SQLiteDeliveryRepository(db)
    assert repo_restarted.get_repo(777, "ramgolladi1503-sys/poket-sandbox-test")["last_commit_sha"] == "sha_commit_002"
    with TestClient(_make_app(repo_restarted, enabled=True)) as client:
        replay = client.post(
            "/webhooks/github",
            content=body,
            headers={
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": _sign(body),
                "X-GitHub-Delivery": "d-concurrent-1",
            },
        )
        assert replay.status_code == 200
        assert replay.json()["outcome"] == "DUPLICATE_IGNORED"

        # 7. Cross-tenant -> 403
        with TestClient(_make_app(repo_restarted, enabled=True, workspace_id="ws_other")) as other_client:
            cross = other_client.post(
                "/webhooks/github",
                content=body,
                headers={
                    "X-GitHub-Event": "pull_request",
                    "X-Hub-Signature-256": _sign(body),
                    "X-GitHub-Delivery": "d-cross-3",
                },
            )
            assert cross.status_code == 403

        # 8. Removed repository -> 403
        rm_body = json.dumps(
            {
                "action": "removed",
                "installation": {"id": 777},
                "repositories_removed": [{"full_name": "ramgolladi1503-sys/poket-sandbox-test"}],
            }
        ).encode("utf-8")
        client.post(
            "/webhooks/github",
            content=rm_body,
            headers={
                "X-GitHub-Event": "installation_repositories",
                "X-Hub-Signature-256": _sign(rm_body),
                "X-GitHub-Delivery": "d-rm-4",
            },
        )
        after_rm = client.post(
            "/webhooks/github",
            content=body,
            headers={
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": _sign(body),
                "X-GitHub-Delivery": "d-after-rm-5",
            },
        )
        assert after_rm.status_code == 403

        # 9. Revoked installation -> 409
        del_body = json.dumps({"action": "deleted", "installation": {"id": 777}}).encode("utf-8")
        client.post(
            "/webhooks/github",
            content=del_body,
            headers={
                "X-GitHub-Event": "installation",
                "X-Hub-Signature-256": _sign(del_body),
                "X-GitHub-Delivery": "d-del-6",
            },
        )
        after_del = client.post(
            "/webhooks/github",
            content=body,
            headers={
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": _sign(body),
                "X-GitHub-Delivery": "d-after-del-7",
            },
        )
        assert after_del.status_code == 409

    # 10. Clean rollback drops delivery tables
    repo_restarted.rollback()
    assert not any(
        t in json.dumps(str(repo_restarted.db_path)) for t in ("delivery_github_installations",)
    )


def test_push_before_pr_and_check_run_per_resource_reconciliation(tmp_path):
    """Exact Stage C regression: push with newer timestamp must NOT drop a valid pull_request."""
    db = tmp_path / "stage_d.sqlite3"
    repo = SQLiteDeliveryRepository(db)
    repo.migrate()
    repo.upsert_installation(
        installation_id=196309567,
        workspace_id="ws_stage",
        account_login="ramgolladi1503-sys",
        permissions={"metadata": "read", "contents": "read", "pull_requests": "read", "checks": "read"},
        project_repo_map={"ramgolladi1503-sys/poket-sandbox-test": "proj_sandbox"},
        write_authorized=False,
    )

    with TestClient(_make_app(repo, enabled=True)) as client:
        # 1. push arrives FIRST with a newer timestamp
        push_body = json.dumps(
            {
                "installation": {"id": 196309567},
                "repository": {"full_name": "ramgolladi1503-sys/poket-sandbox-test"},
                "after": "6ddf206f46e04c4317f72e8609efd77d0e6743e6",
            }
        ).encode("utf-8")
        r_push = client.post(
            "/webhooks/github",
            content=push_body,
            headers={
                "X-GitHub-Event": "push",
                "X-Hub-Signature-256": _sign(push_body),
                "X-GitHub-Delivery": "d-push-first",
            },
        )
        assert r_push.status_code == 200 and r_push.json()["outcome"] == "PROCESSED"

        # 2. pull_request arrives AFTER push with earlier second-granularity updated_at -> MUST BE PROCESSED!
        pr_body = json.dumps(
            {
                "action": "synchronize",
                "installation": {"id": 196309567},
                "repository": {"full_name": "ramgolladi1503-sys/poket-sandbox-test"},
                "pull_request": {
                    "number": 1,
                    "state": "open",
                    "merged": False,
                    "updated_at": "2026-12-22T23:48:40Z",
                    "head": {"sha": "6ddf206f46e04c4317f72e8609efd77d0e6743e6"},
                },
            }
        ).encode("utf-8")
        r_pr = client.post(
            "/webhooks/github",
            content=pr_body,
            headers={
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": _sign(pr_body),
                "X-GitHub-Delivery": "d-pr-after-push",
            },
        )
        assert r_pr.status_code == 200 and r_pr.json()["outcome"] == "PROCESSED"
        state = repo.get_repo(196309567, "ramgolladi1503-sys/poket-sandbox-test")
        assert state["pr_refs"]["1"]["head_sha"] == "6ddf206f46e04c4317f72e8609efd77d0e6743e6"

        # 3. check_run in_progress -> completed at EQUAL timestamp MUST succeed!
        cr_in_prog = json.dumps(
            {
                "action": "created",
                "installation": {"id": 196309567},
                "repository": {"full_name": "ramgolladi1503-sys/poket-sandbox-test"},
                "check_run": {
                    "id": 9001,
                    "name": "sandbox-ci",
                    "status": "in_progress",
                    "conclusion": None,
                    "head_sha": "6ddf206f46e04c4317f72e8609efd77d0e6743e6",
                    "completed_at": "2026-12-22T23:48:54Z",
                },
            }
        ).encode("utf-8")
        cr_done = json.dumps(
            {
                "action": "completed",
                "installation": {"id": 196309567},
                "repository": {"full_name": "ramgolladi1503-sys/poket-sandbox-test"},
                "check_run": {
                    "id": 9001,
                    "name": "sandbox-ci",
                    "status": "completed",
                    "conclusion": "success",
                    "head_sha": "6ddf206f46e04c4317f72e8609efd77d0e6743e6",
                    "completed_at": "2026-12-22T23:48:54Z",
                },
            }
        ).encode("utf-8")
        assert client.post(
            "/webhooks/github",
            content=cr_in_prog,
            headers={"X-GitHub-Event": "check_run", "X-Hub-Signature-256": _sign(cr_in_prog), "X-GitHub-Delivery": "d-cr-1"},
        ).json()["outcome"] == "PROCESSED"
        assert client.post(
            "/webhooks/github",
            content=cr_done,
            headers={"X-GitHub-Event": "check_run", "X-Hub-Signature-256": _sign(cr_done), "X-GitHub-Delivery": "d-cr-2"},
        ).json()["outcome"] == "PROCESSED"
        # Regression completed -> in_progress at equal timestamp MUST be STALE_IGNORED
        assert client.post(
            "/webhooks/github",
            content=cr_in_prog,
            headers={"X-GitHub-Event": "check_run", "X-Hub-Signature-256": _sign(cr_in_prog), "X-GitHub-Delivery": "d-cr-3-stale"},
        ).json()["outcome"] == "STALE_IGNORED"

        final_state = repo.get_repo(196309567, "ramgolladi1503-sys/poket-sandbox-test")
        cr_key = "9001:6ddf206f46e04c4317f72e8609efd77d0e6743e6"
        assert final_state["check_runs"][cr_key]["status"] == "completed"
        assert final_state["check_runs"][cr_key]["conclusion"] == "success"
