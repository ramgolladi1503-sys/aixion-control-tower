# Poket — PK-09A Governed Multi-Provider Handoff Foundation Report

**Date:** 2026-12-23 (IST) / 2026-12-23T09:39Z  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `475aea9873e7de04b0c4a546883209165188b9c9`  
**PK09A_STATUS:** **`PASS_LIVE_HANDOFF`** (bounded read-only handoff between **real** `agy 1.6.3` and **real** `codex-cli 0.167.0` processes using canonical `HandoffEnvelope`, durable SQLite state machine, and stopping strictly at **`HUMAN_REVIEW_PENDING`** with **no** auto-accept).  
**PK-08 Hosted PR CI:** **`PARTIAL_BLOCKED`** (kept separate; all repos private, `$0` spend).

---

## 1. Verified Provider Capability Differences (2026-12-23)

| Capability | `ANTIGRAVITY` (`agy 1.6.3`) | `CODEX` (`codex-cli 0.167.0`) |
|---|---|---|
| Hook event | `PreToolUse` (`.agents/hooks.json`) | **`PermissionRequest` ONLY** (`.codex/hooks.json`; must **NOT** use `PreToolUse` because Codex docs note failed/timed-out `PreToolUse` may fail open) |
| Pause/resume scope | Intercepts matched tool calls; returns `auto_approve`/`allow`/`deny` | Only fires when Codex is about to show a permission prompt (`-s workspace-write` auto-permitted commands do **not** emit `PermissionRequest`) |
| Liveness heartbeat | Yes (15 s invocation lease refresh) | No |
| Invocation ID | Hook-bound invocation ID | `PermissionRequest` lacks documented `tool_use_id`; random per-callback ID |
| Non-interactive exec | `agy --output-format json -p=...` | `codex exec --json -s read-only ...` |

## 2. Implementation

- **[integrations/handoff_envelope.py](../../integrations/handoff_envelope.py)**
  - Canonical immutable `HandoffEnvelope` (`version = 1`, `handoff_id`, `workspace_id`, `project_id`, `story_id`, `task_id`, source/target provider & session, `context_packet_hash`, `source_commit_sha`, `scoped_objective`, `allowed_artifacts`, `expires_at`, `provenance`, `envelope_hash`).
  - Secret guard rejects forbidden keys (`token`, `access_token`, `api_key`, `password`, `secret`, `private_key`, `authorization`) and unredacted secret patterns.
  - Durable SQLite tables (`provider_handoffs`, `provider_handoff_events`) with `BEGIN IMMEDIATE` transactional claims.
  - Strict state machine: `PREPARED → TARGET_ACKNOWLEDGED → TARGET_RUNNING → RESULT_SUBMITTED → HUMAN_REVIEW_PENDING → ACCEPTED` with terminal `REJECTED`, `EXPIRED`, `BLOCKED`.
  - Acknowledgement is **never** treated as completion.
  - `review_independence` is explicitly `INDEPENDENT` only across different providers, else `NON_INDEPENDENT`.
  - `decide_handoff()` blocks provider/agent self-approval (`HUMAN_DECISION_REQUIRED`).
- **[backend/tests/test_handoff_envelope.py](../../backend/tests/test_handoff_envelope.py)**
  - Covers valid full lifecycle, idempotent re-ack, restart recovery, wrong target provider, wrong workspace/project, wrong packet hash, stale source SHA, revoked credential, expiry, secret rejection, tampered envelope, concurrent multi-threaded race claim, conflicting result rejection, same-provider `NON_INDEPENDENT` provenance, and human-only `ACCEPTED` / `BLOCKED` transitions.

## 3. Automated Test Results

- Command: `pytest -q tests/test_handoff_envelope.py tests/*pairing* tests/*delivery* tests/*governed* tests/*context* tests/*agent_auth*`
- Result: **`65 passed, 24 skipped, 1 warning in 1.40s`** (24 skipped = PostgreSQL-only tests without `AIXION_DATABASE_URL`; pre-existing `StarletteDeprecationWarning`).

## 4. Live Two-Provider Read-Only Handoff Evidence (`REAL_AGY` → `REAL_CODEX`)

- **Source (`ANTIGRAVITY`, `agy 1.6.3`):** `rc=0`, `conversation_id: 39620dfc-edd6-47b6-ba05-1e2c03ead961`, `status: SUCCESS`, `response: PK09A_SOURCE_READY`.
- **Envelope:**
  - `handoff_id`: **`hoff_5976416c52a3`**
  - `source_commit_sha`: `475aea9873e7de04b0c4a546883209165188b9c9`
  - `context_packet_hash`: `sha256:1ecb320ff077ab159bde19d334bf89d67e0c53a3e8b502158808483dce1bfc5c`
  - `envelope_hash`: `sha256:ba622cb451d5bcf483d1b538b0c2e0cc91017f667393226746dfbc5415b2ba85`
- **Target (`CODEX`, `codex-cli 0.167.0`, `-s read-only --json`):** `rc=0`, `thread_id: 01a2a244-7d53-7ea0-8a25-bb54d8c43ca0`, echoed exact `handoff_id`, `context_packet_hash`, `envelope_hash`, and `status: "PK09A_TARGET_ACK"`.
- **Result hash:** `sha256:ebc0bc8483903a74740b53c633fa346f288ed7d85b81bab5c34c9e09d9b4dd0d`
- **Final state:** **`HUMAN_REVIEW_PENDING`** (NOT auto-accepted; `review_independence: INDEPENDENT`)
- **Durable event IDs:**
  1. `hev_c6e8171aa03d` (`handoff.prepared`)
  2. `hev_695ad677ca3c` (`handoff.target_acknowledged`)
  3. `hev_7a288eae48f0` (`handoff.target_running`)
  4. `hev_520ab5aa6a43` (`handoff.result_submitted`)
  5. `hev_7d4cd7f285b7` (`handoff.human_review_pending`)

### Explicit Scope Disclosure (Real vs. Not Yet Exercised)
- **Real:** Both `agy 1.6.3` and `codex-cli 0.167.0` executed as genuine subprocesses with zero global config edits and zero mock callbacks.
- **Not exercised in this read-only probe:** Codex `PermissionRequest` escalated hook pause/resume (no mutating command was run), and final human `ACCEPTED` decision (intentionally stopped at `HUMAN_REVIEW_PENDING` — no synthetic human approval).

## 5. Safeguards & Remaining Gate

- Protected resources untouched: `main`, `integ/b04-v4-remote`, live B04 `127.0.0.1:8000`, DNS, GitHub billing/App permissions, global provider configs, `docs/build-scope.json`, shared Gradle caches.
- **PK-08 GitHub-hosted PR CI:** **`PARTIAL_BLOCKED`** (kept separate; all repos private, `$0` spend).
