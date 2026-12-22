# B03 Desktop Companion & Shared Decision Authority Report

**Date:** 2026-12-22  
**Branch:** `feat/poket-b03-desktop-companion` (base `f741bb45059832f250d4f9df69867c5cc4c3e359`)  
**Single Decision Authority:** Existing Control Tower FastAPI backend (`127.0.0.1:8000` / SQLite `approval_repository.py`)  
**Desktop Companion:** `desktop/companion/client.py` + `desktop/companion/server.py` (zero-dependency Python stdlib, loopback-only, read-through, no local decision store)

## Summary of Capabilities Implemented
- **Stateless API Client (`desktop/companion/client.py`):** Uses existing `GET /approvals`, `GET /approvals/{id}`, and `POST /approvals/{id}/decision` endpoints with `Authorization: Bearer <token>`. Requires `review_fingerprint` from the reviewed snapshot and explicit `confirmed_review=True` before approving. Rejects insecure non-loopback HTTP URLs.
- **Loopback Web UI (`desktop/companion/server.py`):** Forged Dark local UI (`127.0.0.1:8787`) displaying pending/decided requests, exact tool arguments (`files[].diff`), `review_fingerprint`, `source_provider`, `source_session_id`, `project_id`, `expires_at`, and authoritative `status`. Enforces an explicit review-confirmation checkbox before enabling **Approve**. On `HTTP 409` conflict, displays the rejection and auto-refreshes to the authoritative server decision. Never exposes the bearer token to browser JavaScript.

## Live Hook Subprocess Races & `SIGTERM` Proofs (`docs/evidence/B03/b03_live_hook_races_sanitized.json`)

Executed against the live loopback backend (`127.0.0.1:8000`) with real `aixion_pre_tool_hook.py` (Antigravity) and `aixion_permission_request_hook.py` (Codex) subprocesses:

| Provider | Case | `approval_id` | Winner | Loser HTTP | Refreshed State | Hook Outcome |
|---|---|---|---|---|---|---|
| **Antigravity** | Phone approves first, desktop denies | `approval_22976810a291` | `APPROVED` | **`409`** | `APPROVED` | `auto_approve` |
| **Antigravity** | Desktop denies first, phone approves | `approval_b6441ee55fa1` | `DENIED` | **`409`** | `DENIED` | `deny` |
| **Antigravity** | `SIGTERM` before decision | `approval_e63a6cab1b0d` | — | — | `PENDING_REVIEW` | exit `-15`, empty stdout (no silent allow) |
| **Codex** | Phone approves first, desktop denies | `approval_836906e36422` | `APPROVED` | **`409`** | `APPROVED` | `behavior: allow` |
| **Codex** | Desktop denies first, phone approves | `approval_21a9ad4c5d8b` | `DENIED` | **`409`** | `DENIED` | `behavior: deny` |
| **Codex** | `SIGTERM` before decision | `approval_eb1e0b09d25b` | — | — | `PENDING_REVIEW` | exit `-15`, empty stdout (no silent allow) |

## Automated Test Results
- **`desktop/companion/test_companion.py`:** **`11 passed, 0 failed`** (`2.14s`) — covers URL validation, explicit confirmation & fingerprint enforcement, HTTP server proxying & token redaction, phone-first & desktop-first races for both `CODEX` and `ANTIGRAVITY`, stale/missing fingerprints (`409`), two sessions in one repo + two independent projects answered out of order (cross-project consume rejected), expired request rejection (`409`), bodyless decision (`422`), and wrong-provider consume rejection.
- **Backend approval concurrency/contract tests** (`test_approval_decision_concurrency.py`, `test_approval_expiry_repository_scope.py`, `test_approval_hash_contract.py`, `test_antigravity_approval_wait.py`): **`62 passed, 3 failed`** (`4.35s`). All 3 failures are in `test_antigravity_approval_wait.py` due to the pre-existing env-only test fixture lacking a `0600` private config file with `legacy_mode: true` (`UNCLASSIFIED_TASK_DENIED`), untouched in this bounded B03 branch.

## Phase A Live Pixel-vs-Desktop Races (`docs/evidence/B03/b03_pixel_vs_desktop_races_sanitized.json`)

Executed with physical **Google Pixel 10 Pro Fold** (`adb reverse tcp:8000 tcp:8000`) and live **Desktop Companion** (`http://127.0.0.1:8787` → `http://127.0.0.1:8000`), single SQLite backend authority:

