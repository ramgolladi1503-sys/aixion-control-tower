# Poket Master Blueprint Status Register — v1.55 (Append-Only)

- **Baseline:** `0cc058a3971ebf8b4b3d70129ceebc4d1c7c7675` (v1.54)
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Report:** `docs/master-blueprint/P0_M1_V155_FCM_RELIABILITY_REPORT.md`
- **Manifest:** `docs/master-blueprint/p0_m1_v155_evidence_manifest.json`

## Gate States

| Gate | Status | Notes |
|---|---|---|
| `BACKEND_FCM_RELIABILITY` | **`CODE_TESTED`** | Structured FCM v1 `error.details[].errorCode` classification, safe `UNREGISTERED`-only purge, expired-approval retry guard (`14 passed, 4 skipped`) |
| `ANDROID_FCM_REFRESH_COMPILE` | **`CODE_TESTED`** | `refreshRegistrationIfNeeded()` wired into `ControlTowerApp` `ForegroundRefreshEffect`; `:app:compileDebugKotlin` passed |
| `ANDROID_FCM_REFRESH_UNIT_TESTS` | **`NOT_RUN`** | Blocked by corrupted local Gradle cache (`kotlinx-coroutines-bom:1.8.1`, `kotlin-gradle-plugin:1.9.25`) |
| `STAGING_ROLLOUT` | **`NOT_RUN`** | Deferred until operator authorizes staging backend restart |
| `PIXEL_VERIFICATION` | **`NOT_RUN`** | Deferred (no APK reinstall or live approval triggered) |
| `A3_CLEAN_MAC_PKG` | **`PASS_VERIFIED`** | Preserved from v1.54 |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** | Unchanged |
| `PUBLIC_DISTRIBUTION` | **`BLOCKED`** | Requires Developer ID signing, notarization, 24/7 hosting, CI |
