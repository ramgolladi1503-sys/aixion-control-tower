# Poket v1.56 — Official Documentation Evidence

- **Captured:** 2026-12-25
- **Scope:** Public official documentation, local Mac 1 read-only app/CLI inspection, and existing Poket repository code.
- **Classification Legend:**
  - `OFFICIALLY_DOCUMENTED`: Explicitly stated in vendor documentation/source.
  - `LOCALLY_INSPECTED`: Directly observed on Mac 1 or in `ramgolladi1503-sys/aixion-control-tower`.
  - `CLI_VERIFIED`: End-to-end tested in prior Poket checkpoints (`v1.54`, `A1`, `A3`) using CLI only.
  - `INFERRED`: Reasonable engineering hypothesis requiring live verification.
  - `UNKNOWN`: Not confirmed by official docs or local evidence.

## 1. Antigravity Desktop / IDE / CLI

| Claim | Classification | Source / Evidence |
|---|---|---|
| `/Applications/Antigravity.app` (`com.google.antigravity`) version `2.42.0` (build `2.42.0`) is installed on Mac 1. | `LOCALLY_INSPECTED` | `mdls` / `Info.plist` read-only probe on Mac 1 (`2026-12-25`). |
| `agy` CLI `/Users/madhuram/.local/bin/agy` version `1.6.4` is installed on Mac 1. | `LOCALLY_INSPECTED` | `which agy && agy --version` (`2026-12-25`). |
| Hooks are configured in `hooks.json` at workspace `.agents/hooks.json`, global `~/.gemini/config/hooks.json`, or plugin `plugins/<name>/hooks.json`. | `OFFICIALLY_DOCUMENTED` | Antigravity documentation (`antigravity.google` hooks reference). |
| Separate app data directories exist for App (`~/.gemini/antigravity`), CLI (`~/.gemini/antigravity-cli`), and IDE (`~/.gemini/antigravity-ide`). | `OFFICIALLY_DOCUMENTED` | Antigravity documentation (`antigravity.google`). |
| Blocking `PreToolUse` hook accepts `matcher` + camelCase JSON on `stdin` (`conversationId`, `workspacePaths`, `transcriptPath`, `hookEventName`, `cwd`) and returns `{"decision": "deny"|"allow", ...}` on `stdout`. | `OFFICIALLY_DOCUMENTED` + `LOCALLY_INSPECTED` | Antigravity hooks docs + `integrations/antigravity/hooks.example.json` + `integrations/antigravity/aixion_pre_tool_hook.py`. |
| `agy 1.6.4` workspace hook approves & resumes original session after Pixel LTE tap. | `CLI_VERIFIED` | v1.54 Mac 2 acceptance (`approval_0baa0f2a0c92`, `marker.txt=V154_MAC2_CLEAN_RESUME_OK`, commit `0cc058a`). |
| `Antigravity.app 2.42.0` GUI honors workspace `.agents/hooks.json` synchronously on GUI-initiated tool calls. | `INFERRED` / `UNKNOWN` | Not yet tested in native GUI (`GUI_NOT_VERIFIED`). |

## 2. OpenAI Codex Desktop / App Server

| Claim | Classification | Source / Evidence |
|---|---|---|
| `/Applications/Codex.app` is absent; `/Applications/ChatGPT.app` (`com.openai.codex`) version `26.1218.51550` (build `48034`) is installed on Mac 1. | `LOCALLY_INSPECTED` | `ls /Applications` + `Info.plist` read-only probe on Mac 1 (`2026-12-25`). |
| `codex` CLI `/usr/local/bin/codex` version `codex-cli 0.180.0` is installed on Mac 1. | `LOCALLY_INSPECTED` | `which codex && codex --version` (`2026-12-25`). |
| Codex supports `hooks.json` at `/etc/codex/hooks.json`, `$CODEX_HOME/hooks.json`, `.codex/hooks.json`, and inline `[hooks]` in `config.toml` with events including `SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PostToolUse`, `PermissionRequest`. | `OFFICIALLY_DOCUMENTED` | OpenAI Codex official docs & `openai/codex` repository. |
| Codex App Server (`codex-rs/app-server`) exposes bidirectional JSON-RPC (WebSockets/Unix socket) supporting history, diffs, and interactive approvals for rich clients/IDE extensions. | `OFFICIALLY_DOCUMENTED` | `openai/codex` `codex-rs/app-server` documentation. |
| `codex-cli 0.180.0` workspace `PermissionRequest` hook fails closed on timeout (`EXPIRED → deny`, replay/conflict `409`). | `CLI_VERIFIED` | A1/A3 checkpoints using `integrations/codex/aixion_permission_request_hook.py`. |
| `ChatGPT.app 26.1218.51550` GUI fires `.codex/hooks.json` `PermissionRequest` or exposes a user-attachable `app-server` socket. | `UNKNOWN` | Not yet tested or publicly guaranteed for the bundled desktop app (`GUI_NOT_VERIFIED`). |

## 3. Claude Desktop / Claude Code

| Claim | Classification | Source / Evidence |
|---|---|---|
| `/Applications/Claude.app` (`com.anthropic.claudefordesktop`) version `19.28495.1` (build `19.28495.1`) is installed on Mac 1. | `LOCALLY_INSPECTED` | `Info.plist` read-only probe on Mac 1 (`2026-12-25`). |
| `claude` CLI `/Users/madhuram/.local/bin/claude` version `2.1.221 (Claude Code)` is installed on Mac 1. | `LOCALLY_INSPECTED` | `which claude && claude --version` (`2026-12-25`). |
| `~/Library/Application Support/Claude/claude_desktop_config.json` and `~/.claude/settings.json` exist on Mac 1 (contents not inspected). | `LOCALLY_INSPECTED` | Presence-only shell check (`2026-12-25`). |
| Claude Code supports lifecycle hooks (`PreToolUse`, `PermissionRequest`, etc.) in `~/.claude/settings.json` or `.claude/settings.json` (`type: "command"` or HTTP endpoints). | `OFFICIALLY_DOCUMENTED` | Anthropic Claude Code hooks docs (`claude.com`). |
| Classic Claude Desktop chat/MCP approval dialogs invoke `.claude/settings.json` hooks. | `UNKNOWN` | Docs scope hooks to Claude Code agentic loops; classic chat/MCP approval dialog interception is unverified (`GUI_NOT_VERIFIED`). |
| Poket repository has a Claude approval hook adapter. | `LOCALLY_INSPECTED` (Negative) | Only `integrations/claude/review_diff.py` exists (read-only `claude -p` reviewer). `bridge/poket_bridge.py` reports `claude` as `experimental_unverified`. |

## 4. What Is Explicitly NOT Proven Yet

- No native graphical desktop app (`Antigravity.app`, `ChatGPT.app`, or `Claude.app`) has a `GUI_E2E_PASS` in Poket.
- No vendor UI automation (Accessibility API clicking, AppleScript keystrokes, screen scraping) is authorized or relied upon.
