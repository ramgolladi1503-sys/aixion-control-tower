from __future__ import annotations

import logging
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import auth_rate_limits, notifications
from app.auth import require_owner
from app.models import AuthUser, DeviceRegistration, User, UserRole, Workspace
from app.store import store


def _make_app(current_user: AuthUser | None) -> TestClient:
    app = FastAPI()
    app.include_router(notifications.router)
    if current_user is not None:
        async def _override_owner():
            if current_user.role != UserRole.OWNER:
                from fastapi import HTTPException
                raise HTTPException(status_code=403, detail="Owner role required")
            return current_user

        app.dependency_overrides[require_owner] = _override_owner
    return TestClient(app)


def _setup_workspace_and_users() -> tuple[Workspace, AuthUser, AuthUser, DeviceRegistration, DeviceRegistration]:
    store.reset()
    ws = Workspace(id="ws_diag", name="Diag Workspace", owner_user_id="owner_diag")
    owner_user = User(
        id="owner_diag",
        email="owner-diag@example.test",
        display_name="Owner",
        role=UserRole.OWNER,
        workspace_id=ws.id,
        password_hash="not-a-hash",
        password_salt="not-a-salt",
    )
    other_user = User(
        id="member_diag",
        email="member-diag@example.test",
        display_name="Member",
        role=UserRole.REVIEWER,
        workspace_id=ws.id,
        password_hash="not-a-hash",
        password_salt="not-a-salt",
    )
    store.workspaces[ws.id] = ws
    store.users[owner_user.id] = owner_user
    store.users[other_user.id] = other_user
    owner_dev = DeviceRegistration(
        id="dev_diag_owner",
        user_id=owner_user.id,
        workspace_id=ws.id,
        token="raw_secret_owner_token_value",
        platform="android",
        app_version="0.1.0",
    )
    other_dev = DeviceRegistration(
        id="dev_diag_other",
        user_id=other_user.id,
        workspace_id=ws.id,
        token="raw_secret_other_token_value",
        platform="android",
        app_version="0.1.0",
    )
    store.device_registrations[owner_dev.id] = owner_dev
    store.device_registrations[other_dev.id] = other_dev
    owner = AuthUser(id=owner_user.id, email=owner_user.email, display_name="Owner", role=UserRole.OWNER, workspace_id=ws.id)
    member = AuthUser(id=other_user.id, email=other_user.email, display_name="Member", role=UserRole.REVIEWER, workspace_id=ws.id)
    return ws, owner, member, owner_dev, other_dev


def test_disabled_by_default_and_invalid_flag_and_production_blocked(monkeypatch) -> None:
    _, owner, _, owner_dev, _ = _setup_workspace_and_users()
    client = _make_app(owner)

    # Absent flag -> 403
    monkeypatch.delenv(notifications.DIAGNOSTIC_PUSH_FLAG, raising=False)
    monkeypatch.setenv("AIXION_PROFILE", "local")
    assert client.post("/notifications/test-push", json={"device_id": owner_dev.id}).status_code == 403

    # Malformed flag -> 403 fail closed
    monkeypatch.setenv(notifications.DIAGNOSTIC_PUSH_FLAG, "maybe")
    assert client.post("/notifications/test-push", json={"device_id": owner_dev.id}).status_code == 403

    # Production profile -> 403 even when flag is true
    monkeypatch.setenv(notifications.DIAGNOSTIC_PUSH_FLAG, "true")
    monkeypatch.setenv("AIXION_PROFILE", "production")
    assert client.post("/notifications/test-push", json={"device_id": owner_dev.id}).status_code == 403


def test_auth_401_and_non_owner_403(monkeypatch) -> None:
    _, _, member, owner_dev, _ = _setup_workspace_and_users()
    monkeypatch.setenv("AIXION_PROFILE", "local")
    monkeypatch.setenv(notifications.DIAGNOSTIC_PUSH_FLAG, "true")

    # Unauthenticated -> 401
    unauth_client = _make_app(None)
    assert unauth_client.post("/notifications/test-push", json={"device_id": owner_dev.id}).status_code == 401

    # Authenticated non-owner -> 403
    member_client = _make_app(member)
    assert member_client.post("/notifications/test-push", json={"device_id": owner_dev.id}).status_code == 403


def test_rejects_unowned_missing_and_extra_fields(monkeypatch) -> None:
    _, owner, _, owner_dev, other_dev = _setup_workspace_and_users()
    monkeypatch.setenv("AIXION_PROFILE", "local")
    monkeypatch.setenv(notifications.DIAGNOSTIC_PUSH_FLAG, "true")
    client = _make_app(owner)

    # Extra fields / raw token / arbitrary title rejected (422)
    assert client.post(
        "/notifications/test-push",
        json={"device_id": owner_dev.id, "token": "evil"},
    ).status_code == 422
    assert client.post(
        "/notifications/test-push",
        json={"device_id": owner_dev.id, "title": "spoof"},
    ).status_code == 422

    # Unowned device ID -> 404
    assert client.post("/notifications/test-push", json={"device_id": other_dev.id}).status_code == 404
    # Missing device ID -> 404
    assert client.post("/notifications/test-push", json={"device_id": "dev_missing"}).status_code == 404


