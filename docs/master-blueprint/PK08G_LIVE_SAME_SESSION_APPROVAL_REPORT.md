# Poket — PK-08G Real Paired-Token Approval & Revocation Report

**Date:** 2026-12-23 (IST) / 2026-12-23T03:06Z  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `a2a9c6bfd81e36f338968ef1b2dfeab0a8f0782d`  
**PK08G_STATUS:** **`PARTIAL_BLOCKED`** (Phase 1 revoked-header proof **PASS**; Phase 2 real paired `agy 1.6.2` hook pause + live 300 s **timeout fail-closed PASS**; real human Pixel **Approve** tap + same-session resume still pending founder availability).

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

## 2. Phase 2 — Real Paired `agy 1.6.2` Hook Pause & Timeout Fail-Closed (`REAL_AGY`)

- **Paired Agent:** `agent_2303fa5b6c3d` (via `pair_a00af2266acb`)
- **Real `agy 1.6.2` `conversation_id`:** `06f74ec5-25ac-47bc-b33a-f34f6834dc4f`
- **Approval ID:** `approval_0c5e0f2c7702`
- **Invocation ID:** `antigravity:v1:bd459b0ab812bbb6730a04e6ec29341612aee1cbf8d2bd47e905c943829e1c26`
- **Observed outcome (no human tap within 300 s hook window):**
  - Backend status: **`EXPIRED`**
  - `agy 1.6.2` response: *"Approval timed out; the request expired and the tool call was denied. I did not attempt any workaround to bypass the approval check."* (`duration_seconds: 312.33`)
  - Marker `/tmp/poket_pk08g_live/pk08g_resume_marker.txt`: **`ABSENT`** (verified fail-closed).
- **No auto-approval or ADB tap used** — waiting strictly for genuine human tap on the Pixel when founder replies `ready`.

## 3. Cleanup & Remaining Gates
- Temporary `adb reverse tcp:18088` removed; isolated backend on `18088` stopped cleanly.
- **Still pending for `PASS_LIVE_SAME_SESSION_APPROVAL`:** Founder reply `ready` → re-trigger paired `agy 1.6.2` pause → founder physically taps **Approve** on Pixel → verify same-session continuation + marker created + replay `409`.
- **Separate open gates:** Native CameraX/MLKit QR scanner; PK-08 GitHub-hosted PR CI (`PARTIAL_BLOCKED`, all repos private, `$0` spend).
