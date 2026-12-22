# Poket — Stage D GitHub Event Reconciliation Report

**Date:** 2026-12-23 (IST)  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base Checkpoint:** `ee88dc795a0b77fa56d01968bcc28a841b359d2c`  
**Exit Gate Verdict:** **`PARTIAL_BLOCKED`** (`Stage D1` fixed & verified `70/70` locally; `Stage D2` live re-run paused pending confirmation of a fresh temporary tunnel URL in the sandbox GitHub App).

## Stage D1 — Local Repair Verified (`PASS`)

Replaced the single repo-wide `last_event_at` gate in both `backend/app/delivery/webhook_routes.py` and `backend/app/delivery/github_app.py` with **per-resource/event-family reconciliation**:

- **`pull_request` (keyed by PR `number`):** Compares `event_time` strictly against `pr_refs[str(num)]["updated_at"]`. A `push` with a newer sub-second timestamp can **no longer** suppress a valid `pull_request` webhook.
- **`check_run` (keyed by check `name`, stores `id`):** Compares `event_time` strictly against `check_runs[name]["completed_at"]`. Allows `in_progress → completed` transitions at equal second-granularity timestamps, while rejecting stale `completed → in_progress` regressions as `STALE_IGNORED`.
- **`push`:** Compares strictly against `repo_last_event_at` so out-of-order pushes cannot regress `last_commit_sha`.
- All existing security guards preserved: raw-bytes HMAC-SHA256 (`401`), `1 MiB` payload limit (`413`), event allowlist (`400`), atomic `delivery_id` idempotency (`DUPLICATE_IGNORED`), tenant isolation (`403`), removed repo (`403`), revoked installation (`409`), feature flag disabled by default (`404`).

### Regression Suite Result
```text
pytest -q \
  tests/test_delivery_stage_a.py \
  tests/test_delivery_slice.py \
  tests/test_agent_pairing_routes.py \
  tests/test_notifications.py \
  tests/test_b04_remote_simulation.py \
  tests/test_approval_expiry_repository_scope.py \
  tests/test_store_persistence_authority.py

70 passed, 1 warning in 3.26s
```
Warning: pre-existing `StarletteDeprecationWarning` (`fastapi/testclient.py:1` — dependency notice only).

## Stage D2 — Isolated Live Sandbox Acceptance (`BLOCKED` awaiting tunnel URL confirmation)

- Because the previous temporary `trycloudflare.com` quick tunnel was stopped at the end of Stage C, restarting it issues a new ephemeral URL that must be updated in `poket-sandbox-dev-20261223`.
- Per Stage D rules, **no GitHub App webhook URL was modified without explicit owner confirmation**.
- Sandbox resources (`ramgolladi1503-sys/poket-sandbox-test` and `poket-sandbox-dev-20261223`) remain preserved; teardown requires separate owner authorization.
- `PK-05`, `PK-06`, `PK-07` remain **`IMPLEMENTED_UNVERIFIED`** until Stage D2 live evidence completes.
- `main`, `integ/b04-v4-remote`, live B04 (`127.0.0.1:8000`), DNS, global provider configs, and `docs/build-scope.json` untouched.

---

## Stage D2 — Live Sandbox Acceptance Evidence (`PASS_STAGE_D` — 2026-12-23 IST)

- **PR #1 live commit:** `7d55a10fea728399e987ad98e2ac4bfe47057188` (previous stale SHA: `6ddf206f46e04c4317f72e8609efd77d0e6743e6`).
- **6 genuine signed GitHub webhook deliveries received & persisted** (`installation_id: 196309567`):
  - `push` (`39457ca0-fe63-11f1-8a15-58812d1bb837`, `23:55:54.972Z`)
  - `pull_request` (`39a366c6-fe63-11f1-981c-3a34e6b09eb2`, `23:55:56.487Z`, `updated_at: 23:55:54Z`) → **`pr_refs["1"]` PERSISTED** (`number: 1`, `state: open`, `head_sha: 7d55a10fea728399e987ad98e2ac4bfe47057188`)
  - `check_run` × 4 → reconciled cleanly:
    - `check` (`id: 158149536430`): `queued` → **`completed` / `conclusion: failure`**
    - `CodeRabbit` (`id: 158149576355`): **`completed` / `conclusion: neutral`**
- **SHA-bound lifecycle gate verification:**
  - Failing CI blocks `QA` (`DeliveryConflictError: QA requires passing CI_CHECK evidence for 7d55a10fea728399e987ad98e2ac4bfe47057188`).
  - Stale SHA `6ddf206f...` rejected (`DeliveryConflictError: Stale commit SHA: approval/transition invalidated by changed revision`).
  - Exact SHA `7d55a10f...` human decision → `status: DONE`, **`released: False` (`DONE ≠ RELEASED`)**.
- **Evidence manifest:** [stage_d2_evidence_manifest.json](stage_d2_evidence_manifest.json).
- **Cleanup:** Temporary Stage D2 server (`8001`) and quick tunnel stopped cleanly; sandbox repo/App preserved until separate teardown authorization.
