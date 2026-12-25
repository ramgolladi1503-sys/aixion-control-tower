# Poket v1.56 — Claude Desktop Code-Tab Native GUI Proof Report

- **Date:** 2026-12-25 (`2026-12-25T00:10Z..00:15Z`)
- **Baseline Commit:** `1e77b17cb9856b0b001b10d23e61eb698aad5238` (supervised run authorized after `89df1d0` `BLOCKED_GUI_AUTOMATION`)
- **Desktop App:** `/Applications/Claude.app` (`com.anthropic.claudefordesktop`, version `20.3155.1`, build `20.3155.1`)
- **Runtime Origin (`ppid_comm`):** `/Users/madhuram/Library/Application Support/Claude/claude-code-fixed/a/claude.app/Contents/MacOS/claude` (`pid 27099`)
- **Session ID:** `034ea688-d56a-42d1-b79b-6f8dacd0ef63` · **`cwd`:** `/private/tmp/poket_v156_claude_gui_ws`
- **Ephemeral Agent:** `agent_41417c5f4c68` (`CLAUDE`, `project_0089f2520e91`, `token_sha12=3b06a656582e`), revoked **`200 → 401`**

## Gate Results

| Gate | Status | Evidence |
|---|---|---|
| `V156_NATIVE_GUI_CLAUDE_APPROVE` | **`PASS_VERIFIED`** | Claude Desktop `Code` tab `Write` → `approval_50531ddc33f5` (`APPROVED`) → FCM `notification_6e799cdb10a0` (`SENT`) → Pixel LTE Approve (`audit_4a43b4e7100a`) → `/consume` (`audit_7f2b43c3c753`) → `permissionDecision: "allow"` → `approve_marker.txt` = **`V156_CLAUDE_GUI_APPROVE_OK`** |
| `V156_NATIVE_GUI_CLAUDE_DENY` | **`PASS_VERIFIED`** | Same `Code`-tab session `Write` → `approval_95c599fab1af` (`DENIED`) → FCM `notification_8ecb7946598a` (`SENT`) → Pixel LTE Deny (`audit_eff058a651f3`) → `permissionDecision: "deny"` → `deny_marker.txt` = **`ABSENT`** |
| `V156_NATIVE_GUI_ANTIGRAVITY_APPROVE` / `DENY` | **`PASS_VERIFIED`** | Preserved from `e7568a9` |
| `V156_NATIVE_GUI_CODEX_DESKTOP` | **`GUI_HOOK_NOT_FIRED_WITH_PERMISSION_DIALOG`** | Preserved from `e8cafb2` |
| `V155_STALE_TOKEN_AUTH_AUDIT` | **`UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`** | Preserved untouched |

## Real Bugs Caught & Fixed Live

On the first attempt (`00:10:42Z`), Claude Desktop `Code` tab fired `PreToolUse` and honored our fail-closed `deny` (`HTTP 422`). This caught 3 contract mismatches in `integrations/claude/aixion_claude_hook.py`, fixed immediately (`6 passed in 0.06s`):
1. `POST /agents/approvals`: now sends `files`, `test_plan`, `rollback_plan`, `source_session_id`, `source_invocation_id`.
2. Decision polling URL: fixed to `GET /agents/approvals/{approval_id}/decision`.
3. Lease heartbeat & consume: added `15s` `POST /agents/approvals/{approval_id}/heartbeat` + `approved_payload_hash` on `/consume`.

## Staging DB Delta (Pre → Post)

- `device_registration`: `1 → 1` (unchanged)
- `approval_request`: `13 → 15` (`+2`: `approval_50531ddc33f5`, `approval_95c599fab1af`)
- `notification`: `20 → 24` (`+4`: 2 request + 2 decision confirmation, all `SENT`)
- `audit_event`: `82 → 88` (`+6`: registered, 2×created, 2×decision, 1×delivery_claimed)

## Cleanup & Isolation

- `agent_41417c5f4c68` revoked (`POST /agents/.../token/revoke → 200`); subsequent `/agents/identity` → **`401`**.
- Deleted `/tmp/poket_v156_claude_gui_home/agent.token` and `/tmp/poket_v156_claude_gui_ws/.claude/settings.json` (+ `.claude/`).
- `~/.claude/settings.json`, `~/.codex/hooks.json`, `~/.gemini/config/hooks.json`, and `~/.cloudflared/config.yml` SHA-256 unchanged byte-for-byte.
- `~/Library/Application Support/Claude/claude_desktop_config.json` changed hash to `6f446a7e...` while `Claude.app` was running (never read or written by Poket).
- `PUBLIC_HEALTH=200`, `PUBLIC_UNAUTH_APPROVALS=401`, `PORT_8000=FREE`.

## Scope Boundary

This proves **Claude Desktop `Code` tab (local Code sessions)** only — **NOT** classic Claude Desktop chat/MCP approval dialogs (`claude_desktop_config.json`). **Poket now has `2 of 3` native desktop apps `GUI_PASS_VERIFIED`: Antigravity Desktop (`2.42.0`) and Claude Desktop `Code` tab (`20.3155.1`).** Codex/ChatGPT Desktop (`26.1218.51550`) remains the final app (`GUI_HOOK_NOT_FIRED_WITH_PERMISSION_DIALOG`; next path is `codex app-server`).
