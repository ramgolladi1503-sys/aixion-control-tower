# Poket v1.58.5 — Mac 2 Claude Desktop Live Approval Report (`BLOCKED_PLAN_REQUIRED`)

- **Date:** 2026-12-25
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Baseline HEAD:** `78538846ab32faa976c679daa68076469d153ff8`
- **Overall Result:** **`CLAUDE_PAIRED_APPROVAL=BLOCKED_PLAN_REQUIRED`**

## What Completed & Verified on Mac 2

- **Installed `PoketBridge-0.3.1-dev-unsigned-arm64.pkg`:** `com.aixion.poketbridge.dev` `0.3.1` (`install-time: 1798221692`, SHA-256 `2db89ceba076c13af235a324eb5619ba00868f46dfe656b3badd098e6dc4c585`).
- **Installed Official Signed Claude Desktop:** `20.3155.1` (`com.anthropic.claudefordesktop`, `Developer ID Application: Anthropic PBC (Q6L2SF6YDW)`).
- **5/5 Hostile-`env -i` Hook Matrix & HTTP Security Matrix:** `PASS_VERIFIED`.
- **Fresh Disposable Staging Pairing & Clean Revocation:**
  - Created & paired `agent_48d561b21d90` (`pair_71f003b98ee4`, provider `CLAUDE`, project `project_0089f2520e91`).
  - Installed workspace-local `.claude/settings.json` via `0.3.1` Bridge (`--config /private/tmp/poket_v1585_live_claude_ws/.claude/poket_claude_config.json`, `0600` non-secret config, token in `0600` `/tmp/poket_v1585_claude_sec/agent_token.txt` via `env.AIXION_AGENT_TOKEN_FILE`).
  - Revoked `agent_48d561b21d90` (`POST /agents/agent_48d561b21d90/token/revoke` → `200`).
  - Verified subsequent authenticated call returned **`401`**.
  - Removed `/tmp/poket_v1585_claude_sec` and `/tmp/poket_v1585_live_claude_ws` (`MAC2_CLEANUP_OK=TRUE`).

## Precise Blocker

- **`BLOCKED_PLAN_REQUIRED`:** Mac 2's Claude Desktop account is on the **Free plan**. Anthropic gates the Claude Desktop **Code** tab behind a paid **Pro** subscription, so the operator could not open a Code-tab local session on Mac 2. The operator does not want to sign their Pro account into Mac 2.
- No live GUI Approve/Deny was fabricated or substituted with CLI.

## Gate Status

| Gate | Status |
|---|---|
| `MAC2_INSTALL_031` | **`PASS_VERIFIED`** |
| `MAC2_CLAUDE_DESKTOP_INSTALL` | **`PASS_VERIFIED`** (`20.3155.1`, Anthropic PBC `Q6L2SF6YDW`) |
| `INSTALLED_031_CLAUDE_HOOK_MATRIX` | **`PASS_VERIFIED`** (5/5 fail-closed cases) |
| `INSTALLED_031_SECURITY_MATRIX` | **`PASS_VERIFIED`** |
| `DISPOSABLE_AGENT_REVOKE_401` | **`PASS_VERIFIED`** (`agent_48d561b21d90` → `200` revoke → `401` auth check) |
| `CLAUDE_PAIRED_APPROVAL` | **`BLOCKED_PLAN_REQUIRED`** (Free plan lacks Code tab on Mac 2) |
| `INSTALLED_GUI_E2E` | **`INSTALLED_GUI_E2E_NOT_TESTED`** |
| `V158_SIGNED_NOTARIZED` | **`BLOCKED`** |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** |
| `PUBLIC_DISTRIBUTION` | **`BLOCKED`** |
| `V156_NATIVE_GUI_3_OF_3` | **`PASS_VERIFIED`** (historical — Claude Code tab already proven on Mac 1 Pro account!) |
| `V155_STALE_TOKEN_AUTH_AUDIT` | **`UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`** |

## One Next Action

Since Mac 1 already has the **Claude Pro** subscription (and Claude Code tab was proven in v1.56), either authorize running the **`0.3.1` extracted-payload** (non-installed) Claude Code-tab live test against a disposable workspace on **Mac 1**, or keep Mac 2's **`0.3.1`** tested against **Antigravity Desktop (`2.43.1`)**, which IS already installed on Mac 2 without a Claude Pro subscription.
