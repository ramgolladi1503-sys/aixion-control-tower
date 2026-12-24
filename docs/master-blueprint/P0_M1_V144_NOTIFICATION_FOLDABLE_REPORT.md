# Poket P0-M1 v1.44 — Notification Semantics & Unfolded Pixel QA Report

**Date (UTC):** 2026-12-24
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `c70bdc1aa9ecdd2763d8cc2bde944189ccd613f6`)
**Staging Endpoint:** `https://staging-poket.aixionlab.com/` (`PASS_LIVE`, `$0`, single-Mac dev, **NOT 24/7**).

## 1. Notification Kind Semantics Fix (WS-4)

- **Root cause:** `backend/app/notifications.py` omitted a notification kind field and hardcoded `"Approval needed"` for every FCM push; `ApprovalNotificationPreview.fromUntrustedPush()` ignored remote copy (deliberately for lock-screen privacy) and always displayed `"Approval needed. Open the app to review."` even for decision confirmations (`"Approval approved: ..."`).
- **Minimal backward-compatible fix:**
  - **Backend (`backend/app/notifications.py`):** Added `_notification_kind(title)` returning `"DECISION_CONFIRMED"`, `"APPROVAL_REQUIRED"`, or `"STATUS_UPDATE"`. Emits `notification_kind` in the FCM `data` payload and sets matching privacy-safe copy.
  - **Android (`ApprovalNotificationPreview.kt`, `ControlTowerMessagingService.kt`):** Passes `message.data["notification_kind"]` into `fromUntrustedPush(...)`:
    - `APPROVAL_REQUIRED` (or legacy `null`/empty): `"Approval needed. Open the app to review."`
    - `DECISION_CONFIRMED`: `"Decision recorded. Open the app to view status."` (never `"Approval needed"`)
    - Any unknown kind: `"Update available. Open the app to view status."` (fails conservatively, never leaks raw push text)

## 2. Real Unfolded Pixel 10 Pro Fold QA (`2076 x 2152`)

- Captured directly from physical `Pixel_10_Pro_Fold` (`Inner Display`, `real 2076 x 2152`):
  - `docs/evidence/p0-m1-v144/pixel_v144_unfolded_branded_login.png` — top-left branded header, top-right stacked approval hero, full-screen cool wave backdrop, clean glass login form, centered explanatory line, zero clipping/overlap, zero personal info.
  - `docs/evidence/p0-m1-v144/pixel_v144_unfolded_home.png` — wide glass Home layout, clean bottom nav insets above taskbar gesture pill.
- **`A3_UNFOLDED_BRANDED_LOGIN`: `PASS_VERIFIED`**.

## 3. Reliability Prep (WS-2)

- Created prioritized `docs/p0-m1/V145_FAILURE_INJECTION_MATRIX.md` covering backend/tunnel restart, heartbeat lease expiry, mid-session token revocation, duplicate FCM delivery, `401` session expiry, and Bridge reconnect cancellation.

## 4. Test Totals & Gate Matrix

| Gate | Status | Evidence |
|---|---|---|
| Backend tests (`test_notification_kind_semantics.py` + `test_p0_m1_reliability_security.py`) | `PASS` | `5/5` passed |
| Bridge tests (`pytest bridge/tests/`) | `PASS` | `17/17` passed |
| Android unit tests (`testDebugUnitTest`) | `PASS` | `225/225` passed (`54` suites, `0` failures, `0` errors, `0` skipped) |
| `A3_UNFOLDED_BRANDED_LOGIN` | **`PASS_VERIFIED`** | Real unfolded `2076 x 2152` screenshots |
| `PERSISTENT_PUBLIC_ENDPOINT` | **`PASS_LIVE`** | Preserved from v1.42/v1.43 (`$0`, single-Mac dev, NOT 24/7) |
| `HUMAN_APPROVE_AND_RESUME` | **`PASS_VERIFIED`** | Preserved from v1.43 |
| `A3_CLEAN_MAC_PKG` | `CLEAN_MAC_NOT_RUN` | No separate clean Mac/VM |
| `PK08_HOSTED_CI` | `PARTIAL_BLOCKED` | Unchanged, out of scope |
