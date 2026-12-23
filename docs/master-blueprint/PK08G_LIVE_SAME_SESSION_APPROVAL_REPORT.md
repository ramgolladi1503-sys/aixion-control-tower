# Poket — PK-08G Real Paired-Token Approval & Revocation Report

**Date:** 2026-12-23 (IST) / 2026-12-23T08:33Z  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `a2a9c6bfd81e36f338968ef1b2dfeab0a8f0782d`  
**Prior PK-08G Checkpoint:** `d378e33c7356c94c6f7a58219fd23d15c2d96d16`  
**PK08G_STATUS:** **`PASS_LIVE_SAME_SESSION_APPROVAL`** (Phase 1 revoked-header proof **PASS**; Phase 2 real paired `agy 1.6.2` hook pause + live 300 s **timeout fail-closed PASS**; Phase 3 genuine **human Pixel Approve tap** → **same-session `agy 1.6.2` resume** → marker created + **HTTP 409 duplicate/conflict replay protection PASS**).

---

## 1. Phase 1 — Revoked Credential Header Proof (`PASS`)

Confirmed exact header contract in `backend/app/agent_auth.py`: **`X-Aixion-Agent-Id` + `X-Aixion-Agent-Token`** (explaining why PK-08F's `Authorization: Bearer` call hit `missing_credentials`).

Tested against isolated backend `127.0.0.1:18088` (`/tmp/poket_pk08g_live/pk08g.sqlite3`, zero touch to live B04 port `8000`):

| Case | Result | Audit Reason (`agent.auth_failed`) |
|---|---|---|
| (a) Missing headers | **`401 Missing external agent credentials`** | `missing_credentials` |
| (b) Valid paired credential **before** revoke | **Authenticated** (`422` only on minimal test body) | *(none — passed auth)* |
| (c) Wrong `X-Aixion-Agent-Id` + valid token | **`401 External agent is not active`** | `unknown_agent` |
| (d) Exact same credential **after** `POST /agents/{id}/token/revoke 200` | **`401 External agent token is revoked or not configured`** | **`token_revoked_or_missing`** |

## 2. Phase 2 — Real Paired `agy 1.6.2` Hook Pause & Timeout Fail-Closed (`PASS`)

- **Paired Agent:** `agent_2303fa5b6c3d` (via `pair_a00af2266acb`)
- **Attempt 1 (timeout fail-closed):**
  - `conversation_id`: `06f74ec5-25ac-47bc-b33a-f34f6834dc4f`
  - `approval_id`: `approval_0c5e0f2c7702`
  - `invocation_id`: `antigravity:v1:bd459b0ab812bbb6730a04e6ec29341612aee1cbf8d2bd47e905c943829e1c26`
  - Backend status: **`EXPIRED`** (`updated_at=2026-12-23T03:06:13.364301Z`), `duration_seconds: 312.33`, marker **ABSENT**.
- **Attempt 2 (timeout fail-closed, preserved in same DB):**
  - `approval_id`: `approval_edc67ae88f5d`
  - Backend status: **`EXPIRED`** (`updated_at=2026-12-23T07:56:20.543833Z`), marker **ABSENT**.

## 3. Phase 3 — Genuine Human Pixel Approve Tap & Same-Session Resume (`PASS`)

- **Device:** Google Pixel 10 Pro Fold (`61191FDCG000KZ`), isolated backend `127.0.0.1:18088` (`/tmp/poket_pk08g_live/pk08g.sqlite3`, log `/tmp/poket_pk08g_live/uvicorn_resume.log`).
- **Paired Agent:** `agent_2303fa5b6c3d` (via `pair_a00af2266acb`, `ANTIGRAVITY`, `agy 1.6.2`).
- **Zero ADB tap on Approve, zero auto-approval, zero DB seeding:** Founder physically saw both pending requests on the Pixel Approvals tab and tapped **Approve**.
- **Live HTTP & DB sequence:**
  - `approval_e83485a4576c` (`inv=antigravity:v1:5969381a262909fd2164f2872f3b73d240773a0bff0f5e1451338127aba69424`):
    - `GET /approvals/approval_e83485a4576c` → `200 OK`
    - `POST /approvals/approval_e83485a4576c/decision` → `200 OK` (`APPROVED`, `updated_at=2026-12-23T08:31:55.914870Z`)
    - `POST /agents/approvals/approval_e83485a4576c/consume` → `200 OK`
  - `approval_c6d9a35e746e` (`inv=antigravity:v1:16fbb49a106802becc99fae2011ef68e8212f0027c040e3fccc878b089e54ff1`):
    - `GET /approvals/approval_c6d9a35e746e` → `200 OK`
    - `POST /approvals/approval_c6d9a35e746e/decision` → `200 OK` (`APPROVED`, `updated_at=2026-12-23T08:32:00.400334Z`)
    - `POST /agents/approvals/approval_c6d9a35e746e/consume` → `200 OK`
- **Same-session `agy 1.6.2` completion:**
  - `conversation_id`: **`bd531349-1bd3-4de3-a910-8049c616f889`**
  - `status`: **`SUCCESS`**, `duration_seconds`: **`276.098048`**, `num_turns`: `1`
  - Marker file: **`/tmp/poket_pk08g_live/pk08g_resume_marker.txt`** (`27` bytes, content: **`PK08G_SAME_SESSION_RESUMED`**)

## 4. Phase 4 — Duplicate & Conflicting Decision Replay Protection (`PASS`)

Tested against the live isolated backend `127.0.0.1:18088` immediately after resume:

| Approval ID | Replay Action | HTTP Status | Backend Detail |
|---|---|---|---|
| `approval_e83485a4576c` | `POST /decision` (`DENY`) | **`409 Conflict`** | `Approval cannot transition from APPROVED to DENIED` |
| `approval_e83485a4576c` | `POST /decision` (`APPROVE`) | **`409 Conflict`** | `Approval cannot transition from APPROVED to APPROVED` |
| `approval_c6d9a35e746e` | `POST /decision` (`DENY`) | **`409 Conflict`** | `Approval cannot transition from APPROVED to DENIED` |
| `approval_c6d9a35e746e` | `POST /decision` (`APPROVE`) | **`409 Conflict`** | `Approval cannot transition from APPROVED to APPROVED` |

## 5. Cleanup & Remaining Separate Gates

- Removed temporary `adb reverse tcp:18088`; verified `adb reverse --list` is empty.
- Stopped isolated PK-08G `uvicorn` daemon on `127.0.0.1:18088`.
- **Zero changes** to `main`, `integ/b04-v4-remote`, `docs/build-scope.json`, DNS, global provider configs, or live B04 port `8000`.
- **Separate open gates (NOT claimed closed):**
  1. Native CameraX/MLKit QR scanner (code-entry / QR JSON paste fallback active).
  2. PK-08 GitHub-hosted PR CI (`PARTIAL_BLOCKED`, all repos private, `$0` spend).
