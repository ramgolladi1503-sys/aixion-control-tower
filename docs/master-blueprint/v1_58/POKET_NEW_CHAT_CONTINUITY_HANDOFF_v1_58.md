# Poket New Chat Continuity Handoff — v1.58

## CURRENT AUTHORITY
- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private, `$0` spend)
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Worktree:** `/Users/madhuram/AixionLab/poket-p0-m1-wt`
- **Baseline:** `7b45fee27d686a0b2bd214eb21359faf53541f4e` (`v1.57` dev `.pkg` proof)

## v1.58.4 Summary (Config Delivery Fixed; Live GUI Blocked — Claude Absent on Mac 2)
- **`CONFIG_DELIVERY` / `EXACT_GENERATED_CLAUDE_HOOK`:** `PASS_VERIFIED`. Added `claude_workspace_config_path()` and updated `build_hook_command("claude", workspace=...)` + `plan()` + `POST /api/onboarding/install` to emit `--config <ws>/.claude/poket_claude_config.json` (symlink/traversal rejected, zero secrets on CLI). Regression: `48 passed in 7.61s`.
- **`CLAUDE_GUI_APPROVE` / `CLAUDE_GUI_DENY`:** `BLOCKED` (`/Applications/Claude.app` and `claude` CLI are **absent** on Mac 2; only `Antigravity.app` `2.43.1` is installed). Mac 2's installed `0.3.0` (`3c2e68eb...`) was NOT silently overwritten.
- **Preserved:** `V158_INSTALLED_PKG=PASS_VERIFIED`, `V158_SIGNED_NOTARIZED=BLOCKED`, `PK08_HOSTED_CI=PARTIAL_BLOCKED`, `PUBLIC_DISTRIBUTION=BLOCKED`, `V156_NATIVE_GUI_3_OF_3=PASS_VERIFIED`, `V155_STALE_TOKEN_AUTH_AUDIT=UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`.

## One Next Operator Action
Install Claude Desktop on Mac 2 (and authorize rebuilding/reinstalling `0.3.0` with the new v1.58.4 `desktop_onboarding.py` `--config` fix), then run the single live Claude Code-tab Approve/Deny + Pixel test.
