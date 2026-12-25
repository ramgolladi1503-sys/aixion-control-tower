# Poket v1.58.3 — Mac 2 Installed-Package Execution Report

- **Date:** 2026-12-25
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Starting HEAD:** `3a17fddeb4735a1f8309fd3b7c94be933253ab31`
- **Target Classification:** **`TARGET=KNOWN_MAC2`**
- **Overall Gate Decision:** **`V158_INSTALLED_PKG=BLOCKED_NEEDS_INTERACTIVE_SUDO`**

## Target & Preflight Verification

- **Mac 1 (Primary Dev Mac):** `RAMs-MacBook-Pro.local`, user `madhuram`, `MAC1_POKET_INSTALLED=FALSE`, `LOCAL_HEAD == REMOTE_HEAD == 3a17fddeb4735a1f8309fd3b7c94be933253ab31`, `DIRTY_COUNT=0`, `6/6` protected global configs unchanged.
- **Mac 2 (Isolated Test Mac):** `Madhuris-MacBook-Air.local` (pinned ED25519 host key verified via `HostKeyAlias=192.168.29.216` + `StrictHostKeyChecking=yes`), user `madhu`, `arm64`, `macOS 27.0.1 (26A434)`, `Mac17,3`, `382Gi` free on `/System/Volumes/Data`.
- **Existing Old Install:** `com.aixion.poketbridge.dev` v`0.2.0` (`install-time: 1798134180`, `2784` receipt entries / `1389` actual files+dirs, zero non-package files, zero LaunchAgents, zero running daemons). Symlink `/usr/local/bin/poket-bridge -> /usr/local/poket-bridge/bin/poket-bridge`.
- **Mac 2 Protected Configs:** `6/6` `MISSING` (clean).

## Backup & Package Staging (Verified)

- **Backup Directory (`0700`):** `/Users/madhu/poket_v1583_backup_20261225T132529Z`
- **Archive:** `old_poket_bridge_0.2.0.tar.gz` (`21M`), SHA-256 `1f885afc65d1071bdc516c3d49572cb599a0b5a790c1228b192a9e226cd213f8` (`OK` on revalidation; non-destructive extraction test passed).
- **Rollback Instructions:** Preserved at `/Users/madhu/poket_v1583_backup_20261225T132529Z/ROLLBACK_INSTRUCTIONS.md`.
- **Staged Replacement Package:** `/tmp/poket_v1583_transfer/PoketBridge-0.3.0-dev-unsigned-arm64.pkg`, `18,285,048` bytes, SHA-256 `3c2e68ebabb70f9a59a30b0a60a2648c9c139bcd5c56b015becd29c55e8d412d` (`MATCH`).

## Blocker

- `SUDO_NOPASS=FALSE` on Mac 2. Antigravity's non-interactive shell has no privileged TTY, so interactive `sudo` cannot run here. No password was solicited, logged, or bypassed.

## Gate Status Table

| Gate | Status |
|---|---|
| `TARGET_CLASSIFICATION` | **`TARGET=KNOWN_MAC2`** |
| `MAC2_PREFLIGHT` | **`PASS`** |
| `OLD_INSTALL_BACKUP_VERIFIED` | **`PASS`** |
| `PKG_SHA_MATCH_ON_MAC2` | **`PASS`** |
| `ROLLBACK_READY` | **`PASS`** |
| `OLD_INSTALL_REMOVAL` | **`BLOCKED_NEEDS_INTERACTIVE_SUDO`** |
| `SUDO_INSTALL_EXIT` | **`NOT_TESTED`** |
| `INSTALLED_RECEIPT` | **`NOT_TESTED`** (still `0.2.0`) |
| `INSTALLED_RUNTIME_ISOLATION` | **`NOT_TESTED`** |
| `INSTALLED_HOOKS_3_OF_3` | **`NOT_TESTED`** |
| `INSTALLED_BROWSER_E2E` | **`NOT_TESTED`** |
| `SECURITY_MATRIX` | **`NOT_TESTED`** (on installed pkg) |
| `GLOBAL_CONFIG_PARITY` | **`PASS`** (`6/6` unchanged Mac 1, `6/6` absent Mac 2) |
| `V158_INSTALLED_PKG` | **`BLOCKED_NEEDS_INTERACTIVE_SUDO`** |
| `CLAUDE_PAIRED_APPROVAL_NOT_VERIFIED` | **`RECORDED`** |
| `V158_SIGNED_NOTARIZED` | **`BLOCKED`** |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** |
| `PUBLIC_DISTRIBUTION` | **`BLOCKED`** |
| `V156_NATIVE_GUI_3_OF_3` | **`PASS_VERIFIED`** (preserved) |
| `V155_STALE_TOKEN_AUTH_AUDIT` | **`UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`** |
