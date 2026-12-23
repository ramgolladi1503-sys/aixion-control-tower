# Poket — PK-08A Context Adapter & Check-Run Hardening Report

**Date:** 2026-12-23 (IST)  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base Checkpoint:** `a557e1d654c2e93be044c33bec964b1d035c09db`  
**Status:** **`IMPLEMENTED_UNVERIFIED`** (local adapter & check-run keying complete `73/73`; stopped at **PK-08B** live supervised-provider pilot boundary).

## Deliverables Implemented

1. **`integrations/context_adapter.py`** (stdlib-only, fail-closed):
   - Recomputes canonical `sha256:` `packet_hash` matching `backend/app/delivery/context_packet.py`.
   - Rejects before launch: `UNSUPPORTED_PROVIDER`, `PROVIDER_MISMATCH`, `CROSS_PROJECT_DENIED`, `MISSING_PACKET_HASH`, `INVALID_PACKET_HASH` (tampered), `PACKET_EXPIRED`, and `UNREDACTED_SECRET` (`ghp_`/`sk-`/PEM private keys).
   - Requires structured provider acknowledgement echoing exact **`{task_id, session_id, packet_hash}`**; missing or mismatched ack raises `MISSING_OR_MISMATCHED_ACK` and records `context_packet.ack_invalid`.
   - Durable idempotency in `delivery_story_events`: repeated/restarted launch of the same `(task_id, packet_hash)` returns `DUPLICATE_IGNORED` without re-invoking the provider.
   - Supported invocation surfaces documented honestly (`agy 1.6.2 --output-format json`, `codex-cli 0.167.0` with `.codex/hooks.json`); no desktop GUI interception assumed.
2. **Check-run identity hardening** (`backend/app/delivery/webhook_routes.py`, `backend/app/delivery/github_app.py`):
   - Keyed by **`f"{check_run.id}:{head_sha}"`** (fallback `f"{name}:{head_sha}"` if `id` absent), retaining `id`, `name`, `status`, `conclusion`, `head_sha`, `check_suite_id`, and `completed_at`.
   - Same-name checks across different IDs and SHAs remain distinct; stale `completed → in_progress` regressions rejected as `STALE_IGNORED`.
3. **`backend/tests/test_context_adapter_and_checks.py`** — adversarial tests for tampered/expired/cross-project/leaky packets, missing/mismatched ack, duplicate idempotency, and distinct same-name check runs.

## Verification Results

```text
pytest -q \
  tests/test_context_adapter_and_checks.py \
  tests/test_delivery_stage_a.py \
  tests/test_delivery_slice.py \
  tests/test_agent_pairing_routes.py \
  tests/test_notifications.py \
  tests/test_b04_remote_simulation.py \
  tests/test_approval_expiry_repository_scope.py \
  tests/test_store_persistence_authority.py

73 passed, 1 warning in 3.33s
```
Warning: pre-existing `StarletteDeprecationWarning` (`fastapi/testclient.py:1` — dependency notice only).

## Exact Missing Prerequisites for PK-08B (Live Pilot)
1. Live execution of `integrations/context_adapter.py` against a real `agy 1.6.2` or `codex-cli 0.167.0` subprocess session producing genuine `{task_id, session_id, packet_hash}` ack evidence.
2. GitHub Actions runner/billing eligibility check for `ramgolladi1503-sys/poket-sandbox-test` (run `51202718775` / job `158149536430` previously failed with `steps: []` in 7 s before workflow steps executed).
3. Genuine human decision bound to the exact passing commit SHA (`DONE ≠ RELEASED`).

- **Append-only checkpoint (v1.7 — 2026-12-23):** `PK-06`/`PK-07`/`PK-08` remain unaccepted (`IMPLEMENTED_UNVERIFIED` / `PARTIAL_BLOCKED`) until PK-08B live evidence completes.
- `main`, `integ/b04-v4-remote`, live B04 (`127.0.0.1:8000`), DNS, global provider configs, `docs/build-scope.json`, and sandbox repo/App untouched.
