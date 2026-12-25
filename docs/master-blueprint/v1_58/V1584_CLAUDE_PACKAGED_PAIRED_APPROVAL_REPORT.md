# Poket v1.58.4 — Claude Desktop Code-Tab Packaged Paired Approval Report

- **Date:** 2026-12-25
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Baseline HEAD:** `da953d48a6c368c148fb893e50718f9a02cefb10`
- **Mac 2 Target:** `Madhuris-MacBook-Air.local` (`madhu`, `arm64`, `macOS 27.0.1`, installed `com.aixion.poketbridge.dev` `0.3.0`)

## Phase A Diagnosis (Read-Only)

- **Config Delivery Gap:** Previously `build_hook_command("claude")` emitted `<root>/bin/poket-bridge hook claude` with neither `--config` nor `AIXION_CLAUDE_CONFIG`, relying on manual env export or failing closed (`ClaudeHookError`, `exit 0` JSON `deny`).
- **Mac 2 Claude Desktop Surface:**
  - `/Applications/Claude.app`: **`ABSENT`**
  - `/Applications/ChatGPT.app`: **`ABSENT`**
  - `/Applications/Antigravity.app`: `FOUND` (`2.43.1`)
  - `claude` CLI: **`ABSENT`**
- **Consequence:** Live GUI Approve/Deny and Pixel notification proof for Claude Desktop Code tab on Mac 2 is honestly **`BLOCKED`** until Claude Desktop is installed (or tested on a Mac with Claude Desktop).

## Phase B Implementation (Source Repo Only — Mac 2 Binary Not Silently Replaced)

- **`bridge/desktop_onboarding.py`:**
  - Added `claude_workspace_config_path(workspace)` returning `<resolved_ws>/.claude/poket_claude_config.json`, rejecting symlink workspace, symlink `.claude` directory, symlink config file, and path traversal.
  - Updated `build_hook_command(app, workspace=...)` so Claude commands deterministically include `--config <shlex.quote(cfg_path)>` (non-secret, owner-only `0600`), while keeping Antigravity/Codex unchanged and preserving backwards compatibility when `workspace=None`.
  - Updated `plan()` to pass `workspace=safe_ws`.
- **`bridge/poket_bridge.py`:** Updated `POST /api/onboarding/install` to pass `workspace=ws_path` to `onboarding.build_hook_command()`.
- **`bridge/tests/test_packaged_hook_commands.py`:** Added unit + negative tests covering space-quoted `--config` generation, non-Claude exclusion, and symlink dir/file rejection.
- **Regression:** `PYTHONPATH=. /Users/madhuram/AixionLab/.venvs/poket-b01/bin/pytest bridge/tests/ -q` → **`48 passed in 7.61s`**.

## Gate Table

| Gate | Status | Evidence |
|---|---|---|
| `CONFIG_DELIVERY` | **`PASS_VERIFIED`** | Deterministic `<ws>/.claude/poket_claude_config.json` with symlink/traversal guards |
| `EXACT_GENERATED_CLAUDE_HOOK` | **`PASS_VERIFIED`** | `[launcher, "hook", "claude", "--config", "<ws>/.claude/poket_claude_config.json"]` (`48 passed in 7.61s`) |
| `MAC2_INSTALLED_RUNTIME` | **`PASS_VERIFIED`** | Installed `0.3.0` (`3c2e68eb...`) untouched on Mac 2; backup preserved |
| `CLAUDE_GUI_APPROVE` | **`BLOCKED`** | `/Applications/Claude.app` and `claude` CLI absent on Mac 2 |
| `CLAUDE_GUI_DENY` | **`BLOCKED`** | `/Applications/Claude.app` and `claude` CLI absent on Mac 2 |
| `PIXEL_NOTIFICATION` | **`NOT_TESTED`** | Blocked behind Claude Desktop installation on Mac 2 |
| `TIMEOUT_REVOKE_FAIL_CLOSED` | **`PASS_VERIFIED`** | Unit + installed Mac 2 no-config fail-closed `exit 0` JSON `deny` |
| `INSTALLED_BROWSER_E2E` | **`NOT_TESTED`** | Not executed on Mac 2 in v1.58.4 |
| `GLOBAL_CONFIG_PARITY` | **`PASS_VERIFIED`** | Mac 1 `6/6` unchanged; Mac 2 `6/6` `MISSING` |
| `GIT_REMOTE_PARITY` | **`PASS_VERIFIED`** | Verified after push (`LOCAL_SHA == REMOTE_SHA`) |

## Preserved Gates

- `V158_INSTALLED_PKG=PASS_VERIFIED` (v1.58.3 artifact `3c2e68eb...`)
- `V158_SIGNED_NOTARIZED=BLOCKED`
- `PK08_HOSTED_CI=PARTIAL_BLOCKED`
- `PUBLIC_DISTRIBUTION=BLOCKED`
- `V156_NATIVE_GUI_3_OF_3=PASS_VERIFIED`
- `V155_STALE_TOKEN_AUTH_AUDIT=UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`
