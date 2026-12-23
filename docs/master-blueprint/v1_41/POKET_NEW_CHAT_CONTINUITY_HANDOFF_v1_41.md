# Poket New Chat Continuity Handoff — v1.41 (Append-Only)

## CURRENT AUTHORITY (v1.41)

- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private)
- **Active Branch:** `feat/poket-p0-m1-remote-control-tower` (`/Users/madhuram/AixionLab/poket-p0-m1-wt`)
- **Live Staging Endpoint (`$0`, single-Mac dev, NOT 24/7):** `https://staging-poket.aixionlab.com/` (`poket-staging` → `127.0.0.1:18088`, FCM enabled via `AIXION_FCM_PROJECT_ID=poket-control-tower`).
- **Proven in v1.41:**
  - Pure-LTE Pixel APK cutover (`401c4e4e...`), `401` red error, `200` `Synced` / `Live backend connected`, real `device_registration=1`.
  - Automatic FCM `SENT` (`push_attempts=1`) for both `approval_1e258426a820` and `approval_ce765e859d61`, lock-screen tap deep-link to Approval Detail.
  - Fail-closed `Decision blocked` on missing installation/session IDs (`approval_1e258426a820`).
- **Exact Next Step:**
  1. Log/inspect sanitized `HTTP 409` `detail` for `POST /approvals/{id}/decision` on `approval_ce765e859d61` tap.
  2. Move/mirror `Last Action` error banner adjacent to the Approve/Deny footer in `ApprovalDetailScreen.kt`.
  3. Re-run owner tap → `APPROVED` + claim/`409`/revoke, and capture `A3_UNFOLDED_BRANDED_LOGIN` when Pixel is unfolded.
