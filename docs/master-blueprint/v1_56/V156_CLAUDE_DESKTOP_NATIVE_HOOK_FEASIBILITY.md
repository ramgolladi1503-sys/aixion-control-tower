# Poket v1.56 — Claude Desktop Native Hook Feasibility

- **Date:** 2026-12-25
- **Baseline:** `e8cafb2842f405fbfc1102fab8c7f9e48e4ab3f9`
- **Decision:** **`LIKELY_SUPPORTED_REQUIRES_BOUNDED_LIVE_GUI_PROOF`** *(for Claude Desktop **`Code` tab / local Code sessions**)*; **`UNSUPPORTED_BY_AVAILABLE_EVIDENCE`** *(for classic Claude Desktop chat/MCP approval dialogs via `.claude/settings.json`)*.

## 1. Supported GUI Surfaces (Official Anthropic Documentation)

| Claude Surface | Uses `.claude/settings.json` `PreToolUse` / `PermissionRequest`? | Evidence |
|---|---|---|
| **Claude Code CLI (`claude`)** | **Yes** | `OFFICIALLY_DOCUMENTED` |
| **Claude Desktop — `Code` tab (local Code sessions)** | **Yes** — shares Claude Code's hook lifecycle & settings files (`~/.claude/settings.json`, project `.claude/settings.json`, managed policies) | `OFFICIALLY_DOCUMENTED` (`claude.com`) |
| **VS Code / JetBrains extensions** | **Yes** | `OFFICIALLY_DOCUMENTED` |
| **Classic Claude Desktop chat / MCP dialogs** | **No** (uses `claude_desktop_config.json` `mcpServers`; no hook lifecycle documented) | `UNSUPPORTED_BY_AVAILABLE_EVIDENCE` |

## 2. Installed App & Config Metadata (Read-Only, Zero Contents Read)

- **Running process:** `PID 22425` (`/Applications/Claude.app/Contents/MacOS/Claude`), crashpad annotation reports **`_version=20.3155.1`** (`Electron 45.8.2`, `Chrome 156.0.8078.159`, `Node 24.24.0`). *(Updated from earlier `19.28495.1` observation.)*
- **`~/Library/Application Support/Claude/claude_desktop_config.json`:**
  - Mode: `-rw-------@` (`0600`), Size: `19,266` bytes
  - `mtime`: `2026-12-25T05:08:26+0530`
  - Current `SHA-256`: `a165bcff6658e625d7d29c4ac4c95c09720a30741f78a3a8e721f9060795967c`
  - Earlier snapshots in session: `6a04d38f...` → `a9326105...` → `a165bcff...`. Poket did **not** read, write, or modify this file; causation is not asserted beyond noting Claude Desktop is actively running and auto-updated to `20.3155.1`.

## 3. Existing Poket Adapter Review (`integrations/claude/aixion_claude_hook.py`)

| Check | Status | Notes |
|---|---|---|
| Event payload & response schema | `UNIT_TESTS_PASS` | Emits official `hookSpecificOutput` for both `PreToolUse` (`permissionDecision`) and `PermissionRequest` (`decision.behavior`). |
| Cloudflare WAF `User-Agent` | `PASS` | Reuses `integrations/aixion_deadline_http.py` (`DEFAULT_USER_AGENT = "PoketBridge/0.2"`). |
| Scope & secret protection | `UNIT_TESTS_PASS` | Pinned `0600` `ScopeContract` + sensitive key/value rejection before any HTTP call. |
| Fail-closed / no-retry | `UNIT_TESTS_PASS` | Denies on timeout/ambiguous POST with zero retry; one-time `/consume` before `allow`. |
| Install path safety | `PASS` | `bridge/poket_bridge.py` & `desktop_operator.py` reject `~/.claude` and `~/Library/Application Support/Claude`. |
| **Unproven Gap** | `GUI_NOT_VERIFIED` | Has not yet been executed by `Claude.app 20.3155.1` `Code` tab (verify exact stdin field names, `cwd`, and `ppid_comm` live). |

## 4. Smallest Future Live GUI Proof (Separately Authorized)

1. Provision one ephemeral scoped staging agent (`POST /agents`, revoked to `401` immediately after).
2. Install workspace-local `.claude/settings.json` inside a disposable workspace (zero edits to `~/.claude/settings.json` or `claude_desktop_config.json`).
3. In **Claude Desktop `Code` tab** on that workspace:
   - **Test A (Approve):** Trigger benign `Write` to `approve_marker.txt` → Pixel LTE Approve → verify `/consume` + exact marker written.
   - **Test B (Deny):** Trigger benign `Write` to `deny_marker.txt` → Pixel LTE Deny → verify marker absent.
4. Immediately revoke agent token (`401`) and remove temporary `.claude/settings.json`.
