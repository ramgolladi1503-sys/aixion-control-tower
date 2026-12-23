# Poket — PK-11 Codex Pending-Hook Timeout Fail-Closed & PK-10F Visual Review Report

**Date:** 2026-12-23 (IST) / 2026-12-23T17:58Z  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `f1b78db430b1b877e8199758e15ca0d595a91b79` (PK-10F)  
**Codex CLI Version:** `codex-cli 0.167.0`  
**PK11_STATUS:** **`PASS_REAL_EMITTED_HOOK_TIMEOUT_FAIL_CLOSED`** *(bounded to interactive PTY `codex -s workspace-write -a on-request --enable hooks` when Codex emits a native `PermissionRequest`; does **NOT** cover non-interactive `codex exec` or other providers).*  
**PK10F_VISUAL_EVIDENCE_REVIEWED:** **`PASS`** *(external ChatGPT screenshot review; preserves historical `PK10F_STATUS: PARTIAL_BLOCKED` verbatim — NOT owner visual sign-off, NOT live Pixel operation by ChatGPT, NOT backend/runtime correctness or session-resume proof).*  
**Explicitly OPEN deferred gates (unchanged):**
- **PK-08 GitHub-hosted private PR CI:** **`PARTIAL_BLOCKED`** (`$0` spend, all repos private)
- **PostgreSQL-only integration suite:** **`POSTGRES_NOT_EXECUTED_ENVIRONMENT_BLOCKED`** (no running Postgres on `/tmp:5432`, no `AIXION_TEST_POSTGRES_DSN`)

---

## 1. PK-10F Screenshot Review Provenance (Phase 0)

Verified locally inside `/Users/madhuram/Downloads/POKET_PK10F_PIXEL_EVIDENCE/POKET_PK10F_PIXEL_EVIDENCE.zip` (`ZIP_EXISTS: True`):

| Filename | Local ZIP SHA-256 | Match? |
|---|---|---|
| `01_projects_overview.png` | `1f2c654e38b48f930a37d6cf2bee1085ef61c9c37d72d2279fe1713be3534e4d` | **MATCH** |
| `02_poket_agile_sandbox_expanded.png` | `82763fcc8d30d82dc3c7cc77259c6df53d678ee5cc78e397c10563c2ecdd3b06` | **MATCH** |
| `03_rbfn_unknown_expanded.png` | `e43ebefd85c0f33733dceeabc8202c7d3ab58b4e8186603c002c02691843ea21` | **MATCH** |
| `04_rbfn_provider_sessions_scrolled.png` | `027392dc7b68782ef9e26f77c976df7f345b139a13b3a25ecd740d80aad5ac6d` | **MATCH** |

- **Reviewer provenance:** External screenshot review by ChatGPT (user-supplied verdict on the 4 PNGs + manifest).
- **Narrow scope:** Confirms rendered screenshot UI labels only (`ACTIVE: 0` / `CONFIRMED: 14`, historical/discovered Codex session for `poket-agile-sandbox`, `Unknown` for `rbfn-optionmate-research-pr`, honest provider limitations). Does **not** retroactively rewrite `PK10F_STATUS: PARTIAL_BLOCKED`. Zero screenshots or private paths copied into Git.

---

## 2. Real Emitted Native `PermissionRequest` Timeout Proof (Phases 1–2)

Environment: isolated disposable backend on `127.0.0.1:18088` (SQLite, zero touch to live B04 `8000`), disposable workspace (`legacy_mode: true` in owner-only `codex_workspace.json`), `AIXION_CODEX_APPROVAL_TIMEOUT_SECONDS=8`, real interactive PTY `codex -s workspace-write -a on-request --enable hooks` with positional prompt requesting `touch` on a harmless marker outside the workspace.

| Monotonic Step | Elapsed (`t`) | Observed Evidence |
|---|---:|---|
| `HOOK_EMITTED` | `26.62s` | `approval_4cfc2285fd50` created (`status=PENDING_REVIEW`) |
| Deadline wait (no human tap) | `+8.02s` | Configured timeout `8s` elapsed without decision |
| `TERMINAL_SERVER_STATE` | `34.64s` | `approval_4cfc2285fd50` transitioned to **`EXPIRED`** |
| Hook terminal diagnostic | `34.64s` | `{"component":"aixion_approval_hook","provider":"CODEX","event":"terminal_decision","correlation_id":"1a68cbfe842a2595","approval_id":"approval_4cfc2285fd50","attempt":null,"decision":"deny"}` |
| Protected marker check | post-exit | **`MARKER_EXISTS_AFTER_TIMEOUT=False`** |

