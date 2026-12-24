# Poket New Chat Continuity Handoff — v1.55

## CURRENT AUTHORITY
- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private, `$0` spend)
- **Active Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Worktree:** `/Users/madhuram/AixionLab/poket-p0-m1-wt`
- **Staging:** `https://staging-poket.aixionlab.com/` (`127.0.0.1:18088`, single-Mac, not 24/7; **not restarted in v1.55**)
- **Protected Production (untouched):** `aixioncontroltower.aixionlab.com`, port `8000` (`PORT_8000_FREE`), `~/.cloudflared/config.yml` SHA-256 `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`.

## v1.55 Summary
- Fixed **backend FCM HTTP v1 structured error parsing** (`backend/app/notifications.py`): extracts `error.details[].errorCode` (`UNREGISTERED`, `SENDER_ID_MISMATCH`, `THIRD_PARTY_AUTH_ERROR`, `QUOTA_EXCEEDED`, `UNAVAILABLE`, `INTERNAL`); purges device registration **only** on confirmed `UNREGISTERED` (never bare 404, mismatch, or transient error); skips expired/non-pending `APPROVAL_REQUIRED` pushes in `dispatch_one_due_push()`.
- Added **Android lifecycle-safe FCM refresh** (`PushDeviceRegistrationRepository.refreshRegistrationIfNeeded()` wired into `ControlTowerApp.kt` `ForegroundRefreshEffect` with 12h max age, version-change check, pending-token check, and authenticated-only gating).
- Backend tests: **`14 passed, 4 skipped`** (isolated temp SQLite DB). Pre-existing `test_notifications.py::test_agent_task_approval_push_targets_the_linked_approval` failure noted.
- Android `:app:compileDebugKotlin` **passed**; unit tests **`NOT_RUN`** (corrupted local Gradle cache: `kotlinx-coroutines-bom:1.8.1`, `kotlin-gradle-plugin:1.9.25`).
- `A3_CLEAN_MAC_PKG=PASS_VERIFIED` preserved from v1.54.

## Next Actionable Step
Repair Mac 1's local Gradle cache (`./gradlew --refresh-dependencies` or a clean `GRADLE_USER_HOME`), run `PushDeviceRegistrationRefreshTest` + Android suite, and then authorize a staging backend restart to activate v1.55 FCM `UNREGISTERED` cleanup on `https://staging-poket.aixionlab.com/`.
