# Poket — Milestone A2: Real PostgreSQL 17.11 Verification Report

**Date:** 2026-12-24 (IST)  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `84765ec60a20771e3ec66bef6da9da262a147813` (A1 checkpoint)  
**A2_STATUS:** **`PASS_CORE_POSTGRES_WITH_FIXTURE_AND_PAIRING_GAPS`** *(real **PostgreSQL 17.11** on disposable `127.0.0.1:55432/poket_a2_test` passed **`372`** tests with **0** real database/SQL defects; **`18`** installed-hook failures confirmed as pre-existing `ScopeContract` `legacy_mode` fixture drift; **`agent_pairing_codes`** remains SQLite-only).*  
**A1_STATUS (kept explicitly OPEN):** **`PARTIAL_BLOCKED`** *(A2 passing does **NOT** complete A1 — fresh FCM lock-screen push and live Codex cellular 8s timeout demonstrations remain pending).*

---

## 1. Real PostgreSQL 17.11 Test Matrix

Environment: Homebrew `postgres (PostgreSQL) 17.11`, disposable cluster `/tmp/poket_a2_pgdata`, port `55432`, unix socket `/tmp/poket_a2_pgsock`, DB `poket_a2_test` (zero touch to default `5432` or live B04 `8000`).

| Batch | Test Files | Result | Classification |
|---|---|---|---|
| **Batch 1 — Core Agent Auth, Approvals, Recovery, Notifications, Migrations, Lifespan** | `test_postgres_external_agent_auth_repository.py`, `test_postgres_external_agent_auth_snapshot.py`, `test_postgres_codex_installed_hook.py`, `test_postgres_antigravity_installed_hook.py`, `test_postgres_codex_permission_restart.py`, `test_postgres_codex_revocation_process.py`, `test_postgres_approval_repository.py`, `test_postgres_approval_route_flow.py`, `test_approval_recovery_postgres.py`, `test_postgres_migration_atomicity.py`, `test_postgres_notification_outbox.py`, `test_postgres_notification_dispatch_loop.py`, `test_postgres_lifespan_restart_e2e.py` | **`148 passed, 18 failed`** (`126.71s`) | Core PG **PASS**; 18 failures = pre-existing `ScopeContract` `legacy_mode` fixture drift |
| **Batch 2 — Auth, Audit, Connectors, Projects, Recovery, Trust, Notifications, Ops** | `test_postgres_auth_repository.py`, `test_postgres_auth_routes.py`, `test_postgres_audit_repository.py`, `test_postgres_audit_routes.py`, `test_postgres_connector_repository.py`, `test_postgres_connector_routes.py`, `test_postgres_project_routes.py`, `test_postgres_recovery_repository.py`, `test_postgres_trust_repository.py`, `test_postgres_trust_schema.py`, `test_postgres_notification_routes.py`, `test_postgres_ops_readiness.py` | **`224 passed, 0 failed, 0 errors, 0 skipped`** (`70.24s`) | **`PASS`** |
| **Combined Real PostgreSQL 17.11** | **25 PostgreSQL integration test files** | **`372 passed, 18 failed, 0 skipped`** | **0 real PG defects** |

### Direct Evidence for the 18 Installed-Hook Failures
Re-running `test_postgres_codex_installed_hook.py::test_installed_codex_permission_request_uses_postgres_for_exact_decision_and_replay` returned:
```
ScopeContract denied (UNCLASSIFIED_TASK_DENIED): Task lacks frozen ScopeContract and explicit trusted legacy_mode=true; failing closed.
```
- Affected files: `test_postgres_codex_installed_hook.py` (4), `test_postgres_antigravity_installed_hook.py` (8), `test_postgres_codex_revocation_process.py` (1), `test_postgres_approval_route_flow.py` (5).
- Zero production code changes were made; `ScopeContract` remains strictly fail-closed.

---

## 2. Real Architectural Gap Found in A2

- **`agent_pairing_codes` is SQLite-only:** `backend/app/agent_pairing_routes.py` creates/queries `agent_pairing_codes` directly via `sqlite3`, NOT PostgreSQL. Before running production customer pairing against PostgreSQL, a PostgreSQL migration + repository adapter is required.

---

## 3. Cleanup & Founder-Approved Sequence

- **Cleanup verified:** disposable PostgreSQL stopped cleanly (`pg_ctl stop`), port `55432` free, `/tmp/poket_a2_pgdata`, `/tmp/poket_a2_pgsock`, `/tmp/poket_a2_pg.log` deleted. Live B04 `8000` and `~/.cloudflared/config.yml` untouched.
- **Exact founder-approved sequence:**
  1. **A2 PostgreSQL verification** *(done — `372 passed`, 18 `legacy_mode` fixture drift, `agent_pairing_codes` PG adapter gap recorded)*
  2. **A1 completion** *(explicitly OPEN — return for FCM lock-screen push + live Codex cellular 8s timeout)*
  3. **A3 Android UI & Bridge integration** (`feat/poket-colorful-minimalism-ui` + `feat/poket-bridge-installer-v1`)
  4. **Unified product acceptance**
