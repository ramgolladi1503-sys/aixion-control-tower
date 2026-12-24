# Poket v1.56 — Native Desktop Application Integration Matrix

- **Investigation Date:** 2026-12-25
- **Baseline Commit:** `bb194c3d213c7c4f72a447b1830d87dca055a7b7` (`feat/poket-p0-m1-remote-control-tower`)
- **Mode:** Read-only OS/repo inspection + official documentation research. No hooks, app settings, LaunchAgents, credentials, backend, staging, Pixel, or production resources were modified.
- **Core Rule:** A separate CLI-launched session is **NOT** proof of native graphical desktop integration. GUI rows and CLI rows are strictly separated below.

## Native Graphical Desktop Applications (Primary Target)

| App (GUI) | Installed / Version (Mac 1) | Official Mechanism | Current Poket Adapter | GUI Hook Observed? | Capture | Approve | Deny | Same-Session Resume | Safe Timeout | Evidence Level | Confidence | Primary Blocker | Smallest Next Test |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Antigravity Desktop** (`/Applications/Antigravity.app`) | `PRESENT` · `com.google.antigravity` · `2.42.0` (build `2.42.0`) | Official `hooks.json` (`PreToolUse` blocking command hook) at workspace `.agents/hooks.json`, global `~/.gemini/config/hooks.json`, or plugin `plugins/<name>/hooks.json`. App data dir: `~/.gemini/antigravity` (separate from CLI `~/.gemini/antigravity-cli`). | `integrations/antigravity/aixion_pre_tool_hook.py` (workspace `.agents/hooks.json`). `bridge/poket_bridge.py` still marks `desktop_gui_integration.supported = false` pending `User-Agent` fix. | **Yes (Phase 1)** (`language_server` `pid 1016`) | **`PASS_VERIFIED`** | **`PASS_VERIFIED`** (`approval_e8f681b6452d`, `auto_approve`) | **`PASS_VERIFIED`** (`approval_427371558a33`, `deny`) | **`PASS_VERIFIED`** (`approve_marker.txt` = `V156_GUI_APPROVE_OK`, `deny_marker.txt` `ABSENT`) | `PASS_VERIFIED` (fail-closed `UNCLASSIFIED_TASK_DENIED` + `DENIED` both honored synchronously) | **`GUI_E2E_PASS`** (Phase 1 report & manifest) | **High** | Repo defect: `integrations/aixion_deadline_http.py` sends default `Python-urllib` `User-Agent`, blocked by Cloudflare WAF (`403 error code: 1010`). | Add explicit `User-Agent` in `integrations/aixion_deadline_http.py` and re-test without wrapper. |
| **Codex Desktop / ChatGPT Desktop** (`/Applications/ChatGPT.app`; `/Applications/Codex.app` absent) | `PRESENT` · `com.openai.codex` · `26.1218.51550` (build `48034`) | Official `hooks.json` (`/etc/codex/hooks.json`, `$CODEX_HOME/hooks.json`, `.codex/hooks.json`, inline `[hooks]` in `config.toml`) supporting `PermissionRequest` / `PreToolUse`. Official **Codex App Server** (`codex-rs/app-server`) provides bidirectional JSON-RPC over WebSocket/Unix socket for rich clients and approvals. | `integrations/codex/aixion_permission_request_hook.py` (workspace `.codex/hooks.json`). `bridge/poket_bridge.py` marks `desktop_gui_integration.supported = false`. | **No** (`GUI_NOT_VERIFIED`) | `DOCUMENTED` / `CODE_PRESENT` | `GUI_NOT_VERIFIED` | `GUI_NOT_VERIFIED` | `GUI_NOT_VERIFIED` | `CODE_PRESENT` (hook `timeout: 960`, fail-closed deny) | `DOCUMENTED`, `CODE_PRESENT`, `CLI_E2E_VERIFIED` (fail-closed timeout in A1/A3 `codex-cli 0.180.0`), **`GUI_NOT_VERIFIED`** | **Medium** | `/Applications/Codex.app` is absent; bundled app is `/Applications/ChatGPT.app` (`com.openai.codex`). Unverified whether GUI-launched Codex sessions inside `ChatGPT.app` read project-local `.codex/hooks.json` or expose an attachable `app-server` endpoint to external tools. | Bounded disposable-workspace test inside `ChatGPT.app 26.1218.51550`: check whether a GUI-originated agent task invokes `.codex/hooks.json` `PermissionRequest` (read-only hook trace first, then harmless `write_file` approve/deny). |
| **Claude Desktop** (`/Applications/Claude.app`) | `PRESENT` · `com.anthropic.claudefordesktop` · `19.28495.1` (build `19.28495.1`) | Official hooks (`PreToolUse`, `PermissionRequest`, etc.) in `~/.claude/settings.json` or `.claude/settings.json` (`type: "command"` or HTTP) are documented for Claude Code agentic loops (CLI, IDE, Claude Desktop Code tab). Classic Claude Desktop chat/MCP approvals use `claude_desktop_config.json` (present on Mac 1) and are **not** documented to execute `.claude/settings.json` hooks. | **None for approvals.** Only `integrations/claude/review_diff.py` (read-only `claude -p` diff reviewer) exists. `bridge/poket_bridge.py` marks `claude` as `experimental_unverified` and `desktop_gui_integration.supported = false`. | **No** (`GUI_NOT_VERIFIED`) | `UNKNOWN` (chat/MCP GUI) / `DOCUMENTED` (Code tab hooks) | `GUI_NOT_VERIFIED` | `GUI_NOT_VERIFIED` | `GUI_NOT_VERIFIED` | Not implemented for Claude | `DOCUMENTED` (Claude Code hooks), **`GUI_NOT_VERIFIED`** (no Poket approval adapter) | **Low-Medium** (Code tab) / **Low** (classic chat/MCP UI) | Missing Poket Claude hook adapter (`PreToolUse`/`PermissionRequest`), and unverified distinction between Claude Desktop Code tab vs classic chat/MCP approval UI. | First build a minimal read-only Claude Code hook probe in a disposable workspace, then test separately in Claude Desktop Code tab vs classic MCP chat (if enabled) with harmless `write_file` approve/deny. |

