# Poket New Chat Continuity Handoff — v1.44 (Append-Only)

## CURRENT AUTHORITY (v1.44)

- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private)
- **Active Branch:** `feat/poket-p0-m1-remote-control-tower` (`/Users/madhuram/AixionLab/poket-p0-m1-wt`)
- **Verified Product Gates:**
  - `PERSISTENT_PUBLIC_ENDPOINT`: **`PASS_LIVE`** (`https://staging-poket.aixionlab.com/`, `$0`, single-Mac dev, **NOT 24/7**)
  - `HUMAN_APPROVE_AND_RESUME`: **`PASS_VERIFIED`** (real `agy 1.6.3` hook + auto-FCM + LTE Pixel + `/consume` + marker `V143_REAL_AGY_HOOK_RESUME_OK`)
  - `A3_UNFOLDED_BRANDED_LOGIN`: **`PASS_VERIFIED`** (real `2076 x 2152` Pixel 10 Pro Fold captures)
  - Notification semantics (`APPROVAL_REQUIRED` / `DECISION_CONFIRMED` / `STATUS_UPDATE`): **`FIXED_AND_TESTED`**
- **Next Step:** Rebuild/install APK if testing live `DECISION_CONFIRMED` banner on device, then execute `docs/p0-m1/V145_FAILURE_INJECTION_MATRIX.md`.
- **Open Gates:** `A3_CLEAN_MAC_PKG=CLEAN_MAC_NOT_RUN`, `PK08_HOSTED_CI=PARTIAL_BLOCKED`.
