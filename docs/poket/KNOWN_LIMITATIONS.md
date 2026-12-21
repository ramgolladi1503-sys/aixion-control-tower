# Known Limitations

1. **Claude Code OAuth Expired (Active Blocker for `WO-AGILE-001`):** Installed `claude` CLI (`2.1.221`) returned `Failed to authenticate: OAuth session expired and could not be refreshed`. Founder must re-authenticate interactively (`claude auth login`).
2. **Legacy iCloud `.git` Store Contention:** `/Users/madhuram/Documents/ACT/.git` suffered 30+ minute stalls on simple Git commands. Work for this program uses the clean non-iCloud clone at `/Users/madhuram/AixionLab/poket-ma-ct` without modifying the original worktree.
3. **Codex Interactive TUI vs. `codex exec` / Hook Subprocess:** Real `codex exec` (`0.167.0`) completed `WO-AGILE-001` and the real `PermissionRequest` hook subprocess completed Android emulator-tap Case A/B on baseline `602cadd`. Interactive Codex TUI keystroke pause/resume remains separate and unverified in this run.
4. **Antigravity (`agy`) Live Pause/Resume:** `integrations/antigravity/aixion_pre_tool_hook.py` is unit-tested (`VERIFIED_TEST`), but live end-to-end pause/resume via the `agy 1.5.30` CLI has not been executed in this session.
5. **Physical Android Handset Pending:** Verified on Android 15 emulator `aixion_arm64_api35`; physical device testing remains `PHYSICAL_DEVICE_PENDING`.
6. **PostgreSQL Live Tests:** Local E2E runs used SQLite. Live PostgreSQL integration was not run in this session.
7. **No OS-Level Sandbox Claim:** Python hook guards and mobile approval buttons govern authorized hook requests; they do not provide kernel/container-level containment against arbitrary shell side effects.
8. **Telemetry File Left Untouched:** `aixion-agent-os/orchestration/control_tower_telemetry.jsonl` remains dirty from prior runtime activity and was deliberately left unmodified.