## CLI Runtimes (Secondary — Strictly Separated From GUI)

| Runtime (CLI) | Installed / Version (Mac 1) | Official Mechanism | Current Poket Adapter | Evidence Level | Notes |
|---|---|---|---|---|---|
| **Antigravity CLI (`agy`)** | `PRESENT` · `/Users/madhuram/.local/bin/agy` · `1.6.4` | `.agents/hooks.json` (`PreToolUse`) | `integrations/antigravity/aixion_pre_tool_hook.py` | **`CLI_E2E_VERIFIED`** | v1.54 Mac 2 clean-install `agy 1.6.4` → `approval_0baa0f2a0c92` → Pixel LTE Approve → `/consume` → `marker.txt` (`V154_MAC2_CLEAN_RESUME_OK`). Does **not** prove `Antigravity.app` GUI. |
| **Codex CLI (`codex`)** | `PRESENT` · `/usr/local/bin/codex` · `codex-cli 0.180.0` | `.codex/hooks.json` (`PermissionRequest`) | `integrations/codex/aixion_permission_request_hook.py` | **`CLI_E2E_VERIFIED` (timeout/deny)** | A1/A3 verified fail-closed timeout (`~8s` EXPIRED → deny, no marker, replay/conflict `409`). Does **not** prove `ChatGPT.app` GUI. |
| **Claude Code CLI (`claude`)** | `PRESENT` · `/Users/madhuram/.local/bin/claude` · `2.1.221 (Claude Code)` | `.claude/settings.json` (`PreToolUse` / `PermissionRequest`) | **None** (`review_diff.py` is read-only review only) | **`DOCUMENTED` only** | Not yet wired into `bridge/poket_bridge.py` approval hook installer. |

## Existing Local Config Presence (Read-Only Check, Untouched)

- `~/.gemini/config/hooks.json`: `PRESENT`
- `~/.codex/hooks.json`: `PRESENT`
- `~/.claude/settings.json`: `PRESENT`
- `~/Library/Application Support/Claude/claude_desktop_config.json`: `PRESENT`

*(Contents were not inspected or modified during v1.56 to protect secrets and global configurations.)*

## Harmless Approve / Deny Test Examples (For Future Separately Authorized GUI Proofs)

1. **Antigravity Desktop (`Antigravity.app 2.42.0`):**
   - **Approve:** Ask the agent in a disposable workspace to write `V156_AGY_GUI_APPROVE_OK` to `./v156_gui_approve_marker.txt` via `write_file`. Approve on Pixel → verify original GUI session resumes and file exists with exact content.
   - **Deny:** Ask the agent to write `V156_AGY_GUI_DENY_SHOULD_NOT_EXIST` to `./v156_gui_deny_marker.txt` via `write_file`. Deny on Pixel → verify original GUI session receives deny decision and file does **not** exist.
2. **Codex / ChatGPT Desktop (`ChatGPT.app 26.1218.51550`):**
   - **Approve:** In a disposable workspace session, trigger a harmless file-creation command (`touch v156_codex_gui_approve_marker.txt`). Approve on Pixel → verify original GUI session executes it and file exists.
   - **Deny:** Trigger `touch v156_codex_gui_deny_marker.txt`. Deny on Pixel → verify original GUI session reports denial and file does **not** exist.
3. **Claude Desktop (`Claude.app 19.28495.1`):**
   - **Approve:** In a disposable workspace (Code tab first), trigger creation of `./v156_claude_gui_approve_marker.txt`. Approve on Pixel → verify exact GUI session resumes and file exists.
   - **Deny:** Trigger creation of `./v156_claude_gui_deny_marker.txt`. Deny on Pixel → verify exact GUI session blocks creation and file does **not** exist.
