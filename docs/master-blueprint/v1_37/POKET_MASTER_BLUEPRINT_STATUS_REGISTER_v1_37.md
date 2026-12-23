# Poket Master Blueprint Status Register — v1.37 (Append-Only)

**Date (UTC):** 2026-12-23
**Branch:** `feat/poket-a3-stage2-integration-v1`
**Prior Register:** `docs/master-blueprint/v1_36/POKET_MASTER_BLUEPRINT_STATUS_REGISTER_v1_36.md`

## CURRENT AUTHORITY (v1.37)

- **`A3_LIVE_AGY_FCM_RESUME`:** **`PASS_VERIFIED`** — Expanded `.pkg` Bridge-installed `agy` hook emitted `approval_72488d853d01` (`session: 87471be7-323b-41ab-8819-dff1c104fe82`), automatic inline FCM `notification_ba1414c3f0e6` → `SENT` (`push_attempts=1`), Android received & displayed on pure cellular while locked (`pixel_v137_cellular_fcm_banner.png`), SystemUI tap launch (`realCallingUid=10259`), **founder confirmed (a) banner visible, (b) tapped notification → Approve dialog → approved, (c) approved in app**, claimed once (`auto_approve`), same `agy` session resumed (`V137_INSTALLED_BRIDGE_LIVE_RESUME_OK`), `pixel_v137_after_approve.png`, replay/conflict `409`, revoke `200`→`401`.
- **`A3_INSTALLED_CODEX_NATIVE`:** **`PASS_VERIFIED`** (v1.36, `approval_98382862ade1`, `7.97s` → `EXPIRED`/`deny`, `409`/`401`).
- **`A3_STAGE2B_BRIDGE_PKG`:** **`PASS_VERIFIED_DEV_MAC`** (`8bbaa306...`).
- **Remaining Open:** `A3_UNFOLDED_BRANDED_LOGIN: NOT_RUN`, `A3_CLEAN_MAC_PKG: CLEAN_MAC_NOT_RUN`, `PK08_HOSTED_CI: PARTIAL_BLOCKED`.
- **Integration Readiness:** Clean fast-forward vs `feat/poket-delivery-slice-v1` (`61 files changed`, `ConnectorsScreen.kt` `5+/5-`). Merge requires explicit founder authorization.
