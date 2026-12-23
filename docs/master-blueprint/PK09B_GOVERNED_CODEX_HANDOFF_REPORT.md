# Poket — PK-09B Governed Codex Handoff, API & Human Acceptance Report

**Date:** 2026-12-23 (IST) / 2026-12-23T09:55Z  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `f94ddf851493ba1bf6911cd0c616eb43e25cd96e`  
**PK09B_STATUS:** **`PARTIAL_BLOCKED`** *(feature-flagged `/handoffs` HTTP API + live `agy 1.6.3` → `codex-cli 0.167.0` disposable write pilot **PASS**; Codex `PermissionRequest` escalation **`PERMISSION_HOOK_NOT_EXERCISED`**; genuine human acceptance decision **NOT simulated** — stopped cleanly at `HUMAN_REVIEW_PENDING`).*  
**PK-08 Hosted PR CI:** **`PARTIAL_BLOCKED`** (kept separate; all repos private, `$0` spend).

---

## 1. Feature-Flagged HTTP Surface (`backend/app/handoff_routes.py`)

Mounted on `backend/app/main.py`, **disabled by default** unless `AIXION_HANDOFF_ROUTES_ENABLED=true`. When disabled, every endpoint returns **`404 Handoff routes are disabled`** with zero state mutation.

| Method & Path | Auth | Guards |
|---|---|---|
| `POST /handoffs` | Human `OWNER`/`MAINTAINER` | Workspace ownership, immutable `HandoffEnvelope`, secret guard, expiry |
| `POST /handoffs/{id}/acknowledge` | External agent (`X-Aixion-Agent-Id`/`Token`) | `401` revoked, `403` wrong provider/workspace/project, `409` stale SHA/hash/expired/duplicate |
| `POST /handoffs/{id}/start` | External agent | Acknowledged session binding, expiry |
| `POST /handoffs/{id}/result` | External agent | Acknowledged session binding, `409` conflicting result hash |
| `POST /handoffs/{id}/request-review` | Human `OWNER`/`MAINTAINER` | Workspace ownership, valid transition |
| `POST /handoffs/{id}/decision` | Human `OWNER`/`MAINTAINER` ONLY | Provider rejected (`401`/`403`), `expected_result_hash` + `expected_source_commit_sha` (`409`), `human_actor` bound to authenticated `user.id`, returns `merged: false, released: false` |
| `GET /handoffs/{id}` & `/events` | Authenticated human | Workspace isolation (`403` cross-workspace) |

## 2. Automated Test Results

- Command: `pytest -q tests/test_handoff_routes.py tests/test_handoff_envelope.py tests/*pairing* tests/*delivery* tests/*governed* tests/*context* tests/*agent_auth*`
- Result: **`67 passed, 24 skipped, 1 warning in 1.73s`**
  - `24` skipped: PostgreSQL-only tests requiring `AIXION_DATABASE_URL` (not configured in local SQLite run).
  - `1` warning: pre-existing `StarletteDeprecationWarning` (`fastapi/testclient.py:1`).

## 3. Live Pilot Evidence (`127.0.0.1:18088`, isolated DB, zero touch to live B04 `8000`)

- **Source (`ANTIGRAVITY`, `agy 1.6.3`):** `rc=0`, `conversation_id: bc1fa2fa-4d0d-4031-aa13-5c07ad677d89`, `status: SUCCESS`.
- **Create (`POST /handoffs`):** `201 Created`, `handoff_id: hoff_f3035a4147e6`, `envelope_hash: sha256:f7a72817508aab27c47f661e7cfd8c007c80d3990638acb4a00e8eddb3861180`, `context_packet_hash: sha256:b66a93a0aed949c5d2bbd4fc36cc589bcd47acbda22e170e953890bef396a4c7`, `source_commit_sha: f94ddf851493ba1bf6911cd0c616eb43e25cd96e`.
- **Target (`CODEX`, `codex-cli 0.167.0`, `-s workspace-write --json` in `/tmp/poket_pk09b_live/work`):**
  - `rc=0`, `thread_id: 01a2a252-cde4-7b50-8e23-ea66fa56a307`
  - Created files: **ONLY `['handoff_result.txt']`** (no repo mutation, no network)
  - **`result_hash`:** **`sha256:6b5dcf57e2bafcda22336317cf4fbfd5d9fb7d0b3eb0866664e81b64d429d0ca`**
  - **Codex `PermissionRequest` hook:** **`PERMISSION_HOOK_NOT_EXERCISED`** (zero permission events emitted under `-s workspace-write` for workspace-local file write; not synthesized).
- **Live HTTP negative security checks:**
  - Provider self-accept (`POST /decision` with Codex agent headers) → **`401 Unauthorized`**
  - Tampered `expected_result_hash` → **`409 Conflict`**
- **Final state:** **`HUMAN_REVIEW_PENDING`** (`review_independence: INDEPENDENT`, `merged: false`, `released: false`).
- **Event trail:**
  1. `hev_a76f6b1cd0bb` (`handoff.prepared`)
  2. `hev_d051508be9c4` (`handoff.target_acknowledged`)
  3. `hev_ed6273c04b7e` (`handoff.target_running`)
  4. `hev_443ffcd5a08b` (`handoff.result_submitted`)
  5. `hev_668ff0d8f998` (`handoff.human_review_pending`)

## 4. Cleanup & Remaining Gates

- Stopped isolated `uvicorn` daemon on `127.0.0.1:18088`; deleted temporary `/tmp/poket_pk09b_live/seed.json`.
- Zero changes to `main`, `integ/b04-v4-remote`, live B04 `127.0.0.1:8000`, DNS, global provider configs, GitHub App permissions, billing, or `docs/build-scope.json`.
- **Open items keeping PK-09B `PARTIAL_BLOCKED`:**
  1. Genuine human acceptance decision UI/tap on Pixel (currently stopped safely at `HUMAN_REVIEW_PENDING`).
  2. Safe Codex `PermissionRequest` escalation test (`PERMISSION_HOOK_NOT_EXERCISED` under `-s workspace-write`).
- **Separate open gate:** **PK-08 GitHub-hosted PR CI = `PARTIAL_BLOCKED`** (all repos private, `$0` spend).
