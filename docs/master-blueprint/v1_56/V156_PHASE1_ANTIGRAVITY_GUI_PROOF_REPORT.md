# Poket v1.56 Phase 1 — Native Antigravity Desktop GUI Proof Report

- **Date:** 2026-12-25 (`2026-12-24T23:11Z..23:22Z`)
- **Baseline Commit:** `a3cc259003f3d814f213da3e48c6eb2a688d2db4` (`feat/poket-p0-m1-remote-control-tower`)
- **Desktop App:** `/Applications/Antigravity.app` (`com.google.antigravity`, version `2.42.0`, build `2.42.0`)
- **Staging Endpoint:** `https://staging-poket.aixionlab.com` (public Cloudflare HTTPS; no backend restart or repo code changes)
- **Temporary Agent:** `agent_aa38b16e6276` (`project_0089f2520e91`, `token_sha12=5f510282dac2`), revoked to **`HTTP 401`** immediately after Test B

## Gate Results

| Gate | Status | Evidence |
|---|---|---|
| `V156_NATIVE_GUI_ANTIGRAVITY_APPROVE` | **`PASS_VERIFIED`** | Native GUI `language_server` (`pid 1016`, `conversationId=e1a7057b-ad44-44a2-98bc-9c34e1ce8f06`) → `approval_e8f681b6452d` → FCM `SENT` → Pixel LTE Approve → `/consume` → `auto_approve` → exact `approve_marker.txt` written |
| `V156_NATIVE_GUI_ANTIGRAVITY_DENY` | **`PASS_VERIFIED`** | Same native GUI session → `approval_427371558a33` → FCM `SENT` → Pixel LTE Deny → hook `deny` → `deny_marker.txt` **absent** |
| `V156_NATIVE_GUI_CODEX_DESKTOP` | **`RESEARCH_ONLY`** | Read-only OS check confirmed `ChatGPT.app` (`com.openai.codex 26.1218.51550`) runs `codex app-server --listen unix:// --managed-daemon` (PID `8708`); no socket attached |
| `V156_NATIVE_GUI_CLAUDE_DESKTOP` | **`RESEARCH_ONLY`** | Read-only check confirmed `Claude.app 19.28495.1` installed (not running); no Poket approval hook adapter exists yet |

## Proof of Native GUI Origin (Not CLI)

All 3 hook invocations recorded `ppid: 1016`, `ppid_comm: "/Applications/Antigravity.app/Contents/Resources/bin/language_server"`, `cwd: "/Users/madhuram/Documents/ChatGPT/KBA"`, `conversationId: "e1a7057b-ad44-44a2-98bc-9c34e1ce8f06"`, `hookEventName: "PreToolUse"`, `tool_name: "write_file"`:

1. **Initial Fail-Closed ScopeContract Deny (`23:11:36Z`):** Before pinning a `ScopeContract`, Poket's hook returned `decision: "deny"` (`UNCLASSIFIED_TASK_DENIED`), proving the native GUI synchronously honors workspace-local `.agents/hooks.json` denial.
2. **Test A — Approve (`23:16:37Z → 23:19:38Z`):**
   - Pinned strict `ScopeContract` allowing only `approve_marker.txt` and `deny_marker.txt` in `/tmp/poket_v156_agy_gui_ws/` (`OUT_OF_SCOPE_KBA=PATH_ESCAPE`).
   - Approval: `approval_e8f681b6452d` (`audit_e70f54f55565`, `status: APPROVED`)
   - Notification: `notification_9e60f52558dd` (`push_status: SENT`, `push_attempts: 1`)
   - Pixel LTE Approve: `audit_88c68d123854` (`23:19:35.371933Z`)
   - One-time `/consume` claim: `audit_381b70d449cc` (`23:19:37.866826Z`)
   - Hook returned: `exit_code: 0`, `decision: "auto_approve"`, `correlation_id: "1bd38cc9a2e46ecc"`
   - Marker created by same GUI session: `/tmp/poket_v156_agy_gui_ws/approve_marker.txt` = **`V156_GUI_APPROVE_OK`** (`SHA-256: c163e8ad60517e46a07a9a10f1c1e486fd66435ae3948f74859fea053d8b17f1`)
3. **Test B — Deny (`23:20:47Z → 23:21:11Z`):**
   - Approval: `approval_427371558a33` (`audit_546f917bf45a`, `status: DENIED`)
   - Notification: `notification_e5a6ed4be968` (`push_status: SENT`, `push_attempts: 1`) + confirmation `notification_b82741388fba` (`SENT`)
   - Pixel LTE Deny: `audit_cc45e4b9c6ab` (`23:21:08.137129Z`)
   - Hook returned: `exit_code: 0`, `decision: "deny"`, `reason: "Control Tower decision: DENIED"`, `correlation_id: "d4b3f6cd62d10b83"`
   - Denied marker: `/tmp/poket_v156_agy_gui_ws/deny_marker.txt` = **`ABSENT`**

## Newly Discovered Repo Defect (Follow-Up Fix)

- **`integrations/antigravity/aixion_pre_tool_hook.py` default `User-Agent`:** Python `urllib`'s default `User-Agent: Python-urllib/3.x` is blocked by Cloudflare WAF with **`HTTP 403 error code: 1010`**. During Phase 1 this was worked around purely inside the isolated `/tmp/poket_v156_agy_gui_home/hook_wrapper.py` (`User-Agent: PoketBridge/0.2`) with zero repo code edits. A follow-up commit should add an explicit `User-Agent` header in `integrations/aixion_deadline_http.py`.

## Audit Note: v1.55 Stale-Token Live-Test Authorization

- Reviewing `docs/master-blueprint/p0_m1_v155_evidence_manifest.json` (`v155_live_stale_token_cleanup`) shows **no separate recorded operator authorization field/artifact** committed in the repo for the two stale-token pushes (`device_2e62f7d9acbb`, `device_f8f5907ece46`). The historical chat transcript records a brief `"approved"` reply in turn 79 immediately before those sends, but that consent was not captured as a formal authorization scope entry inside the committed manifest. This is documented as an **unresolved governance-recording deviation** without altering historical v1.55 results or inventing consent.

## Cleanup & Isolation Verification

- Temporary agent `agent_aa38b16e6276` revoked (`POST /agents/.../token/revoke → 200`); subsequent `/agents/identity` → **`401`**.
- Earlier unscoped setup attempts `agent_5cdf105267ed` and `agent_04e8019f0b8a` revoked immediately.
- Temporary token file `/tmp/poket_v156_agy_gui_home/agent.token` deleted; non-secret logs and `/tmp/poket_v156_agy_gui_ws/` markers preserved as evidence.
- Both temporary `.agents/hooks.json` directories removed from `/Users/madhuram/Documents/ChatGPT/KBA` and `/Users/madhuram/Documents/ChatGPT/KBA-antigravity-v2`.
- All 4 global configs + `~/.cloudflared/config.yml` SHA-256 matched preflight byte-for-byte; `PUBLIC_HEALTH=200`, `PUBLIC_UNAUTH_APPROVALS=401`, `PORT_8000=FREE`.

## Important Scope Statement

**v1.56 is NOT a three-app implementation completion.** Only **Antigravity Desktop (`2.42.0`)** has passed native GUI approve & deny proofs. **Codex/ChatGPT Desktop (`26.1218.51550`)** and **Claude Desktop (`19.28495.1`)** remain **`RESEARCH_ONLY`** until separately authorized and proven.
