# Poket New Chat Continuity Handoff — v1.46 (Append-Only)

## CURRENT AUTHORITY (v1.46)

- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private)
- **Active Branch:** `feat/poket-p0-m1-remote-control-tower` (`/Users/madhuram/AixionLab/poket-p0-m1-wt`)
- **Latest APK Installed on Pixel:** `ac24fa4f0f608ce801949d3236ce0bbbad11204026dcaa213a01a82adcbcd6e2` (`https://staging-poket.aixionlab.com/`, Firebase enabled, `notification_kind` live!).
- **Verified P0-M1 Gates:**
  - `PERSISTENT_PUBLIC_ENDPOINT`: **`PASS_LIVE`** (`$0`, single-Mac dev, **NOT 24/7**)
  - `HUMAN_APPROVE_AND_RESUME`: **`PASS_VERIFIED`** (v1.43 real `agy 1.6.3` hook + `/consume` + marker)
  - `A3_UNFOLDED_BRANDED_LOGIN`: **`PASS_VERIFIED`** (v1.44 `2076 x 2152`)
  - `WS2_FAILURE_INJECTION`: **`PASS_VERIFIED`** (v1.45 `6/6` live staging scenarios)
  - `NOTIFICATION_KIND_LIVE_PIXEL`: **`PASS_VERIFIED`** (v1.46 `dumpsys notification` proof)
- **Next Concrete Steps:** Clean-Mac `.pkg` test per `docs/p0-m1/V147_CLEAN_MAC_INSTALL_ACCEPTANCE.md` when a separate macOS host/VM is available, plus optional `v1.46` B2 background airplane-mode toggle.
- **Open Gates:** `A3_CLEAN_MAC_PKG=CLEAN_MAC_NOT_RUN`, `PK08_HOSTED_CI=PARTIAL_BLOCKED`.
