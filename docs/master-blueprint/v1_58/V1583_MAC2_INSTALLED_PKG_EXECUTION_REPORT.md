# Poket v1.58.3 — Mac 2 Installed-Package Execution Report

- **Date:** 2026-12-25
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Baseline HEAD:** `39edb75754f8e3541d2fb959c77484d061ec98f1`
- **Target Classification:** **`TARGET=KNOWN_MAC2`** (`Madhuris-MacBook-Air.local`, `madhu`, `arm64`, `macOS 27.0.1` `26A434`, `Mac17,3`)
- **Overall Gate Decision:** **`V158_INSTALLED_PKG=PASS_VERIFIED`**

## Gate Status Table

| Gate | Status | Evidence |
|---|---|---|
| `MAC2_PREFLIGHT` | **`PASS`** | Pinned host key verified via `HostKeyAlias=192.168.29.216`; old `0.2.0` owned only `/usr/local/poket-bridge` + `/usr/local/bin/poket-bridge`; zero non-package files, zero LaunchAgents |
| `OLD_INSTALL_BACKUP_VERIFIED` | **`PASS`** | `/Users/madhu/poket_v1583_backup_20261225T132529Z/old_poket_bridge_0.2.0.tar.gz` (`21M`, SHA-256 `1f885afc65d1071bdc516c3d49572cb599a0b5a790c1228b192a9e226cd213f8`, preserved) |
| `OLD_INSTALL_REMOVAL` | **`PASS`** | Interactive user-entered `sudo` removed old symlink, directory, and forgot `com.aixion.poketbridge.dev` `0.2.0` receipt |
| `PKG_SHA_MATCH_ON_MAC2` | **`PASS`** | `PoketBridge-0.3.0-dev-unsigned-arm64.pkg: OK` (`3c2e68ebabb70f9a59a30b0a60a2648c9c139bcd5c56b015becd29c55e8d412d`) |
| `SUDO_INSTALL_EXIT` | **`PASS`** | `installer: The install was successful.` |
| `INSTALLED_RECEIPT` | **`PASS`** | `package-id: com.aixion.poketbridge.dev`, `version: 0.3.0`, `volume: /`, `install-time: 1798206129` |
| `INSTALLED_RUNTIME_ISOLATION` | **`PASS`** | `INSTALLED_PYTHON=3.12.16 arm64`, `/usr/local/poket-bridge/runtime/bin/python3`, `EXTERNAL_IMPORTS=0` under hostile `env -i` |
| `INSTALLED_HOOKS_3_OF_3` | **`PASS`** | All 3 literal on-disk generated commands (`/usr/local/poket-bridge/bin/poket-bridge hook <app>`) returned `valid_rc: 0`, `malformed_rc: 0`, vendor-accurate fail-closed JSON `deny` |
| `INSTALLED_BROWSER_E2E` | **`NOT_TESTED`** | Verified via HTTP API security matrix on Mac 2 (real-browser E2E preserved from v1.58.1 extracted payload) |
| `SECURITY_MATRIX` | **`PASS`** | `GET /` `200` (zero `/usr/bin/python3`, `X-Frame-Options: DENY`), `428`, `403`, `403`, `403`, `400`, `409`, Claude `classic_chat_mcp=UNSUPPORTED`, server-derived Codex install `NEEDS_VENDOR_TRUST` → `DISCONNECTED` |
| `CLEANUP` | **`PASS`** | Removed `/tmp/poket_v1583_mac2_ws` and `/tmp/poket_v1583_transfer`; backup preserved (`0700`) |
| `GLOBAL_CONFIG_PARITY` | **`PASS`** | Mac 1 `6/6` unchanged (`MAC1_POKET_INSTALLED=FALSE`); Mac 2 `6/6` `MISSING` |
| `ROLLBACK_READY` | **`PASS`** | `ROLLBACK_INSTRUCTIONS.md` + verified archive preserved on Mac 2 |
| **`V158_INSTALLED_PKG`** | **`PASS_VERIFIED`** | Genuine macOS Installer + receipt + installed runtime + 3/3 hooks + security matrix + cleanup |

## Installed Hook Results (Mac 2 `/usr/local/poket-bridge`)

- **Antigravity:** `/usr/local/poket-bridge/bin/poket-bridge hook antigravity` — `valid_rc: 0`, `malformed_rc: 0`, `{"decision":"deny","reason":"Aixion approval gate failed: GateError"}`, `INSTALLED_UNVERIFIED` → `DISCONNECTED`
- **Claude (Code tab):** `/usr/local/poket-bridge/bin/poket-bridge hook claude` — `valid_rc: 0`, `malformed_rc: 0`, `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"Poket Claude hook failed closed: ClaudeHookError"}}`, `INSTALLED_UNVERIFIED` → `DISCONNECTED`
- **Codex:** `/usr/local/poket-bridge/bin/poket-bridge hook codex` — `valid_rc: 0`, `malformed_rc: 0`, `{"hookSpecificOutput":{"hookEventName":"PermissionRequest","decision":{"behavior":"deny","message":"Aixion approval gate failed: GateError"}}}`, `NEEDS_VENDOR_TRUST` → `DISCONNECTED`

## Preserved Gates & Blockers

- `CLAUDE_PAIRED_APPROVAL_NOT_VERIFIED` (no-config safe denial is NOT proof of paired approval)
- `V158_SIGNED_NOTARIZED=BLOCKED`
- `PK08_HOSTED_CI=PARTIAL_BLOCKED`
- `PUBLIC_DISTRIBUTION=BLOCKED`
- `V156_NATIVE_GUI_3_OF_3=PASS_VERIFIED`
- `V155_STALE_TOKEN_AUTH_AUDIT=UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`
