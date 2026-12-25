# Poket v1.56 — Claude Desktop Code-Tab Native GUI Proof Report

- **Date:** 2026-12-25 (`2026-12-25T00:03Z`)
- **Baseline Commit:** `1e77b17cb9856b0b001b10d23e61eb698aad5238` (`feat/poket-p0-m1-remote-control-tower`)
- **App Inspected:** `/Applications/Claude.app` (`com.anthropic.claudefordesktop`, version `20.3155.1`, build `20.3155.1`, running `PID 22425`)
- **Result:** **`BLOCKED_GUI_AUTOMATION`** (stopped cleanly before minting tokens, creating approvals, or touching any workspace — **`LIVE_ATTEMPTS=0`**)

## Gate Results

| Gate | Status | Evidence |
|---|---|---|
| `V156_NATIVE_GUI_CLAUDE_APPROVE` | **`BLOCKED_GUI_AUTOMATION`** | `Claude.app 20.3155.1` exposes no AppleScript dictionary (`NO_APPLESCRIPT_FLAG`, `NO_SDEF`), no CLI binary in `Contents/MacOS/`, only `claude://` & MSAL URL schemes, and empty `System Events` window list. Cannot safely open a fresh isolated `Code`-tab session and submit a prompt without blind UI scripting or interrupting an existing session. |
| `V156_NATIVE_GUI_CLAUDE_DENY` | **`BLOCKED_GUI_AUTOMATION`** | Same blocker. Zero Claude CLI substitution performed; zero live approvals created. |
| `V156_CLAUDE_HOOK_ADAPTER` | **`UNIT_TESTS_PASS`** | Preserved from `2d92255` (`integrations/claude/aixion_claude_hook.py`). |
| `V156_NATIVE_GUI_ANTIGRAVITY_APPROVE` / `DENY` | **`PASS_VERIFIED`** | Preserved from `e7568a9` (not re-run). |
| `V156_NATIVE_GUI_CODEX_DESKTOP` | **`GUI_HOOK_NOT_FIRED_WITH_PERMISSION_DIALOG`** | Preserved from `e8cafb2` (not re-run). |
| `V155_STALE_TOKEN_AUTH_AUDIT` | **`UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`** | Preserved untouched. |

## Preflight & Isolation Verification

- **Disk free:** `8.4Gi` on `/System/Volumes/Data` (> `5 GiB` floor).
- **Staging:** `LOCAL_HEALTH=200`, `PUBLIC_HEALTH=200`, `LOCAL_UNAUTH_APPROVALS=401`, `PUBLIC_UNAUTH_APPROVALS=401`.
- **Production:** `~/.cloudflared/config.yml` SHA-256 `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`, `PORT_8000=FREE`.
- **Pixel `61191FDCG000KZ`:** `Wi-Fi is disabled`, `MOBILE[LTE] CONNECTED extra: internet`.
- **Staging DB counts (unchanged — `LIVE_ATTEMPTS=0`):** `device_registration=1`, `approval_request=13`, `notification=20`, `audit_event=82`.
- **Global config snapshots (unchanged, metadata only):**
  - `~/.claude/settings.json`: `aea9106a85864bd389795e546015ab3805edd6308976d06f2fbce74fc2910883` (`0644`, `2026-12-10T19:26:35+0530`)
  - `~/Library/Application Support/Claude/claude_desktop_config.json`: `a165bcff6658e625d7d29c4ac4c95c09720a30741f78a3a8e721f9060795967c` (`0600`, `2026-12-25T05:08:26+0530`)
  - `~/.codex/hooks.json`: `3ddfbda8b5dbb686de2359c9db7669e46516f575e8557a2ea7a08a408cf05263` (`0644`, `2026-11-10T18:06:04+0530`)
  - `~/.gemini/config/hooks.json`: `ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356` (`0600`, `2026-11-11T02:23:49+0530`)

## Exact Manual Prerequisite (If Authorizing a Supervised Run)

Because `Claude.app 20.3155.1` lacks supported automation to launch a fresh `Code`-tab session in a disposable workspace safely, completing the live Claude Desktop `Code`-tab proof requires a **one-time human workspace selection** (opening the disposable `/tmp/poket_v156_claude_gui_*` folder in Claude Desktop's `Code` tab) plus tapping **Approve** / **Deny** on Pixel LTE. Do **not** substitute `claude` CLI and call it native GUI proof.
