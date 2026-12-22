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
