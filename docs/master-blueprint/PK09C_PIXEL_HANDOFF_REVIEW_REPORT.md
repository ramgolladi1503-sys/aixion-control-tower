# Poket — PK-09C Real Pixel Handoff Review & Human Decision Report

**Date:** 2026-12-23 (IST) / 2026-12-23T10:12Z  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `6e11c7db9e646ed9b4cc708ec1ced18c43ba72da`  
**PK09C_STATUS:** **`PASS_LIVE_PIXEL_HANDOFF_REVIEW`** *(real physical Pixel 10 Pro Fold human **Accept** AND **Reject** decisions verified against isolated `127.0.0.1:18088` on real `agy 1.6.3` → `codex-cli 0.167.0` handoffs, with `merged=false`, `released=false`, and live `409 Conflict` duplicate/stale replay protection).*  
**Codex Native Permission Hook Gate (separate):** **`PERMISSION_HOOK_NOT_EXERCISED`** (not conflated with handoff human acceptance).  
**PK-08 Hosted PR CI (separate):** **`PARTIAL_BLOCKED`** (all repos private, `$0` spend).

---

## 1. Implementation

- **Backend (`GET /handoffs` list endpoint):**
  - Added workspace-scoped, paginated `list_handoffs()` in [integrations/handoff_envelope.py](../../integrations/handoff_envelope.py).
  - Mounted `GET /handoffs?state=HUMAN_REVIEW_PENDING&limit=50&offset=0` and added `scoped_objective` to `_public_record()` in [backend/app/handoff_routes.py](../../backend/app/handoff_routes.py) (feature-flagged behind `AIXION_HANDOFF_ROUTES_ENABLED=true`, default `false` → `404`).
- **Android Handoff Review Surface:**
  - Added [HandoffDtos.kt](../../mobile/android/app/src/main/java/com/aixion/controltower/core/api/dto/HandoffDtos.kt) and endpoints in [ControlTowerApi.kt](../../mobile/android/app/src/main/java/com/aixion/controltower/core/api/ControlTowerApi.kt).
  - Added [HandoffReviewController.kt](../../mobile/android/app/src/main/java/com/aixion/controltower/feature/approvals/HandoffReviewController.kt) (authoritative refetch before decision, explicit confirmation, double-tap prevention, no optimistic success, `404` graceful hide when flag disabled, `409` requires refetch, binds exact `expected_result_hash` + `expected_source_commit_sha`).
  - Added distinct [HandoffReviewPanel.kt](../../mobile/android/app/src/main/java/com/aixion/controltower/feature/approvals/HandoffReviewPanel.kt) mounted in [ApprovalInboxScreen.kt](../../mobile/android/app/src/main/java/com/aixion/controltower/feature/approvals/ApprovalInboxScreen.kt) (shows `MULTI-PROVIDER HANDOFF REVIEW`, explicit note that cross-provider label ≠ independent QA, `merged=false · released=false`).
  - **Two real-device bugs caught & fixed during live Pixel testing:**
    1. Toggling `loading = true` on parent `state.refreshing` kept Accept/Reject disabled and looped fetches → fixed by passing `refreshSignal = 0` and keying `LaunchedEffect(api, refreshSignal)`.
    2. Setting `submitting = true` before invoking `controller.confirmDecision(uiState)` tripped its own double-tap guard → fixed by passing `val snapshot = uiState` while displaying `submitting = true`.

## 2. Automated Test Results

- **Backend regressions:** `pytest -q tests/test_handoff_routes.py tests/test_handoff_envelope.py tests/*pairing* tests/*delivery* tests/*governed* tests/*context* tests/*agent_auth*`
  - **`67 passed, 24 skipped, 1 warning in 2.56s`** (`24` skipped = PostgreSQL-only tests without `AIXION_DATABASE_URL`; pre-existing `StarletteDeprecationWarning`).
- **Android unit tests (`testDebugUnitTest`, OpenJDK 17, isolated `GRADLE_USER_HOME`):**
  - **`53 suites / 217 tests / 0 failures / 0 errors / 0 skipped`** (includes fixed `HandoffReviewControllerTest`).
- **Android debug build (`assembleDebug -PAIXION_API_BASE_URL=http://127.0.0.1:18088/`):**
  - Final APK SHA-256: **`840da91e373781ca71fd32963d1744048c65605d318058b68f6c0335eca035d7`**

## 3. Live Physical Pixel Evidence (`127.0.0.1:18088`, isolated DB, zero touch to live B04 `8000`)

- **Source (`ANTIGRAVITY`, `agy 1.6.3`):** `conversation_id: a903660c-7681-48f1-b0eb-bcceea2fde85`
- **Target (`CODEX`, `codex-cli 0.167.0`, `-s workspace-write` in `/tmp/poket_pk09c_live/work`):**
  - **`hoff_32d207024868`** (`handoff_reject.txt` — founder tapped **Accept** on Pixel):
    - HTTP `POST /handoffs/hoff_32d207024868/decision` → **`200 OK`**
    - DB state: **`ACCEPTED`**, `decided_by: user_pk08g_owner`, `merged: false`, `released: false`
    - Replay conflict (`REJECTED`) → **`409`**, stale hash → **`409`**
    - Events: `prepared → target_acknowledged → target_running → result_submitted → human_review_pending → accepted`
  - **`hoff_9b78238d8564`** (`handoff_accept.txt` — founder tapped **Reject** on Pixel):
    - HTTP `POST /handoffs/hoff_9b78238d8564/decision` → **`200 OK`**
    - DB state: **`REJECTED`**, `decided_by: user_pk08g_owner`, `merged: false`, `released: false`
    - Replay conflict (`ACCEPTED`) → **`409`**, stale hash → **`409`**
    - Events: `prepared → target_acknowledged → target_running → result_submitted → human_review_pending → rejected`
- **Zero ADB tap on Accept/Reject, zero synthetic human approval, zero DB seeding of decisions.**

## 4. Cleanup & Remaining Separate Gates

- Removed `adb reverse tcp:18088` (`adb reverse --list` empty).
- Stopped isolated `uvicorn` daemon on `127.0.0.1:18088`.
- Deleted `/tmp/poket_pk09c_live/agent.json`.
- Protected untouched: `main`, `integ/b04-v4-remote`, live B04 `127.0.0.1:8000`, DNS, global provider configs, GitHub App permissions, billing, `docs/build-scope.json`.
- **Separate open gates:**
  1. **Codex native `PermissionRequest` hook:** `PERMISSION_HOOK_NOT_EXERCISED` (needs a separate safe owner-authorized escalated prompt test without global config edits).
  2. **PK-08 GitHub-hosted PR CI:** `PARTIAL_BLOCKED` (all repos private, `$0` spend).
