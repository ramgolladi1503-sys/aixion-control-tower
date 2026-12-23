# Poket — A2 Closure Report (PostgreSQL 17.11 + Pairing Parity)

**Date:** 2026-12-24 (IST)  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `e1815e5832e6acc32b4a2896ee3bad6396f5c882` (A2 v1.28)  
**A2_STATUS:** **`PASS_VERIFIED`** *(original 25-file PostgreSQL 17.11 matrix **`390/390`**, new real PostgreSQL pairing concurrency/security test **`1/1`**, SQLite pairing + PK-12 Codex hook + discovery suite **`80 passed, 1 skipped`**, zero production security weakening).*  
**A1_STATUS (unchanged, kept explicitly OPEN):** **`PARTIAL_BLOCKED`** *(return to A1 fresh FCM lock-screen push + live Codex public-HTTPS timeout next).*

---

## 1. What Changed (Minimal, Production-Safe)

1. **PostgreSQL migration (`pg_0041_agent_pairing_codes`) in [postgres_database.py](../../backend/app/postgres_database.py):**
   - Idempotent `CREATE TABLE IF NOT EXISTS agent_pairing_codes` (`pairing_id` PK, `workspace_id` FK, unique 64-char `code_hash`, `created_by_user_id`, `expires_at`, `used_at`, `credential_claimed`, `payload JSONB`) + index `idx_agent_pairing_codes_workspace_hash`.
2. **PostgreSQL pairing path in [agent_pairing_routes.py](../../backend/app/agent_pairing_routes.py):**
   - `_pg_connect()` selects the lifespan-owned PostgreSQL runtime when `postgres_auth_enabled` is active and **fails closed** (no silent SQLite fallback) if unavailable.
   - `redeem_pairing_code()` uses `SELECT pairing_id, payload FROM agent_pairing_codes WHERE code_hash=%s FOR UPDATE` inside a single PostgreSQL transaction so concurrent redemptions succeed **at most once**.
   - `get_pairing_code_status()` atomically marks `credential_claimed=TRUE` under `FOR UPDATE`.
   - `_append_audit()` writes pairing audit events directly to PostgreSQL `audit_events` in PG mode (zero plaintext pairing codes or credentials).
3. **18 pre-existing installed-hook / route-flow PG test fixtures repaired (test-only):**
   - Added explicit per-test `0o600` owner-only `legacy_mode: true` config helpers in `test_postgres_codex_installed_hook.py` (4), `test_postgres_antigravity_installed_hook.py` (8), `test_postgres_codex_revocation_process.py` (1), and `test_postgres_approval_route_flow.py` (5, incl. `_retry_antigravity_hook_in_fresh_process`).
   - Zero edits to `ScopeContract`, `setup_workspace.py`, or hook security logic.
4. **New real PostgreSQL pairing test [test_postgres_agent_pairing.py](../../backend/tests/test_postgres_agent_pairing.py):**
   - Covers idempotent migration, hashed-at-rest (`SHA-256`), zero plaintext in DB/audit, cross-workspace `403`, invalid `404`, **6 concurrent redemptions → `[200, 409, 409, 409, 409, 409]`**, one-time token claim (`PAIRED` → `CLAIMED`), revoke `200` → post-revoke `401`, expired `409`, and restart replay `409`.

---

## 2. Verified Test Matrix (PostgreSQL 17.11, `127.0.0.1:55432`)

| Suite | Result | Notes |
|---|---|---|
| **Original 25-file PostgreSQL integration matrix** | **`390 passed, 0 failed, 0 errors, 0 skipped`** | `389/390` in batch (`215.68s`) + `1/1` (`test_postgres_same_invocation_recovers_after_fresh_api_process`, `2.14s`) after patching spawned-process helper |
| **New PostgreSQL pairing suite (`test_postgres_agent_pairing.py`)** | **`1 passed, 0 failed, 0 errors, 0 skipped`** (`1.25s`) | Real FastAPI PG lifespan, `SELECT ... FOR UPDATE`, 6-thread race |
| **SQLite pairing + PK-12 Codex hook + discovery suite** | **`80 passed, 1 skipped, 0 failed, 0 errors`** (`14.70s`) | Includes `test_codex_permission_request_hook.py`, `test_codex_hook_http_integration.py`, `test_codex_workspace_hook_setup_safety.py`, `test_session_discovery.py`, `test_project_discovery.py` |

---

## 3. Cleanup & Remaining Open Gates

- **Cleanup verified:** disposable PostgreSQL stopped (`pg_ctl stop -m fast`), `PORT_55432_FREE`, `PORT_5432_UNTOUCHED`, `PORT_8000_UNTOUCHED`, `adb reverse --list` empty, `/tmp/poket_a2c_pgdata` / `pgsock` / `pg.log` removed.
- **Unresolved gates (unchanged):**
  1. **A1 (`PARTIAL_BLOCKED`):** fresh FCM lock-screen approval + live Codex `PermissionRequest` 8s timeout over public HTTPS.
  2. **PK-08 (`PARTIAL_BLOCKED`):** GitHub-hosted private PR CI (`$0` spend).
  3. **A3 (`OPEN`):** Integrate `feat/poket-colorful-minimalism-ui` (`f4dda59`) and `feat/poket-bridge-installer-v1` (`bfaf5a0`; requires `docs/build-scope.json` amendment for `bridge/`).
- **Recommended next step:** Return to **A1 completion** (fresh FCM lock-screen approval + live Codex public-HTTPS timeout), then proceed to **A3**.
