from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import httpx

from app import notifications
from app.models import (
    ApprovalRequest,
    ApprovalStatus,
    DeviceRegistration,
    Notification,
    RiskAssessment,
    RiskLevel,
    User,
    UserRole,
)
from app.store import store


def _fcm_response(status_code: int, body: dict | None = None) -> httpx.Response:
    req = httpx.Request("POST", "https://fcm.googleapis.com/v1/projects/test/messages:send")
    if body is None:
        return httpx.Response(status_code, request=req, text="not-json")
    return httpx.Response(status_code, request=req, json=body)


def _setup_user_and_devices(tokens: list[str]) -> tuple[User, list[DeviceRegistration]]:
    user = User(
        id="user_v155",
        email="v155-test@example.com",
        display_name="V155 Test",
        role=UserRole.OWNER,
        workspace_id="ws_v155",
        password_hash="not-a-real-hash",
        password_salt="not-a-real-salt",
    )
    store.users[user.id] = user
    devices: list[DeviceRegistration] = []
    for idx, tok in enumerate(tokens):
        dev = DeviceRegistration(
            id=f"dev_v155_{idx}",
            user_id=user.id,
            workspace_id=user.workspace_id,
            token=tok,
            platform="android",
            app_version="0.1.0",
        )
        store.device_registrations[dev.id] = dev
        devices.append(dev)
    return user, devices


def _clear_v155_state() -> None:
    store.device_registrations = {
        k: v for k, v in store.device_registrations.items() if not k.startswith("dev_v155_")
    }
    store.notifications = {
        k: v for k, v in store.notifications.items() if not k.startswith("notif_v155_")
    }
    store.approval_requests = {
        k: v for k, v in store.approval_requests.items() if not k.startswith("appr_v155_")
    }
    store.users.pop("user_v155", None)


def test_classify_fcm_v1_structured_errors() -> None:
    unreg = _fcm_response(
        404,
        {
            "error": {
                "code": 404,
                "status": "NOT_FOUND",
                "details": [
                    {
                        "@type": "type.googleapis.com/google.firebase.fcm.v1.FcmError",
                        "errorCode": "UNREGISTERED",
                    }
                ],
            }
        },
    )
    bare_404 = _fcm_response(404, {"error": {"code": 404, "status": "NOT_FOUND"}})
    mismatch = _fcm_response(
        403,
        {
            "error": {
                "code": 403,
                "status": "PERMISSION_DENIED",
                "details": [
                    {
                        "@type": "type.googleapis.com/google.firebase.fcm.v1.FcmError",
                        "errorCode": "SENDER_ID_MISMATCH",
                    }
                ],
            }
        },
    )
    quota = _fcm_response(
        429,
        {
            "error": {
                "code": 429,
                "status": "RESOURCE_EXHAUSTED",
                "details": [
                    {
                        "@type": "type.googleapis.com/google.firebase.fcm.v1.FcmError",
                        "errorCode": "QUOTA_EXCEEDED",
                    }
                ],
            }
        },
    )
    unavailable = _fcm_response(503, {"error": {"code": 503, "status": "UNAVAILABLE"}})

    assert notifications._classify_fcm_error_response(unreg) == "FCM_TOKEN_UNREGISTERED"
    assert notifications._classify_fcm_error_response(bare_404) == "FCM_ERROR_404"
    assert notifications._classify_fcm_error_response(mismatch) == "FCM_SENDER_ID_MISMATCH"
    assert notifications._classify_fcm_error_response(quota) == "FCM_QUOTA_EXCEEDED"
    assert notifications._classify_fcm_error_response(unavailable) == "FCM_UNAVAILABLE"

    assert notifications._is_retryable_push_failure("FCM_QUOTA_EXCEEDED") is True
    assert notifications._is_retryable_push_failure("FCM_UNAVAILABLE") is True
    assert notifications._is_retryable_push_failure("FCM_INTERNAL") is True
    assert notifications._is_retryable_push_failure("FCM_TOKEN_UNREGISTERED") is False
    assert notifications._is_retryable_push_failure("FCM_SENDER_ID_MISMATCH") is False
    assert notifications._is_retryable_push_failure("FCM_AUTH_ERROR") is False
    assert notifications._is_retryable_push_failure("FCM_ERROR_404") is False


def test_one_valid_and_two_confirmed_unregistered_purges_only_unregistered(caplog) -> None:
    _clear_v155_state()
    try:
        user, devices = _setup_user_and_devices(["tok_valid_secret", "tok_stale_1", "tok_stale_2"])
        notif = Notification(
            id="notif_v155_1",
            title="Approval needed: write_file",
            body="review",
            entity_type="approval_request",
            entity_id="appr_v155_live",
            user_id=user.id,
            workspace_id=user.workspace_id,
        )
        prior_audits = len(store.audit_events)

        def fake_send(token, title, body, data, ttl_seconds=None):
            if token == "tok_valid_secret":
                return None
            return "FCM_TOKEN_UNREGISTERED"

        with caplog.at_level(logging.DEBUG), patch.object(notifications, "_send_fcm_to_token", side_effect=fake_send):
            res = notifications.dispatch_push(notif)

        assert res.push_status == "SENT"
        assert res.push_error == "PARTIAL_DELIVERY"
        assert "dev_v155_0" in store.device_registrations
        assert "dev_v155_1" not in store.device_registrations
        assert "dev_v155_2" not in store.device_registrations
        new_audits = store.audit_events[prior_audits:]
        invalidated = [a for a in new_audits if a.event_type == "notification.device_token_invalidated"]
        assert len(invalidated) == 2
        assert "tok_valid_secret" not in caplog.text
        assert "tok_stale_1" not in caplog.text
        assert "tok_stale_2" not in caplog.text
    finally:
        _clear_v155_state()


