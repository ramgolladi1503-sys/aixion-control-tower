# Poket Master Blueprint Status Register — v1.41 (Append-Only)

**Date (UTC):** 2026-12-23
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `58c15f2d308d2a158e12116cff87b013fabc99b7`)

## CURRENT AUTHORITY (v1.41)

- **Live Pixel Staging Cutover (`https://staging-poket.aixionlab.com/`):** **`PARTIAL_LIVE`**
  - Staging APK installed (`401c4e4e...`), pure-LTE login (`401` red centered error, `200` `Synced` / `Live backend connected`), real FCM `device_registration=1`, automatic FCM `SENT` (`push_attempts=1`) after enabling `AIXION_FCM_PROJECT_ID=poket-control-tower` + `0600` SA copy, deep-link tap opened exact Approval Detail, fail-closed `Decision blocked` verified on `approval_1e258426a820`.
  - **Blocked defect:** Owner tap on `Approve` for `approval_ce765e859d61` returned `HTTP 409` (banner rendered off-screen at top of scroll view in `ApprovalDetailScreen.kt`). Not auto-approved; flagged for targeted 409 trace + footer error visibility fix.
- **Production Isolation:** `~/.cloudflared/config.yml` SHA-256 unchanged (`da03e539...`), `PORT_8000_FREE`.
- **Open Gates:** `PERSISTENT_PUBLIC_ENDPOINT: PARTIAL_LIVE`, `HUMAN_APPROVE_AND_RESUME: BLOCKED_HTTP_409`, `A3_UNFOLDED_BRANDED_LOGIN: NOT_RUN`, `A3_CLEAN_MAC_PKG: CLEAN_MAC_NOT_RUN`, `PK08_HOSTED_CI: PARTIAL_BLOCKED`.
