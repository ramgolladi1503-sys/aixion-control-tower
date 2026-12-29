# Poket New Chat Continuity Handoff — v1.58

## CURRENT AUTHORITY
- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private, `$0` spend)
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Worktree:** `/Users/madhuram/AixionLab/poket-p0-m1-wt`
- **Baseline:** `7b45fee27d686a0b2bd214eb21359faf53541f4e` (`v1.57` dev `.pkg` proof)

## v1.59 Summary (Mac 2 Frozen — Offline Reliability Regression Restored to Green)
- **`V159_MAC2_PAUSED_RESUME_CHECKPOINT.md`:** Durable checkpoint written under `docs/master-blueprint/v1_59/` with exact historical SHAs, backups, and resume checklist. Mac 2 **not** touched.
- **`V159_OFFLINE_RELIABILITY_REGRESSION=LOCAL_INTEGRATION_PASS`:** Fixed 3 stale timeout/revocation test fixtures (missing `0600` `AIXION_AGENT_CONFIG` with `legacy_mode: true`). Suites: `41 passed` (reliability/concurrency/expiry/revocation), `48 passed` (bridge/onboarding/hooks), `4 passed, 2 skipped` (adapter schema/security). Mac 1 `6/6` protected configs unchanged.
- **Active Priorities:** Antigravity & Codex native GUI remote approvals (`DEFERRED_MAC2`). Claude: `DEFERRED_NO_ENTITLEMENT` (`BLOCKED_PLAN_REQUIRED`).
- **Preserved:** `V158_INSTALLED_PKG=PASS_VERIFIED` (historical `0.3.0`/`0.3.1`), `V156_NATIVE_GUI_3_OF_3=PASS_VERIFIED` (historical), `V158_SIGNED_NOTARIZED=BLOCKED`, `PK08_HOSTED_CI=PARTIAL_BLOCKED`, `PUBLIC_DISTRIBUTION=BLOCKED`, `V155_STALE_TOKEN_AUTH_AUDIT=UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`.

## One Next Operator Action
**Offline:** Audit & add the same `0600` `ScopeContract` `legacy_mode: true` fixture coverage check to `integrations/codex/test_codex_hook_cli.py` and `integrations/antigravity/test_antigravity_hook_cli.py` (or resume Mac 2 checklist when Mac 2 wakes).