def test_one_valid_and_transient_or_mismatch_never_purges_devices() -> None:
    _clear_v155_state()
    try:
        user, _ = _setup_user_and_devices(["tok_ok", "tok_transient", "tok_mismatch"])
        notif = Notification(
            id="notif_v155_2",
            title="Approval needed: write_file",
            body="review",
            entity_type="approval_request",
            entity_id="appr_v155_live2",
            user_id=user.id,
            workspace_id=user.workspace_id,
        )

        def fake_send(token, title, body, data, ttl_seconds=None):
            if token == "tok_ok":
                return None
            if token == "tok_transient":
                return "FCM_UNAVAILABLE"
            return "FCM_SENDER_ID_MISMATCH"

        with patch.object(notifications, "_send_fcm_to_token", side_effect=fake_send):
            res = notifications.dispatch_push(notif)

        assert res.push_status == "SENT"
        assert res.push_error == "PARTIAL_DELIVERY"
        assert {"dev_v155_0", "dev_v155_1", "dev_v155_2"}.issubset(store.device_registrations.keys())
    finally:
        _clear_v155_state()


def test_sender_mismatch_alone_fails_without_purging() -> None:
    _clear_v155_state()
    try:
        user, _ = _setup_user_and_devices(["tok_bad_sender"])
        notif = Notification(
            id="notif_v155_3",
            title="Approval needed: write_file",
            body="review",
            entity_type="approval_request",
            entity_id="appr_v155_live3",
            user_id=user.id,
            workspace_id=user.workspace_id,
        )
        with patch.object(notifications, "_send_fcm_to_token", return_value="FCM_SENDER_ID_MISMATCH"):
            res = notifications.dispatch_push(notif)

        assert res.push_status == "FAILED"
        assert res.push_error == "FCM_SENDER_ID_MISMATCH"
        assert "dev_v155_0" in store.device_registrations
    finally:
        _clear_v155_state()


def test_duplicate_token_registration_keeps_single_row() -> None:
    _clear_v155_state()
    try:
        user, _ = _setup_user_and_devices([])
        first = store.device_registration_repository.register(
            DeviceRegistration(
                user_id=user.id,
                workspace_id=user.workspace_id,
                token="dup_tok_v155",
                platform="android",
                app_version="0.1.0",
            )
        )
        second = store.device_registration_repository.register(
            DeviceRegistration(
                user_id=user.id,
                workspace_id=user.workspace_id,
                token="dup_tok_v155",
                platform="android",
                app_version="0.2.0",
            )
        )
        assert first.device.id == second.device.id
        assert second.device.app_version == "0.2.0"
    finally:
        _clear_v155_state()


def test_expired_approval_never_dispatched_as_actionable() -> None:
    _clear_v155_state()
    try:
        now = datetime.now(timezone.utc)
        user, _ = _setup_user_and_devices(["tok_valid"])
        approval = ApprovalRequest(
            id="appr_v155_exp",
            project_id="proj_v155",
            workspace_id=user.workspace_id,
            title="Expired approval",
            summary="expired",
            target_branch="feat/test",
            files=[],
            risk=RiskAssessment(level=RiskLevel.HIGH, reasons=["test"]),
            status=ApprovalStatus.PENDING_REVIEW,
            expires_at=now - timedelta(seconds=5),
        )
        store.approval_requests[approval.id] = approval
        notif = Notification(
            id="notif_v155_exp",
            title="Approval needed: write_file",
            body="review",
            entity_type="approval_request",
            entity_id=approval.id,
            user_id=user.id,
            workspace_id=user.workspace_id,
            push_status="RETRY_WAIT",
            push_attempts=1,
            push_next_attempt_at=now - timedelta(seconds=1),
        )
        store.notifications[notif.id] = notif

        class _Settings:
            push_dispatch_enabled = True
            push_max_attempts = 5
            push_lease_seconds = 30
            push_retry_base_seconds = 5
            push_retry_max_seconds = 60
            is_production = False
            postgres_auth_enabled = False

        with (
            patch.object(notifications, "get_settings", return_value=_Settings()),
            patch.object(notifications, "dispatch_push") as mock_dispatch,
        ):
            claimed = notifications.dispatch_one_due_push(now=now)

        assert claimed == notif.id
        mock_dispatch.assert_not_called()
        assert notif.push_status == "SKIPPED"
        assert notif.push_error == "APPROVAL_NO_LONGER_ACTIONABLE"
        assert notif.push_next_attempt_at is None
    finally:
        _clear_v155_state()