| Race | Provider | `approval_id` | Winner | Winner Status | Conflicting Loser HTTP | Refreshed State | Marker Result |
|---|---|---|---|---|---|---|---|
| **1** | **Antigravity** (`agy 1.5.30`) | `approval_c12801c9800a` | Phone (Pixel tap) | `APPROVED` | **`409`** (desktop Deny) | `APPROVED` | **`true`** (`B03_RACE1_AGY_PHONE_APPROVED`) |
| **2** | **Antigravity** (`agy 1.5.30`) | `approval_dbbdc939095c` | Desktop companion | `DENIED` | **`409`** (delayed Approve) | `DENIED` | **`false`** (blocked) |
| **3** | **Codex** (`codex-cli 0.167.0`) | `approval_9c73a2cd3df9` | Phone (Pixel tap) | `APPROVED` | **`409`** (desktop Deny) | `APPROVED` | **`true`** |
| **4** | **Codex** (`codex-cli 0.167.0`) | `approval_0bdfe740f4b8` | Desktop companion | `DENIED` | **`409`** (delayed Approve) | `DENIED` | **`false`** (blocked) |

- **Bonus expiry controls:** `approval_79e9a19bf7e1` (`EXPIRED`, marker `false`) and `approval_db0dbaf1dbb4` (`EXPIRED`, marker `false`).
- **Honest security note:** An initial Race 3 attempt without `sandbox_permissions='require_escalated'` wrote directly to `/tmp` under Codex `-s workspace-write` without emitting `PermissionRequest`; the marker was deleted and Race 3 was rerun cleanly with `require_escalated` (`approval_9c73a2cd3df9`).

## Governance & Regression Closure (Phase A)
- **Governance amendment (`5e6900a`):** Added `"desktop/companion/"` to `allowed_roots` in `docs/build-scope.json`.
- **B01 manifest reconciliation (`ed15770`):** Preserved original verbatim in `docs/evidence/B01/TEST_RUN_MANIFEST_RAW_V1.json`; folded 3 extra keys (`branch`, `evidence_paths`, `slice`) into existing fields in `docs/evidence/B01/TEST_RUN_MANIFEST.json`. All 3 accepted manifests (`B00`, `B01`, `B02`) pass `scripts/check_build_scope.py::record(..., accepted=True)`.
- **Backend fixture repairs (`2887293`):** Updated 3 env-only fixtures in `backend/tests/test_antigravity_approval_wait.py` to use `0600` private configs (`legacy_mode: true`); fail-closed production code unchanged.
- **Unchanged trusted scope checker (`ed15770 → 2887293`):** **`EXIT 0`** (`B03 path scope passed for 1 files.`).
- **Re-verified test counts:** Backend approval suites **`65 passed, 0 failed`** (`7.42s`); desktop companion suite **`11 passed, 0 failed`** (`3.11s`).

## Independent Verification
- **Reviewer:** `Independent B03 QA Reviewer` (read-only subagent)
- **Independent test run:** `desktop/companion/test_companion.py` → **`11 passed, 0 failed in 1.80s`**
- **Checks verified:** single decision authority (no second store/cache), bearer token never exposed to browser JS, explicit confirmation + `review_fingerprint` enforced, loopback-only binding (`127.0.0.1`), evidence JSON matches report, zero PII/secrets/paths.
- **Verdict:** **`ACCEPT`**
- **Post-review low-severity hardening applied:** strict `payload.get("confirmed_review") is True` check and keying the browser confirmation checkbox `Set` by `approval_id:review_fingerprint`.

## Unresolved Limitations & Boundaries
- **No live phone-tap race recorded inside this B03 script:** Live subprocess races used two independent authenticated `DesktopCompanionClient` instances representing phone and laptop against the single SQLite backend; physical-phone tap acceptance for Codex & Antigravity was already verified in B02 (`docs/evidence/B02/B02_ACCEPTANCE_REPORT.md`).
- **Pre-existing backend test fixture gap:** 3 tests in `backend/tests/test_antigravity_approval_wait.py` fail closed with `UNCLASSIFIED_TASK_DENIED` because their fixtures do not supply a `0600` private config file with `legacy_mode: true`.
- **Preserved B02 limitations:** Codex disposable sandbox trust flag (`--dangerously-bypass-hook-trust`) and unverified FCM lock-screen push notifications (`AIXION_FCM_PROJECT_ID` unconfigured on local USB backend).
- **Boundaries:** No FCM work, cloud deployment, auth redesign, unrelated Android redesign, merges, or B04 work. `docs/build-scope.json` remains at `active: "B03"` (not promoted).
