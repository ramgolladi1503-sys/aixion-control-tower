# Poket v1.56 — Three Desktop Adapter Status (GUI vs CLI)

- **Date:** 2026-12-25
- **Baseline:** `e7568a9c9ac1da561acd305b46b9be7dbe038d9b` (Antigravity Phase 1 `PASS_VERIFIED`)
- **Rule:** Success in one app or in a CLI runtime **never** substitutes for native GUI proof in another app.

## 1. Antigravity Desktop (`Antigravity.app 2.42.0`) — **`GUI_PASS_VERIFIED`**

- **GUI Evidence (Phase 1):** Real native `language_server` (`pid 1016`, `conversationId=e1a7057b-ad44-44a2-98bc-9c34e1ce8f06`) executed workspace-local `.agents/hooks.json` (`PreToolUse`, `write_file`).
  - **Approve workflow:** `approval_e8f681b6452d` → Pixel LTE Approve → `/consume` (`audit_381b70d449cc`) → `approve_marker.txt` = `V156_GUI_APPROVE_OK`.
  - **Deny workflow:** `approval_427371558a33` → Pixel LTE Deny → hook `deny` → `deny_marker.txt` `ABSENT`.
- **CLI Evidence (Separate):** v1.54 Mac 2 `agy 1.6.4` `CLI_E2E_VERIFIED`.
- **Fix completed in this checkpoint:** `integrations/aixion_deadline_http.py` now sends `User-Agent: PoketBridge/0.2` by default, eliminating the Cloudflare WAF `403 error code: 1010` block encountered in Phase 1.
- **Persistent opt-in workspace design:** Reversible workspace-local `.agents/hooks.json` installer (`bridge/poket_bridge.py` + `integrations/antigravity/setup_workspace.py`) with pinned `0600` `ScopeContract` and zero edits to `~/.gemini/config/hooks.json`.

## 2. Codex / ChatGPT Desktop (`ChatGPT.app 26.1218.51550`) — **`GUI_HOOK_NOT_FIRED_WITH_PERMISSION_DIALOG`**

- **Definitive Option B Probe Result (2026-12-25):** Verified **with** `[features] hooks = true`, `[projects."/Users/madhuram/poket_test"] trust_level = "trusted"`, `.git` repo root (`poket_test · master`), a **fresh** thread, all 4 hook events (`SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PermissionRequest`), and a **live native `Needs approval` dialog** (*"Allow the HEAD request to example.com outside the network sandbox?"* for `curl -I https://example.com`). **`codex_probe.jsonl` remained empty/absent — zero hooks fired.**
- **Architectural Implication:** On `ChatGPT.app 26.1218.51550` (`com.openai.codex`), workspace-local `.codex/hooks.json` does **not** intercept GUI-originated approval dialogs even when trusted and `hooks = true`. Supporting Codex Desktop requires OpenAI's official **`codex app-server`** JSON-RPC protocol (`item/commandExecution/requestApproval`) rather than `.codex/hooks.json`. Temp `.codex/` removed cleanly; `~/.codex/hooks.json` SHA-256 unchanged (`3ddfbda8b5dbb686de2359c9db7669e46516f575e8557a2ea7a08a408cf05263`).

- **App / Process Evidence (Read-Only):** `/Applications/Codex.app` absent; `/Applications/ChatGPT.app` (`com.openai.codex`) runs managed daemon `codex app-server --listen unix:// --analytics-default-enabled --managed-daemon` (PID `8708`).
- **Official Mechanism:** `codex-rs/app-server` uses bidirectional JSON-RPC (`item/commandExecution/requestApproval`) over WebSocket/Unix socket; `codex` CLI separately supports `.codex/hooks.json` (`PermissionRequest`).
- **GUI vs CLI:** `codex-cli 0.180.0` is `CLI_E2E_VERIFIED` (fail-closed timeout/deny). **Native `ChatGPT.app` GUI is `RESEARCH_ONLY` / unverified** — do not assume CLI hooks control GUI-owned threads, and do not attach to the managed `unix://` daemon socket without documented support and explicit authorization.
- **Target Approve / Deny Workflows (Pending Authorization):**
  - Approve: benign file creation inside disposable workspace → Pixel Approve → same GUI session writes marker.
  - Deny: benign file creation → Pixel Deny → same GUI session blocks write; marker absent.