### Post-Timeout & Security Checks (on exact expired `approval_4cfc2285fd50`)

| Check | HTTP Status | Observed Response / Outcome |
|---|---:|---|
| Late `APPROVE` (with fingerprint) | **`409`** | `Approval cannot transition from EXPIRED to APPROVED` |
| Replay `APPROVE` (with fingerprint) | **`409`** | `Approval cannot transition from EXPIRED to APPROVED` |
| Conflicting `DENY` (with fingerprint) | **`409`** | `Approval cannot transition from EXPIRED to DENIED` |
| Token revoke (`agent_7fe6522f2265`) | **`200`** | Token revoked |
| Post-revoke consume attempt | **`401`** | `External agent token is revoked or not configured` |
| Final approval state / marker | — | `status=EXPIRED`, `marker_exists=False` |

- **Note on revocation-while-pending:** Verified post-expiry token revocation (`200` → `401`); live revocation mid-wait while an active PTY hook is polling was **not** separately re-executed in PK-11 (prior PK-08G/PK-09D proved `401` post-revoke).
- **Control check:** No Pixel tap fabricated in PK-11. Benign timely-approval control remains proven by **PK-09D** (`approval_88830267f2cc`, real founder Pixel **Approve** → hook `"allow"`, marker created, replay `409`; `approval_f5346a748a27`, real founder Pixel **Deny** → hook `"deny"`, marker absent, replay `409`).
- **Source code edits required:** **None** — existing `integrations/codex/aixion_permission_request_hook.py` already failed closed cleanly on deadline expiry.

---

## 3. Automated Regression Results (Phase 3)

| Suite | Result | Classification |
|---|---|---|
| Discovery & handoff (`test_session_discovery.py`, `test_project_discovery.py`, `test_handoff_routes.py`, `test_handoff_envelope.py`) | **`14 passed, 0 failed, 0 errors`** (`10.73s`) | **`PASS`** |
| PostgreSQL-only (`-p tests.postgres_external_agent_auth_fixtures`: `test_postgres_codex_installed_hook.py`, `test_postgres_external_agent_auth_repository.py`, `test_postgres_external_agent_auth_snapshot.py`) | **`9 passed, 25 skipped, 0 failed, 0 errors`** (`1.40s`) | **`POSTGRES_NOT_EXECUTED_ENVIRONMENT_BLOCKED`** |
| Codex hook unit/integration (`test_codex_permission_request_hook.py`, `test_codex_hook_http_integration.py`, `test_codex_workspace_hook_setup_safety.py`) | **`59 passed, 18 failed`** (`12.41s`) | **Pre-existing fixture drift** (`paths.count("/agents/approvals") == 0` — older test fixtures omit owner-only `legacy_mode: true`, so `ScopeContract` fails closed before creating an approval) |

*(No assertions weakened, no tests skipped/deleted, no production code edited.)*

---

## 4. Cleanup & Remaining Gates

- **Cleanup verified:** isolated `uvicorn` killed (`task-5495`), `PORT_18088_FREE`, `adb reverse --list` empty, `/tmp/poket_pk11_live` removed. Live B04 `127.0.0.1:8000` and global `~/.codex` / `~/.agents` untouched.
- **Remaining open gates:**
  1. **PK-08 GitHub-hosted private PR CI:** `PARTIAL_BLOCKED` (`$0` spend)
  2. **PostgreSQL-only integration suite:** `POSTGRES_NOT_EXECUTED_ENVIRONMENT_BLOCKED`
  3. **Codex hook unit fixtures:** 18 pre-existing `ScopeContract` `legacy_mode` fixture updates (separate hygiene slice).
- **One smallest justified next action:** Update the 18 pre-existing Codex hook test fixtures to pass an explicit owner-only `legacy_mode` config (or valid `ScopeContract`), restoring 100% green unit/HTTP coverage for `aixion_permission_request_hook.py` without weakening `ScopeContract`.
