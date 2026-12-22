# Poket — Stage A Webhook/Persistence Implementation & Stage B Owner Approval Request

**Date:** 2026-12-23 (IST)  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base Checkpoint:** `d84f95ea78261ec1e40d4adb6833dcb7a8668bfb`  
**Migration ID:** `20261223_delivery_github_mvp_v1`  
**Scope Status:** **Stage A complete locally** · **Stopped at Stage B owner approval boundary** (zero GitHub Apps registered, zero repos created, zero DNS/tunnel changes, live B04 process untouched).

---

## Stage A — Local Backend Integration & Persistence Delivered

1. **`backend/app/delivery/persistence.py`** (`SQLiteDeliveryRepository` for local tests & staging rehearsal):
   - Transactional schema with `PRIMARY KEY` constraints for concurrent duplicate-delivery idempotency across restarts:
     - `delivery_schema_migrations`
     - `delivery_github_installations`
     - `delivery_github_repos`
     - `delivery_github_webhook_deliveries`
     - `delivery_story_events`
   - Includes explicit `migrate()` and `rollback()` methods.
   - **Note (no silent production fallback):** PostgreSQL production adapter must reuse this exact schema with `INSERT ... ON CONFLICT DO NOTHING` before multi-worker cloud rollout.
2. **`backend/app/delivery/webhook_routes.py`** (`build_github_webhook_router`):
   - **Disabled by default** (`enabled=False` → `HTTP 404`; **not** mounted on live B04 `backend/app/main.py`).
   - Hard `1 MiB` payload size guard (`HTTP 413`).
   - Strict event allowlist (`installation`, `installation_repositories`, `pull_request`, `check_run`, `push` → `HTTP 400`).
   - Raw-bytes `X-Hub-Signature-256` verification (`hmac.compare_digest` → `HTTP 401`, zero secret echo).
   - Atomic `delivery_id` idempotency (`DUPLICATE_IGNORED`, `200`).
   - Tenant isolation (`403`), removed repo (`403`), revoked installation (`409`), stale out-of-order protection (`STALE_IGNORED`).
3. **`backend/tests/test_delivery_stage_a.py`** — verifies all guards, concurrent duplicate delivery (`ThreadPoolExecutor`), restart recovery, cross-tenant denial, removal, revocation, and rollback.

### Verification Results
- `pytest -q tests/test_delivery_stage_a.py tests/test_delivery_slice.py tests/test_agent_pairing_routes.py tests/test_notifications.py tests/test_b04_remote_simulation.py tests/test_approval_expiry_repository_scope.py tests/test_store_persistence_authority.py`
- Result: **`69 passed, 1 warning in 3.20s`** (only pre-existing `StarletteDeprecationWarning` from `fastapi/testclient.py:1`).

### Staging Runbook & Rollback
- **Start isolated staging webhook process** (separate port `8001`, separate SQLite DB, **never** on live B04 port `8000`):
  - Set `AIXION_GITHUB_WEBHOOK_ENABLED=true`, `AIXION_GITHUB_WEBHOOK_SECRET_FILE=<0600 path outside git>`.
- **Rollback:** Stop staging process → call `repository.rollback()` (drops only `delivery_*` tables; zero impact on B04 tables).

---

## Stage B — Owner Approval Request (STOPPED HERE)

Please explicitly approve (or modify) **every item below** before Stage C begins:

| Item | Proposed Exact Scope |
|---|---|
| GitHub Account | `ramgolladi1503-sys` |
| Disposable Private Repo | `ramgolladi1503-sys/poket-sandbox-test` (**new, private, empty**, deleted on teardown) |
| GitHub App Name & Owner | `poket-sandbox-dev-20261223`, owned by `ramgolladi1503-sys`, installed **only** on `poket-sandbox-test` |
| App Permissions (Read-Only) | `Metadata: read`, `Contents: read`, `Pull requests: read`, `Checks: read`, `Actions: read` (**no write permissions, no merge, no branch protection bypass**) |
| Subscribed Webhooks | `installation`, `installation_repositories`, `pull_request`, `check_run`, `push` |
| Separate Test Actor (for PR/Actions) | Existing founder `gh` CLI identity (`ramgolladi1503-sys`) creating **1 test branch + 1 test PR** on `poket-sandbox-test` only (clearly separate from App identity) |
| Isolated Staging Webhook URL | Separate temporary Cloudflare Tunnel route or port `8001` **isolated from live B04 `8000`** (`aixioncontroltower.aixionlab.com` B04 process untouched) |
| Secret Storage / Rotation / Teardown | Webhook secret & App `.pem` stored strictly in `/tmp/poket_github_sandbox/` (`chmod 600`, outside Git). Teardown: uninstall/delete App, delete `poket-sandbox-test`, delete `/tmp/poket_github_sandbox/`, run `rollback()` |

### Proposed Status Register Checkpoint (Append-Only — NO Promotion)
- **PK-05 / PK-06 / PK-07:** Remain **`IMPLEMENTED_UNVERIFIED`** until Stage C live sandbox acceptance completes.
- **PK-10 / PK-11 (Web Dashboard):** Remain **`PLANNED`**.
- **`docs/build-scope.json`:** Unchanged at `active: "B04"`.
MD