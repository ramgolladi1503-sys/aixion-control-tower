# Poket v1.58.5 — Mac 2 Claude Desktop Installation & Live Approval Checkpoint

- **Date:** 2026-12-25
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Baseline HEAD:** `18a265a262a949d76a4bf54eede364cb0223de88`
- **Mac 2 Target:** `Madhuris-MacBook-Air.local` (`madhu`, `arm64`, `macOS 27.0.1` `26A434`, `381Gi` free)

## Completed in v1.58.5

1. **Bumped & rebuilt self-contained package (`0.3.1-dev-unsigned-arm64`):**
   - Path: `/tmp/poket_v1585_bridge_dist/PoketBridge-0.3.1-dev-unsigned-arm64.pkg`
   - Size: `18,285,634` bytes (`17.4 MiB`)
   - SHA-256: `2db89ceba076c13af235a324eb5619ba00868f46dfe656b3badd098e6dc4c585`
   - Build Commit: `18a265a262a949d76a4bf54eede364cb0223de88` (includes v1.58.4 deterministic Claude `--config` delivery!)
   - Extracted payload verified: `PAYLOAD_SECRET_SCAN_CLEAN=TRUE`, generated command `/private/tmp/poket_v1585_extract/usr/local/poket-bridge/bin/poket-bridge hook claude --config /private/tmp/poket_v1585_ws/.claude/poket_claude_config.json`, `RC=0`, fail-closed `PreToolUse` JSON `deny`.
2. **Regression:** `PYTHONPATH=. /Users/madhuram/AixionLab/.venvs/poket-b01/bin/pytest bridge/tests/ -q` → `48 passed in 7.86s`.
3. **Backed up Mac 2 installed `0.3.0`:** `/Users/madhu/poket_v1585_backup_20261225T175910Z/old_poket_bridge_0.3.0.tar.gz` (SHA-256 `d976925ca789aebfd1f6f534dc8d1090dd556ff6d17320f02b1423aab903541c`; prior v0.2.0 backup intact).
4. **Staged `0.3.1` on Mac 2:** `/tmp/poket_v1585_transfer/PoketBridge-0.3.1-dev-unsigned-arm64.pkg` (`PKG_031_SHA_MATCH_ON_MAC2=PASS`).

## Narrow Blockers (No Unverified PASS Claimed)

1. **Claude Desktop absent on Mac 2:** `curl` to `https://claude.ai/api/desktop/darwin/universal/dmg/latest/redirect` returned HTTP `403` (Cloudflare bot challenge — not bypassed). Needs direct download/install from `https://claude.ai/download` on Mac 2 + local sign-in.
2. **Interactive `sudo` needed on Mac 2:** `SUDO_NOPASS=FALSE` prevents unattended replacement of installed `0.3.0` → staged `0.3.1`.

## Gate Status

| Gate | Status |
|---|---|
| `PKG_031_BUILD_AND_PAYLOAD_VERIFY` | **`PASS_VERIFIED`** |
| `MAC2_BACKUP_030_AND_STAGE_031` | **`PASS_VERIFIED`** |
| `MAC2_INSTALL_031` | **`BLOCKED_NEEDS_INTERACTIVE_SUDO`** |
| `MAC2_CLAUDE_DESKTOP_INSTALL` | **`BLOCKED`** (HTTP `403` bot gate; install directly via browser) |
| `CLAUDE_PAIRED_APPROVAL` | **`CLAUDE_PAIRED_APPROVAL_NOT_VERIFIED`** |
| `INSTALLED_GUI_E2E` | **`INSTALLED_GUI_E2E_NOT_TESTED`** |
| `GLOBAL_CONFIG_PARITY` | **`PASS_VERIFIED`** (Mac 1 `6/6` unchanged, Mac 2 `6/6` `MISSING`) |
| `V158_SIGNED_NOTARIZED` | **`BLOCKED`** |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** |
| `PUBLIC_DISTRIBUTION` | **`BLOCKED`** |
| `V156_NATIVE_GUI_3_OF_3` | **`PASS_VERIFIED`** (historical) |
| `V155_STALE_TOKEN_AUTH_AUDIT` | **`UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`** |
