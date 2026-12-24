# Poket Master Blueprint Status Register — v1.44 (Append-Only)

**Date (UTC):** 2026-12-24
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `c70bdc1aa9ecdd2763d8cc2bde944189ccd613f6`)

## CURRENT AUTHORITY (v1.44)

- **Notification Kind Semantics (WS-4):** **`FIXED_AND_TESTED`** — explicit `notification_kind` (`APPROVAL_REQUIRED`, `DECISION_CONFIRMED`, `STATUS_UPDATE`) added in `backend/app/notifications.py` and consumed by `ApprovalNotificationPreview.kt` / `ControlTowerMessagingService.kt`. `DECISION_CONFIRMED` never renders `"Approval needed"`; unknown kinds fail conservatively; zero sensitive content leaked on lock screen.
- **`A3_UNFOLDED_BRANDED_LOGIN`:** **`PASS_VERIFIED`** — real physical `Pixel_10_Pro_Fold` `2076 x 2152` screenshots (`pixel_v144_unfolded_branded_login.png`, `pixel_v144_unfolded_home.png`).
- **WS-2 Reliability Prep:** `docs/p0-m1/V145_FAILURE_INJECTION_MATRIX.md` ready.
- **Preserved Verified Gates:** `PERSISTENT_PUBLIC_ENDPOINT: PASS_LIVE`, `HUMAN_APPROVE_AND_RESUME: PASS_VERIFIED`.
- **Remaining Open Gates:** `A3_CLEAN_MAC_PKG: CLEAN_MAC_NOT_RUN`, `PK08_HOSTED_CI: PARTIAL_BLOCKED`.
