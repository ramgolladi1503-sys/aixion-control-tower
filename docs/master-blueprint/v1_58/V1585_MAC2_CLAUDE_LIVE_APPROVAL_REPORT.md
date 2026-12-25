# Poket v1.58.5 — Mac 2 `0.3.1` Installed + Official Claude Desktop Verified

- **Date:** 2026-12-25
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Baseline HEAD:** `77987a5e08071679a7ef55bf86c5beb536e0d313`
- **Mac 2 Target:** `Madhuris-MacBook-Air.local` (`madhu`, `arm64`, `macOS 27.0.1` `26A434`)

## Verified Results

1. **Poket Bridge `0.3.1-dev-unsigned-arm64` Installed on Mac 2:**
   - Package SHA-256: `2db89ceba076c13af235a324eb5619ba00868f46dfe656b3badd098e6dc4c585` (`OK`)
   - Installer output: `installer: The install was successful.`
   - Receipt: `com.aixion.poketbridge.dev`, `version: 0.3.1`, `volume: /`, `install-time: 1798221692`
   - Prior backups preserved: `0.2.0` (`/Users/madhu/poket_v1583_backup_20261225T132529Z`) and `0.3.0` (`/Users/madhu/poket_v1585_backup_20261225T175910Z`).
2. **Official Signed Claude Desktop Installed on Mac 2:**
   - Version: **`20.3155.1`** (`com.anthropic.claudefordesktop`)
   - Code signature: `Developer ID Application: Anthropic PBC (Q6L2SF6YDW)` (`TeamIdentifier=Q6L2SF6YDW`)
   - User signed in locally.
3. **Installed `0.3.1` Claude Hook Negative Matrix (Hostile `env -i`):**
   - Exact generated command: `/usr/local/poket-bridge/bin/poket-bridge hook claude --config /private/tmp/poket_v1585_mac2_ws/.claude/poket_claude_config.json`
   - `missing_config` → `RC=0`, `deny` (`ClaudeHookError`)
   - `corrupted_config` → `RC=0`, `deny` (`JSONDecodeError`)
   - `insecure_mode_0644` → `RC=0`, `deny` (`ClaudeHookError`)
   - `symlink_config` → `RC=0`, `deny` (`OSError`)
   - `unreachable_backend` → `RC=0`, `deny` (`Approval request outcome ambiguous; failing closed`)
   - Result: **`INSTALLED_031_NEGATIVE_CASES=PASS`**
4. **Installed `0.3.1` HTTP Security Matrix:** **`INSTALLED_031_SECURITY_MATRIX=PASS`** (zero `/usr/bin/python3`, `X-Frame-Options: DENY`, `428`, `403`, `403`, `403`, `400`, `409`, server-derived `--config` command, `INSTALLED_UNVERIFIED` → `DISCONNECTED`).
5. **Cleanup & Parity:** Removed `/tmp/poket_v1585_mac2_ws` and `/tmp/poket_v1585_transfer`. Mac 1 `6/6` unchanged. Mac 2 `5/6` `MISSING`; `claude_desktop_config.json` created by Anthropic Claude Desktop login (`94976ae5a043eb980a6393db6293b0c4c32fcc5f00b0a8c9b886b07955168029`).

## Gate Status

| Gate | Status |
|---|---|
| `MAC2_INSTALL_031` | **`PASS_VERIFIED`** |
| `MAC2_CLAUDE_DESKTOP_INSTALL` | **`PASS_VERIFIED`** (`20.3155.1`, Anthropic PBC `Q6L2SF6YDW`) |
| `INSTALLED_031_CLAUDE_HOOK_MATRIX` | **`PASS_VERIFIED`** (5/5 fail-closed cases) |
| `INSTALLED_031_SECURITY_MATRIX` | **`PASS_VERIFIED`** |
| `CLAUDE_PAIRED_APPROVAL` | **`CLAUDE_PAIRED_APPROVAL_NOT_VERIFIED`** (awaiting live GUI + Pixel Approve/Deny) |
| `INSTALLED_GUI_E2E` | **`INSTALLED_GUI_E2E_NOT_TESTED`** |
| `V158_SIGNED_NOTARIZED` | **`BLOCKED`** |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** |
| `PUBLIC_DISTRIBUTION` | **`BLOCKED`** |
| `V156_NATIVE_GUI_3_OF_3` | **`PASS_VERIFIED`** (historical) |
| `V155_STALE_TOKEN_AUTH_AUDIT` | **`UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`** |

## One Next Action

Authorize pairing a fresh revocable staging agent identity on Mac 2 for a disposable workspace `/tmp/poket_v1585_live_claude_ws`, then open that workspace in Claude Desktop's **Code** tab on Mac 2 to run the genuine Pixel **Approve** and **Deny** tests.
