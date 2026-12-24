# Poket New Chat Continuity Handoff — v1.42 (Append-Only)

## CURRENT AUTHORITY (v1.42)

- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private)
- **Active Branch:** `feat/poket-p0-m1-remote-control-tower` (`/Users/madhuram/AixionLab/poket-p0-m1-wt`)
- **Live Staging Endpoint:** `https://staging-poket.aixionlab.com/` (`PASS_LIVE`, `$0`, single-Mac dev, **NOT 24/7**).
- **APK Installed on Pixel:** `6119b306a22542f28d6997b41ce57fa5e187924f7dbbf808e0c031c06cfa5225` (includes footer `Last Action` + backend `409` detail fixes).
- **Proven in v1.42:**
  - Root cause of v1.41 `409` confirmed (`600s` approval TTL vs `60s` invocation lease without heartbeat).
  - Full live LTE proof (`approval_8452f177678e`): auto-FCM `SENT`, heartbeat #1 `200 live=True`, real human tap → `APPROVED` (`30.13s`), replay/conflict `409`, revoke `200→401`, screenshot `docs/evidence/p0-m1-v142/pixel_v142_approved_lte.png`.
- **Next Steps:**
  1. Run one quick `agy` hook/consume test using the real `/agents/approvals/{id}/consume` endpoint to verify marker write on `https://staging-poket.aixionlab.com/`.
  2. Capture `A3_UNFOLDED_BRANDED_LOGIN` when the Pixel is unfolded.
  3. Keep `A3_CLEAN_MAC_PKG=CLEAN_MAC_NOT_RUN` and `PK08_HOSTED_CI=PARTIAL_BLOCKED` open until independently verified.
