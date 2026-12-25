# Poket v1.56 — Codex Desktop Native GUI E2E Proof Report (**`3/3` COMPLETE**)

- **Date:** 2026-12-25 (`2026-12-25T01:09Z..01:13Z`)
- **Baseline Commit:** `6b9f86b8dfe05e2c11465045a6fb24962c8290ea`
- **Desktop App / Runtime:** `/Applications/ChatGPT.app` (`com.openai.codex`, **`26.1218.51550`**, build **`48034`**) bundling **`codex-cli 0.180.0-alpha.5.1`**
- **Runtime Origin (`ppid_comm`):** `/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex` (`pid 19885`)
- **Session ID:** `01a2aabe-84db-7fb2-b264-6cd5b592bac4` · **`cwd`:** `/private/tmp/poket_v156_codex_e2e_ws`
- **Ephemeral Agent:** `agent_702025f7fddd` (`CODEX`, `project_0089f2520e91`, `token_sha12=a8c3745c08c0`), revoked **`200 → 401`**

## **`3 of 3` Native Desktop GUI Apps — ALL `GUI_PASS_VERIFIED`**

| Native Desktop App | Approve Gate | Deny Gate | Commit |
|---|---|---|---|
| **Antigravity Desktop (`2.42.0`)** | **`PASS_VERIFIED`** (`approval_e8f681b6452d`) | **`PASS_VERIFIED`** (`approval_427371558a33`) | `e7568a9` |
| **Claude Desktop `Code` tab (`20.3155.1`)** | **`PASS_VERIFIED`** (`approval_50531ddc33f5`) | **`PASS_VERIFIED`** (`approval_95c599fab1af`) | `ce86208` |
| **Codex / ChatGPT Desktop (`26.1218.51550`)** | **`PASS_VERIFIED`** (`approval_9256328e12ea`) | **`PASS_VERIFIED`** (`approval_1ba0217628e3`) | *(this commit)* |

## Codex Desktop Evidence

- **Initial fail-closed catch (`01:09:11Z`):** Missing `workspace_path` in isolated `codex_ws.json` → `GateError` → denied synchronously by `ChatGPT.app` (zero marker written). Adding `workspace_path` passed `--check` over Cloudflare HTTPS (`User-Agent: PoketBridge/0.2`) immediately with zero repo edits.
- **Test A — Approve (`V156_NATIVE_GUI_CODEX_APPROVE=PASS_VERIFIED`):**
  - `approval_9256328e12ea` (`APPROVED`, `audit_6ae67d8f7ae6`)
  - FCM: `notification_7f863bee41a9` (`SENT`) + confirmation `notification_70e798f3889c` (`SENT`)
  - Pixel LTE Approve: `audit_3c27466af40d` (`01:11:52.312Z`)
  - One-time `/consume`: `audit_8aca1f29b227` (`codex:v1:64c6f68821eed3911ff8028d3730917e5bb5c7d9fbc50fc2043a784a7ec5a72b`)
  - Hook output: `decision: {"behavior": "allow"}` (`correlation_id: f60a3aede7022070`)
  - Marker written by same GUI session: `/tmp/poket_v156_codex_e2e_ws/approve_marker.txt` = **`V156_CODEX_GUI_APPROVE_OK`** (`SHA-256: 49f7a0da5ab0ad3980349c5c816af8b0d64be7d6079670796f02216806c6550f`)
- **Test B — Deny (`V156_NATIVE_GUI_CODEX_DENY=PASS_VERIFIED`):**
  - `approval_1ba0217628e3` (`DENIED`, `audit_8f18f7e56597`)
  - FCM: `notification_db983e8c3fdb` (`SENT`) + confirmation `notification_dd2468ecd862` (`SENT`)
  - Pixel LTE Deny: `audit_ce043ba24e0d` (`01:12:30.977Z`)
  - Hook output: `decision: {"behavior": "deny", "message": "Control Tower decision: DENIED"}` (`correlation_id: 6494ae60edc44a12`)
  - Denied marker: `/tmp/poket_v156_codex_e2e_ws/deny_marker.txt` = **`ABSENT`** (no `/consume` claim)

## Staging DB Delta (Pre → Post)

- `device_registration`: `1 → 1`
- `approval_request`: `15 → 17` (`+2`)
- `notification`: `24 → 28` (`+4`)
- `audit_event`: `90 → 96` (`+6`)

## Cleanup, Rollback & 6/6 Global Config Parity

- `agent_702025f7fddd` revoked (`200`), subsequent `/agents/identity` → **`401`**.
- `~/.codex/config.toml` restored **byte-for-byte** from backup (`SHA-256: 3183a98b4d6df02d4ef0bb2fafb8addc95a14f76ae1e5603a370b1b00512d231`).
- All **6/6** protected configs (`~/.codex/config.toml`, `~/.codex/hooks.json`, `~/.claude/settings.json`, `claude_desktop_config.json`, `~/.gemini/config/hooks.json`, `~/.cloudflared/config.yml`) match pre-experiment SHA-256 byte-for-byte.
- Removed `agent.token`, backup file, and `/tmp/poket_v156_codex_e2e_ws/.codex/`.
- `PUBLIC_HEALTH=200`, `PUBLIC_UNAUTH_APPROVALS=401`, `PORT_8000=FREE`.

## Preserved Open Items (Outside Native GUI Proof Scope)

- `V155_STALE_TOKEN_AUTH_AUDIT`: `UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`
- `PK08_HOSTED_CI`: `PARTIAL_BLOCKED`
- `PUBLIC_DISTRIBUTION`: `BLOCKED` (Developer ID signing, notarization, 24/7 hosting, CI)
- Classic Claude Desktop chat/MCP approval dialogs (non-`Code` tab) remain outside hook scope.
