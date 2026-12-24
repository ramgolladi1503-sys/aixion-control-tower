# Poket New Chat Continuity Handoff — v1.45 (Append-Only)

## CURRENT AUTHORITY (v1.45)

- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private)
- **Active Branch:** `feat/poket-p0-m1-remote-control-tower` (`/Users/madhuram/AixionLab/poket-p0-m1-wt`)
- **Verified P0-M1 Gates:**
  - `PERSISTENT_PUBLIC_ENDPOINT`: **`PASS_LIVE`** (`https://staging-poket.aixionlab.com/`, `$0`, single-Mac dev, **NOT 24/7**)
  - `HUMAN_APPROVE_AND_RESUME`: **`PASS_VERIFIED`** (v1.43 real `agy 1.6.3` hook + `/consume` + marker)
  - `A3_UNFOLDED_BRANDED_LOGIN`: **`PASS_VERIFIED`** (v1.44 real `2076 x 2152` captures)
  - `WS2_FAILURE_INJECTION`: **`PASS_VERIFIED`** (`6/6` live staging scenarios in v1.45)
  - `NOTIFICATION_KIND_SEMANTICS`: **`PASS_TESTED`** (v1.44 backend + Android unit tests)
- **Next Concrete Step:** Rebuild/install debug APK with `v1.44` `notification_kind` fix for live device verification, and run `A3_CLEAN_MAC_PKG` when a separate clean Mac/VM is available.
- **Open Gates:** `A3_CLEAN_MAC_PKG=CLEAN_MAC_NOT_RUN`, `PK08_HOSTED_CI=PARTIAL_BLOCKED`.