- **`GUI_PASS_VERIFIED` — `3 OF 3` NATIVE DESKTOP APPS COMPLETE (2026-12-25):** Real `ChatGPT.app 26.1218.51550` (`CodexCLI.app`, `pid 19885`, `session_id=01a2aabe-84db-7fb2-b264-6cd5b592bac4`) fired `PermissionRequest` (`Bash`) after explicit `[hooks.state]` trust review:
  - **Approve:** `approval_9256328e12ea` → Pixel LTE Approve → `/consume` (`audit_8aca1f29b227`) → `approve_marker.txt` = `V156_CODEX_GUI_APPROVE_OK`.
  - **Deny:** `approval_1ba0217628e3` → Pixel LTE Deny (`audit_ce043ba24e0d`) → `deny_marker.txt` `ABSENT`.
  - **Cleanup:** `agent_702025f7fddd` revoked (`200→401`), `~/.codex/config.toml` restored byte-for-byte (`6/6` SHA-256 unchanged), temp `.codex/` removed. See `V156_CODEX_DESKTOP_GUI_E2E_REPORT.md` & `v156_codex_gui_e2e_evidence_manifest.json`.

## 3. Claude Desktop (`Claude.app 20.3155.1` **`Code` tab**) — **`GUI_PASS_VERIFIED`**

- **Supervised Live GUI Proof (2026-12-25):** **`2 of 3` native desktop apps now `GUI_PASS_VERIFIED`.** Real `Code`-tab runtime (`/Users/madhuram/Library/Application Support/Claude/claude-code-fixed/a/claude.app/Contents/MacOS/claude`, `pid 27099`, `session_id=034ea688-d56a-42d1-b79b-6f8dacd0ef63`) fired `.claude/settings.json` `PreToolUse` `Write`:
  - **Approve:** `approval_50531ddc33f5` → Pixel LTE Approve → `/consume` (`audit_7f2b43c3c753`) → `approve_marker.txt` = `V156_CLAUDE_GUI_APPROVE_OK`.
  - **Deny:** `approval_95c599fab1af` → Pixel LTE Deny (`audit_eff058a651f3`) → `deny_marker.txt` `ABSENT`.
  - **Cleanup:** `agent_41417c5f4c68` revoked (`200→401`), temp `.claude/` removed, `~/.claude/settings.json` unchanged.
  - **Scope:** `Code` tab (local Code sessions) ONLY — classic chat/MCP dialogs remain unverified.

- **App / Process Evidence (Read-Only):** `/Applications/Claude.app` (`com.anthropic.claudefordesktop`) installed, not running during probe. `~/Library/Application Support/Claude/claude_desktop_config.json` and `~/.claude/settings.json` present (untouched).
- **Official Mechanism Distinction:**
  - **Claude Code agentic loops (CLI / IDE / Code tab):** Documented `PreToolUse` / `PermissionRequest` hooks in `.claude/settings.json` (`type: "command"` or HTTP; MCP tools named `mcp__<server>__<action>`).
  - **Classic Claude Desktop chat / MCP approvals:** Configured via `claude_desktop_config.json`; **not** documented to invoke `.claude/settings.json` hooks.
- **Current Poket Adapter (Option A implemented locally):** `integrations/claude/aixion_claude_hook.py` + `integrations/claude/hooks.example.json` + `integrations/claude/test_claude_hook.py` (`UNIT_TESTS_PASS`, `23 passed` alongside HTTP/operator suites). Enforces `0600` config, pinned `ScopeContract`, secret rejection, one-time `/consume`, and fail-closed no-retry on ambiguous POST. **Zero global `~/.claude/settings.json` edits; no live GUI test run yet (`CODE_PRESENT_GUI_NOT_VERIFIED`).** Both `~/.claude` and `~/Library/Application Support/Claude` are protected by `bridge/poket_bridge.py` and `bridge/desktop_operator.py`.
- **Target Approve / Deny Workflows (Pending Adapter + Authorization):**
  - Approve: disposable workspace `PreToolUse` / `PermissionRequest` write → Pixel Approve → exact session creates marker.
  - Deny: same → Pixel Deny → marker absent.

## What Is Explicitly NOT Complete

**Poket v1.56 is NOT a three-app implementation completion.** Only Antigravity Desktop (`2.42.0`) has `GUI_PASS_VERIFIED`.