def test_success_is_non_actionable_with_zero_side_effects_and_no_secret_leak(monkeypatch, caplog) -> None:
    _, owner, _, owner_dev, _ = _setup_workspace_and_users()
    monkeypatch.setenv("AIXION_PROFILE", "local")
    monkeypatch.setenv(notifications.DIAGNOSTIC_PUSH_FLAG, "true")
    client = _make_app(owner)

    captured: list[dict] = []

    def fake_send(**kwargs):
        captured.append(kwargs)
        return None

    with (
        caplog.at_level(logging.DEBUG),
        patch.object(notifications, "_send_fcm_to_token", side_effect=fake_send),
    ):
        resp = client.post("/notifications/test-push", json={"device_id": owner_dev.id})

    assert resp.status_code == 200
    body = resp.json()
    assert body["provider_status"] == "PROVIDER_ACCEPTED"
    assert body["handset_delivery_confirmed"] is False
    assert body["device_invalidated"] is False
    assert body["error_category"] is None
    assert body["device_id"] == owner_dev.id
    assert body["correlation_id"].startswith("diag_")

    # Single device only (no fan-out)
    assert len(captured) == 1
    sent = captured[0]
    assert sent["title"] == "Poket staging diagnostic"
    assert sent["body"] == "Test notification — no action required"
    assert sent["data"]["entity_type"] == "diagnostic_test"
    assert sent["data"]["notification_kind"] == "DIAGNOSTIC_TEST"

    # Zero approval/notification side effects
    assert len(store.approval_requests) == 0
    assert len(store.notifications) == 0
    assert len(store.agent_tasks) == 0

    # No raw token leaked in response or logs
    assert "raw_secret_owner_token_value" not in resp.text
    assert "raw_secret_owner_token_value" not in caplog.text


def test_rate_limit_per_device_and_owner_daily_cap(monkeypatch) -> None:
    _, owner, _, owner_dev, _ = _setup_workspace_and_users()
    monkeypatch.setenv("AIXION_PROFILE", "local")
    monkeypatch.setenv(notifications.DIAGNOSTIC_PUSH_FLAG, "true")
    client = _make_app(owner)

    with patch.object(notifications, "_send_fcm_to_token", return_value=None):
        first = client.post("/notifications/test-push", json={"device_id": owner_dev.id})
        second = client.post("/notifications/test-push", json={"device_id": owner_dev.id})

    assert first.status_code == 200
    assert second.status_code == 429
    assert "Retry-After" in second.headers
    assert "raw_secret_owner_token_value" not in second.text

    # Also test daily cap by mocking per-device limiter allowed and exhausting daily
    with patch.object(auth_rate_limits, "_bucket_hash", wraps=auth_rate_limits._bucket_hash):
        for i in range(5):
            dev = DeviceRegistration(
                id=f"dev_daily_{i}",
                user_id=owner.id,
                workspace_id=owner.workspace_id,
                token=f"tok_daily_{i}",
                platform="android",
                app_version="0.1.0",
            )
            store.device_registrations[dev.id] = dev
        with patch.object(notifications, "_send_fcm_to_token", return_value=None):
            # Already consumed 1 slot above -> 4 more succeed, 5th hits daily cap
            statuses = [
                client.post("/notifications/test-push", json={"device_id": f"dev_daily_{i}"}).status_code
                for i in range(5)
            ]
        assert statuses == [200, 200, 200, 200, 429]


def test_unregistered_compare_and_delete_vs_ambiguous_and_rotated(monkeypatch) -> None:
    _, owner, _, owner_dev, _ = _setup_workspace_and_users()
    monkeypatch.setenv("AIXION_PROFILE", "local")
    monkeypatch.setenv(notifications.DIAGNOSTIC_PUSH_FLAG, "true")
    client = _make_app(owner)

    # 1. Bare 404 must NOT purge
    with patch.object(notifications, "_send_fcm_to_token", return_value="FCM_ERROR_404"):
        r1 = client.post("/notifications/test-push", json={"device_id": owner_dev.id})
    assert r1.status_code == 200
    assert r1.json()["provider_status"] == "FAILED"
    assert r1.json()["error_category"] == "FCM_ERROR_404"
    assert r1.json()["device_invalidated"] is False
    assert owner_dev.id in store.device_registrations

    # 2. Rotated token during in-flight UNREGISTERED must NOT purge healthy rotated token
    dev_rot = DeviceRegistration(
        id="dev_diag_rot",
        user_id=owner.id,
        workspace_id=owner.workspace_id,
        token="old_token_rot",
        platform="android",
        app_version="0.1.0",
    )
    store.device_registrations[dev_rot.id] = dev_rot

    def rotate_then_unreg(**kwargs):
        store.device_registrations[dev_rot.id].token = "new_healthy_token"
        return "FCM_TOKEN_UNREGISTERED"

    with patch.object(notifications, "_send_fcm_to_token", side_effect=rotate_then_unreg):
        r2 = client.post("/notifications/test-push", json={"device_id": dev_rot.id})
    assert r2.status_code == 200
    assert r2.json()["device_invalidated"] is False
    assert store.device_registrations[dev_rot.id].token == "new_healthy_token"

    # 3. Matching token with structured UNREGISTERED -> purged + audited
    dev_stale = DeviceRegistration(
        id="dev_diag_stale",
        user_id=owner.id,
        workspace_id=owner.workspace_id,
        token="confirmed_stale_token",
        platform="android",
        app_version="0.1.0",
    )
    store.device_registrations[dev_stale.id] = dev_stale
    with patch.object(notifications, "_send_fcm_to_token", return_value="FCM_TOKEN_UNREGISTERED"):
        r3 = client.post("/notifications/test-push", json={"device_id": dev_stale.id})
    assert r3.status_code == 200
    assert r3.json()["device_invalidated"] is True
    assert r3.json()["error_category"] == "FCM_TOKEN_UNREGISTERED"
    assert dev_stale.id not in store.device_registrations
    assert any(
        a.event_type == "notification.device_token_invalidated" and a.entity_id == dev_stale.id
        for a in store.audit_events
    )
