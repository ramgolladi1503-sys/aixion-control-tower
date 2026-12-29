# Poket v1.59 — Mac 2 Paused & Resume Checkpoint

- **Date:** 2026-12-29
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Starting HEAD:** `124d3404c8f7c00dfedbc6a48cf680f018b4de72`
- **Mac 2 State:** **`FROZEN_INACCESSIBLE`** — do **not** attempt SSH or modify Mac 2 during v1.59 offline work.

## Preserved Verified Evidence (Historical — Do Not Conflate With New Builds)

- **Mac 2 Identity:** `Madhuris-MacBook-Air.local` (`madhu`, Apple Silicon `arm64`, `macOS 27.0.1` `26A434`, `Mac17,3`).
- **v1.58.3 Installed `0.3.0` (`V158_INSTALLED_PKG=PASS_VERIFIED`):**
  - Artifact SHA-256 (historical `0.3.0`): `3c2e68ebabb70f9a59a30b0a60a2648c9c139bcd5c56b015becd29c55e8d412d`
  - Verified genuine macOS Installer, receipt `com.aixion.poketbridge.dev` `0.3.0` (`install-time: 1798206129`), bundled CPython `3.12.16`, `EXTERNAL_IMPORTS=0`, `3/3` fail-closed hooks, and HTTP security matrix.
  - Installed browser E2E and live packaged Pixel approval remain **`NOT_TESTED`**.
- **v1.58.3 Old `0.2.0` Backup (Mac 2, preserved):**
  - Path: `/Users/madhu/poket_v1583_backup_20261225T132529Z`
  - Archive: `old_poket_bridge_0.2.0.tar.gz` (SHA-256 `1f885afc65d1071bdc516c3d49572cb599a0b5a790c1228b192a9e226cd213f8`)
- **v1.58.4 Source Config Delivery:**
  - `bridge/desktop_onboarding.py` (`claude_workspace_config_path()` + `build_hook_command("claude", workspace=...)`) and `bridge/poket_bridge.py` (`POST /api/onboarding/install`).
  - Source unit tests verified (`48 passed`). Distinguished from installed binary verification.
- **v1.58.5 Mac 2 `0.3.1` + Signed Claude Desktop (`7853884` / `124d340`):**
  - Receipt upgraded to `com.aixion.poketbridge.dev` `0.3.1` (`install-time: 1798221692`, artifact SHA-256 `2db89ceba076c13af235a324eb5619ba00868f46dfe656b3badd098e6dc4c585`).
  - Prior `0.3.0` backup: `/Users/madhu/poket_v1585_backup_20261225T175910Z` (SHA-256 `d976925ca789aebfd1f6f534dc8d1090dd556ff6d17320f02b1423aab903541c`).
  - `Claude.app` `20.3155.1` (`Q6L2SF6YDW`) installed, but on Free plan (Code tab requires Pro). Disposable `agent_48d561b21d90` revoked (`200` → `401`) and cleaned up.
- **Active Priorities:** **Antigravity Desktop** and **Codex / ChatGPT Desktop** native GUI remote approvals.
- **Deferred:** **Claude Desktop Code tab** live GUI testing is **`DEFERRED_NO_ENTITLEMENT`** (`BLOCKED_PLAN_REQUIRED` on Mac 2 Free plan) — not failed.
- **Preserved Historical & Open Gates:**
  - `V156_NATIVE_GUI_3_OF_3=PASS_VERIFIED` (historical earlier evidence; NOT equated with installed `0.3.0`/`0.3.1` live approval)
  - `V155_STALE_TOKEN_AUTH_AUDIT=UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`
  - `PK08_HOSTED_CI=PARTIAL_BLOCKED`
  - `V158_SIGNED_NOTARIZED=BLOCKED`
  - `PUBLIC_DISTRIBUTION=BLOCKED`

## Exact Mac 2 Resume Checklist (For When Mac 2 Returns)

1. Verify Mac 2 host identity using pinned SSH host key (`HostKeyAlias=192.168.29.216`, `StrictHostKeyChecking=yes`).
2. Confirm current `com.aixion.poketbridge.dev` receipt (`0.3.1`, `install-time: 1798221692`) and compare installed payload against latest source commit.
3. Inventory current installed desktop apps (`Antigravity.app`, `ChatGPT.app`/`Codex.app`) and confirm signed versions/entitlements.
4. Run genuine **Antigravity Desktop** GUI → Pixel LTE **Approve** and **Deny** marker tests via installed Bridge UI (same-run correlation, marker exists iff approved, absent on deny).
5. Run genuine **Codex / ChatGPT Desktop** GUI → Pixel LTE **Approve** and **Deny** marker tests (with genuine vendor per-hook trust review; if GUI absent, record blocker without substituting CLI).
6. Verify revocation (`401`), expiry/timeout fail-closed, uninstall cleanup, and `6/6` protected config parity on both Macs.
