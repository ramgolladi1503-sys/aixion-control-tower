"""Tests for privacy-safe explicit FCM notification_kind classification."""

from __future__ import annotations

from app.notifications import _notification_kind


def test_notification_kind_classifies_decision_confirmed():
    for title in (
        "Approval approved: Antigravity approval: write_file",
        "Approval denied: Refactor billing",
        "Approval rejected: Deploy script",
        "Approval expired: write_file",
        "Approval revision_requested: docs update",
    ):
        assert _notification_kind(title) == "DECISION_CONFIRMED", title


def test_notification_kind_classifies_approval_required():
    for title in (
        "Approval needed: write_file",
        "Approval from ANTIGRAVITY: Antigravity approval: write_file",
    ):
        assert _notification_kind(title) == "APPROVAL_REQUIRED", title


def test_notification_kind_fails_conservatively_for_unknown_or_empty():
    for title in (None, "", "System maintenance notice", "Unexpected push"):
        assert _notification_kind(title) == "STATUS_UPDATE", title
