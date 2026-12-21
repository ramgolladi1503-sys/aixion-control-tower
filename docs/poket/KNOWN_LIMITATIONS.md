# Known Limitations

1. **Diff-Only Context in Claude Reviewer:** `integrations/claude/review_diff.py` currently sends only `git diff` rather than surrounding file context (causing a false-positive `CRITICAL` finding when `setup_function()` already existed above the diff hunk in `tests/test_app.py:6`). Follow-up: include bounded changed-file context or full test file snippets.
2. **Legacy iCloud `.git` Store Contention:** `/Users/madhuram/Documents/ACT/.git` suffered 30+ minute stalls on simple Git commands. Work for this program uses the clean non-iCloud clone at `/Users/madhuram/AixionLab/poket-ma-ct` without modifying the original worktree.
3. **Codex Hook Config Pass-Through:** `_configuration()` in `integrations/codex/aixion_permission_request_hook.py` reads `AIXION_SCOPE_GOVERNED`, `AIXION_SCOPE_CONTRACT_PATH`, and `AIXION_SCOPE_CONTRACT_SHA256` from environment variables rather than forwarding custom keys from the JSON config file.
4. **Codex Interactive TUI vs. `codex exec` / Hook Subprocess:** Real `codex exec` (`0.167.0`) completed `WO-AGILE-001` and the real governed `PermissionRequest` hook subprocess completed Android emulator-tap Case A/B + timeout fail-closed. Interactive Codex TUI keystroke pause/resume remains separate.
5. **Antigravity (`agy`) Live Pause/Resume:** `integrations/antigravity/aixion_pre_tool_hook.py` is unit-tested (`VERIFIED_TEST`), but live end-to-end pause/resume via `agy 1.5.30` CLI has not been executed in this session.
6. **Physical Android Handset Pending:** Verified on Android 15 emulator `aixion_arm64_api35`; physical device testing remains `PHYSICAL_DEVICE_PENDING`.
7. **PostgreSQL Live Tests:** Local E2E runs used SQLite. Live PostgreSQL integration was not run in this session.
8. **No OS-Level Sandbox Claim:** Python hook guards and mobile approval buttons govern authorized hook requests; they do not provide kernel/container-level containment against arbitrary shell side effects.
9. **Telemetry File Left Untouched:** `aixion-agent-os/orchestration/control_tower_telemetry.jsonl` remains dirty from prior runtime activity and was deliberately left unmodified.
