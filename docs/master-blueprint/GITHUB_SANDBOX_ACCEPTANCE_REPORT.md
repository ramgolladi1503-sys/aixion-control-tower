# Poket — Live Sandbox GitHub App Acceptance Report

**Date:** 2026-12-23 (IST) / 2026-12-22T23:34Z  
**Branch:** `feat/poket-delivery-slice-v1`  
**Verified Baseline Commit:** `8f12992d89be52809546509c1bb9b61c48c89b9d`  
**Verdict:** **`BLOCKED`** — awaiting explicit owner approval and GitHub App credentials (live acceptance **not** simulated).

---

## 1. Independent Inspection & Mismatches Found

- **Git state verified:** clean worktree `/Users/madhuram/AixionLab/poket-delivery-wt` on `feat/poket-delivery-slice-v1` at `8f12992d89be52809546509c1bb9b61c48c89b9d`.
- **Pytest re-verified:**
  ```text
  67 passed, 1 warning in 3.12s
  ```
  Exact warning: `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.` (`fastapi/testclient.py:1` — dependency warning only, not an application defect).
- **Mismatches / Gaps vs. Live Acceptance Readiness:**
  1. **No FastAPI webhook/delivery routes mounted yet:** `backend/app/main.py` does **not** import or mount `backend/app/delivery/`. Currently `GitHubAppService`, `build_context_packet`, and `StoryLifecycleEngine` exist as verified Python library modules (`IMPLEMENTED_UNVERIFIED` live).
  2. **In-memory state only:** `GitHubAppService._installations`, `_processed_deliveries`, `ProjectAuthorityRecord`, and `StoryLifecycleEngine` do not yet have SQLite/PostgreSQL persistence tables (required for restart durability and multi-worker webhook idempotency).
  3. **No GitHub App credentials configured:** `GITHUB_APP_*` and `GITHUB_WEBHOOK_*` env vars are absent. `gh` CLI is signed in as `ramgolladi1503-sys` (`gho_...` OAuth token), which is **not** a substitute for a least-privilege GitHub App installation.
  4. **No authorized disposable repository or webhook ingress:** No sandbox repository has been created/selected, and no public `/webhooks/github` route has been exposed on `aixioncontroltower.aixionlab.com`.

## 2. Proposed Least-Privilege Sandbox GitHub App Plan (Awaiting Approval)

Before registering or installing anything, please review the exact permissions and consequences:

| Setting | Proposed Sandbox Value | Why / Least-Privilege Guarantee |
|---|---|---|
| App Name | `poket-sandbox-dev-<suffix>` | Isolated from production; easy to delete after testing |
| Target Repository | **1 newly created private disposable repo** (e.g., `ramgolladi1503-sys/poket-sandbox-test`) | Selected-repository install only; **no access** to `aixion-control-tower` or other repos |
| `Metadata` | **Read-only** | Required by GitHub Apps |
| `Contents` | **Read-only** (Phase 1) | No branch/file writes until a separate write-authorization test is approved |
| `Pull requests` | **Read-only** (Phase 1) | Sync PR refs & head SHAs; **no merge, no close, no branch-protection bypass** |
| `Checks` & `Actions` | **Read-only** | Sync CI pass/fail status bound to exact `commit_sha` |
| Subscribed Webhooks | `installation`, `installation_repositories`, `pull_request`, `check_run`, `push` | Matches `GitHubAppService.process_webhook` handlers |
| Webhook URL | `https://aixioncontroltower.aixionlab.com/webhooks/github` | Routed through existing Cloudflare Tunnel `poket-mac` (0 new ports, 0 DNS changes) |
| Secret Storage | Local `0600` file outside Git (App private key + webhook secret) | Never committed, never pasted into chat |

**Consequences:**
- Creating the disposable repo + sandbox GitHub App affects **only** that single test repository.
- Uninstall/delete removes all access immediately.
- Zero changes to `main`, `aixion-control-tower` branch protections, `docs/build-scope.json`, DNS, or global agent configs.

## 3. Append-Only Capability Status Checkpoint (v1.3 — 2026-12-23)

- **PK-05 (GitHub App MVP):** Remains **`IMPLEMENTED_UNVERIFIED`** (blocked at owner approval + sandbox App registration; HTTP route + DB persistence not yet wired).
- **PK-06 (Versioned Project Authority Store + context packets):** Remains **`IMPLEMENTED_UNVERIFIED`** (persistence + live agent consumption pending).
- **PK-07 (Governed story + defect lifecycle):** Remains **`IMPLEMENTED_UNVERIFIED`** (live PR/CI/human-gate proof pending).
- **PK-08 (Single-provider story pilot):** Remains **`PLANNED`**.
- **PK-10 / PK-11 (Web dashboard):** Remain **`PLANNED`** (not in development).

## 4. Exact Next Gate Recommendation

1. **Owner Approval Request:** Confirm whether to:
   - Wire `POST /webhooks/github` + SQLite/PostgreSQL persistence for `delivery/` on `feat/poket-delivery-slice-v1`, **and**
   - Create **1 private disposable repo** (`poket-sandbox-test`) + **1 sandbox GitHub App** with the read-only permissions table above.
2. **Do not claim live PK-05 acceptance** until a real PR, signed webhook, replay `DUPLICATE_IGNORED`, stale `STALE_IGNORED`, Actions pass/fail, removed-repo `403`, revoked-installation `409`, and SHA-bound human decision are captured with sanitized evidence.

---

## 5. Stage C — Live Sandbox Acceptance Evidence (2026-12-23 IST)

- **Owner authorization received** for `ramgolladi1503-sys/poket-sandbox-test` + `poket-sandbox-dev-20261223` (installation `196309567`, read-only permissions).
- **Isolated staging server:** `127.0.0.1:8001` behind isolated `cloudflared --config /dev/null --url http://127.0.0.1:8001` (`EXTERNAL_HEALTH_HTTP: 200`). Live B04 (`127.0.0.1:8000`) remained untouched (`{"status":"ok","service":"aixion-control-tower"}`).
- **PR #1:** `https://github.com/ramgolladi1503-sys/poket-sandbox-test/pull/1` (`ca4db16` → `6ddf206f46e04c4317f72e8609efd77d0e6743e6`).
- **6 genuine signed GitHub webhook deliveries received & verified (raw-bytes HMAC-SHA256):**
  - `push` (`3793bb2a-fe62-11f1-925e-d1aafb891e43`)
  - `pull_request` (`37f2b062-fe62-11f1-9dbe-0e616d0bee94`)
  - `check_run` × 4 (`3c1b20f2...`, `3c4f0548...`, `3c4ce6c8...`, `3fd05f8c...`) → persisted `conclusion: failure` for `6ddf206f46e04c4317f72e8609efd77d0e6743e6`
- **Live security checks:**
  - Replay of real delivery ID `3793bb2a-fe62-11f1-925e-d1aafb891e43` → **`HTTP 200 DUPLICATE_IGNORED`**
  - Invalid HMAC signature → **`HTTP 401 {"detail":"Invalid webhook signature"}`**
- **Real bug caught by live testing:** Sharing one repo-wide `last_event_at` caused `pull_request` (GitHub second-granularity `updated_at`) to be skipped as `STALE_IGNORED` after `push` (sub-second arrival timestamp). **Next fix:** track `last_event_at` per event family (`push`, `pull_request`, `check_run`).
- **Verdict:** **`PASS_LIVE_READ_ONLY_WEBHOOKS_WITH_ONE_FINDING`** (PK-05 remains pending the per-event-family ordering fix + PostgreSQL adapter; PK-06/07 remain `IMPLEMENTED_UNVERIFIED`).
