# Poket v1.59 — Offline Reliability & Adapter Contract Report

- **Date:** 2026-12-29
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Starting HEAD:** `124d3404c8f7c00dfedbc6a48cf680f018b4de72`
- **Mac 2 State:** **`FROZEN_INACCESSIBLE`** (no SSH or remote changes attempted)

## Concrete Defect Found & Fixed

Running the existing approval reliability & revocation regression suite exposed **3 real stale test-fixture failures** caused by `ScopeContract` fail-closed enforcement (the hook rightly denied immediately with `UNCLASSIFIED_TASK_DENIED` instead of waiting for timeout/revocation):

1. `backend/tests/test_approval_protocol_fault_matrix.py::test_hook_wait_deadline_expires_pending_request_and_denies`
2. `backend/tests/test_antigravity_credential_revocation.py::test_revoked_credential_during_wait_emits_deny_without_claim`
3. `backend/tests/test_antigravity_revocation_process_flow.py::test_antigravity_waiting_hook_fails_closed_after_credential_revocation`

**Fix:** Updated all 3 fixtures to write an owner-only (`0600`) private `AIXION_AGENT_CONFIG` JSON file with `"legacy_mode": true` (matching `integrations/antigravity/aixion_pre_tool_hook.py`, which explicitly refuses `legacy_mode` from inherited environment variables). Now all 3 tests genuinely exercise live timeout expiry and in-flight credential revocation (401 → fail-closed deny with zero token leak).

No production/runtime code changes were required — the fail-closed `ScopeContract` guard behaved securely as designed.

## Verification Results (Explicit Distinctions)

| Suite | Command | Classification | Result |
|---|---|---|---|
| Approval Reliability & Revocation | `PYTHONPATH=backend /Users/madhuram/AixionLab/.venvs/poket-b01/bin/pytest backend/tests/test_approval_decision_concurrency.py backend/tests/test_approval_invocation_create_race.py backend/tests/test_approval_protocol_fault_matrix.py backend/tests/test_approval_recovery.py backend/tests/test_approval_lifecycle.py backend/tests/test_approval_expiry_repository_scope.py backend/tests/test_antigravity_credential_revocation.py backend/tests/test_antigravity_revocation_process_flow.py -q` | **`LOCAL_INTEGRATION_PASS`** | `41 passed, 1 warning in 7.79s` |
| Bridge, Onboarding & Hook Contract | `PYTHONPATH=. /Users/madhuram/AixionLab/.venvs/poket-b01/bin/pytest bridge/tests/ -q` | **`UNIT_PASS`** | `48 passed in 24.73s` |
| Adapter Schema & Host Security | `PYTHONPATH=. /Users/madhuram/AixionLab/.venvs/poket-b01/bin/pytest integrations/codex/test_codex_permission_request_schema.py integrations/antigravity/test_antigravity_host_security.py -q` | **`UNIT_PASS`** | `4 passed, 2 skipped in 0.03s` *(2 Windows-only skips on macOS)* |
| Extracted Payload (v1.58.5 `0.3.1`) | *(historical, unchanged code)* | **`EXTRACTED_PAYLOAD_PASS`** | Preserved from `7853884` |
| Installed Package (v1.58.3 / v1.58.5) | *(historical, Mac 2 frozen)* | **`INSTALLED_PKG_PASS` (historical)** | Preserved from `da953d4` / `7853884` |
| Live Native GUI + Pixel | *(Mac 2 frozen)* | **`DEFERRED_MAC2`** | Not run in v1.59 |

## Protected Global Config Parity (Mac 1, 6/6 Unchanged)

- `~/.codex/config.toml`: `3183a98b4d6df02d4ef0bb2fafb8addc95a14f76ae1e5603a370b1b00512d231`
- `~/.codex/hooks.json`: `3ddfbda8b5dbb686de2359c9db7669e46516f575e8557a2ea7a08a408cf05263`
- `~/.claude/settings.json`: `aea9106a85864bd389795e546015ab3805edd6308976d06f2fbce74fc2910883`
- `~/Library/Application Support/Claude/claude_desktop_config.json`: `6f446a7e13d2ccb75fa1faf9a1553df6e64aa09231566366e01ee42c8c8cc74f`
- `~/.gemini/config/hooks.json`: `ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356`
- `~/.cloudflared/config.yml`: `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`

## Unresolved Risks & Open Gates

- `LIVE_NATIVE_GUI_PASS`: `DEFERRED_MAC2` (Mac 2 frozen/inaccessible)
- `CLAUDE_PAIRED_APPROVAL`: `DEFERRED_NO_ENTITLEMENT` (`BLOCKED_PLAN_REQUIRED` on Mac 2 Free plan)
- `V158_SIGNED_NOTARIZED`: `BLOCKED`
- `PK08_HOSTED_CI`: `PARTIAL_BLOCKED`
- `PUBLIC_DISTRIBUTION`: `BLOCKED`
- `V155_STALE_TOKEN_AUTH_AUDIT`: `UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`
