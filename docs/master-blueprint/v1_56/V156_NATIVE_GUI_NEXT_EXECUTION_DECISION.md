# Poket v1.56 — Native GUI Next Execution Decision

- **Date:** 2026-12-25
- **Baseline:** `e8cafb2842f405fbfc1102fab8c7f9e48e4ab3f9`

## Ranked Next Actions (Evidence-Based)

### Rank 1 (Recommended Single Next Authorization): Claude Desktop `Code` Tab Live Proof
- **Why #1:** Official Anthropic documentation confirms `PreToolUse` / `PermissionRequest` hooks in `.claude/settings.json` apply to **local Code sessions in Claude Desktop's `Code` tab**, AND our fail-closed adapter (`integrations/claude/aixion_claude_hook.py`) is **already built and unit-tested (`23 passed`)**.
- **Scope:** Disposable workspace-local `.claude/settings.json` only, one ephemeral scoped staging agent (revoked `401` right after), one harmless **Approve** and one harmless **Deny** on Pixel LTE. Zero edits to `~/.claude/settings.json` or `claude_desktop_config.json`.
- **Acceptance Criteria:**
  - `V156_NATIVE_GUI_CLAUDE_APPROVE=PASS_VERIFIED`: `ppid_comm` traces to Claude Desktop / Code session, Pixel Approve → `/consume` → exact marker written.
  - `V156_NATIVE_GUI_CLAUDE_DENY=PASS_VERIFIED`: same session, Pixel Deny → marker absent.

### Rank 2: Poket-Launched `codex app-server` Loopback Adapter Prototype
- **Why #2:** Workspace `.codex/hooks.json` failed to fire in `ChatGPT.app 26.1218.51550` even with a live native `Needs approval` dialog. Building a clean `codex app-server` JSON-RPC adapter (`item/commandExecution/requestApproval` → Poket approval → `serverRequest/resolved`) provides a documented, reliable path for Codex — explicitly labeled as a **Poket-managed session** until existing-daemon attach is separately authorized and proven.

## Competitor Reality Check (Brief Correction Note)

- Neither **Agent Approve**, **AgentPager**, nor **Agents At Work** (`aaw-core`) documents or proves hookless attachment to `ChatGPT.app`'s private managed daemon or classic Claude Desktop chat/MCP approval dialogs. All three rely on vendor CLI hooks or self-managed (`tmux`/GUI) sessions.
