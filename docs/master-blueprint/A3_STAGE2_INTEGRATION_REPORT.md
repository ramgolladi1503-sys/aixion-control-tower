# Poket A3 — Stage 2A + 2B Integration Report

**Date (UTC):** 2026-12-23
**Integration Branch:** `feat/poket-a3-stage2-integration-v1` (worktree: `/Users/madhuram/AixionLab/poket-a3-stage2-wt`)
**Base Commit:** `4f8228ee527f2f1dc9ee82e829f2d77b204910b7` (A3 Stage 1, v1.32)
**`A3_STAGE2_STATUS`:** **`PARTIAL_BLOCKED`** *(major verified progress across 2A, 2B, and unified Bridge→FCM→Pixel→agy resume; exact remaining items listed honestly below)*

## Executive Summary

| Gate | Status | Key Proof |
|---|---|---|
| Bridge source backup | **`PASS_VERIFIED`** | `origin/feat/poket-bridge-installer-v1` @ `bfaf5a0123583762bc1b8ee8aaf35446c4054916` |
| `docs/build-scope.json` amendment | **`PASS_VERIFIED`** | Added `"bridge/"` only; `active: "B04"` and all other fields preserved |
| Stage 2A — Android Colorful Minimalism | **`PASS_VERIFIED` (code/build/tests + full-screen wave Pixel); final glass APK pending USB reconnect** | `221/221` unit tests passed (`0` fail/err/skip); full-screen wave APK (`a145d809...`) verified on Pixel Fold folded & unfolded; final transparent-glass + apricot-ripple APK (`2f3b6f48...`) built & tested, awaiting USB reconnect for install & screenshot |
| Stage 2B — Standalone Mac Bridge | **`PASS_VERIFIED` (local dev-Mac isolated payload); separate clean Mac `NOT_RUN`** | `10/10` pytest passed; unsigned dev `.pkg` (`2b7da7e1...`) bundles `integrations/` hooks + `SSL_CERT_FILE=/etc/ssl/cert.pem`; fixed idempotent reinstall backup overwrite bug; byte-for-byte uninstall restore verified |
| Phase 3 — Unified Bridge→Pixel→FCM→`agy` | **`PASS_VERIFIED`** | `approval_ceadbde95319`, `notification_daaef96d6fbc` `SENT` (`push_attempts=1`), Android `AixionFCM: Push received` + `NotificationRecord` while locked (`wifi_on=0`, zero `adb reverse`), approved, claimed (`auto_approve`), marker `A3_UNIFIED_BRIDGE_PIXEL_FCM_OK`, replay/conflict `409`, revoke `200`→`401`, Bridge uninstall deleted empty `.agents/hooks.json` |
| Phase 3 — Unified Codex `0.180.0` via Bridge | **`PARTIAL_BLOCKED`** | Three PTY attempts (`task-6245`, `task-6253`, `task-6283`) produced zero `codex_hook_stderr.jsonl` and zero backend approvals. Prior A1 Codex `0.180.0` proof (`approval_0f59e049d6a0`, v1.30) remains preserved. |
| PK-08 GitHub-hosted PR CI | **`PARTIAL_BLOCKED`** | Unchanged |

## Stage 2A — Android Colorful Minimalism Details

- Cherry-picked `3f8d677` and `8361910` from `feat/poket-colorful-minimalism-ui` without modifying `main` or `integ/b04-v4-remote`.
- Reconciled `ConnectorsScreen.kt` manually: kept **100%** of delivery's native QR scanner, pairing-code redemption, and revocation logic; replaced stale `(pairing pending)` and hardcoded CLI version labels with capability-driven badges (`Verified live · Cellular + FCM + QR pairing`, `Verified live · Cellular + timeout fail-closed`).
- **Founder visual feedback iterations (all applied & rebuilt):**
  1. Moved `ColorfulWaveBackdrop` out of individual cards to the **full-screen root background** behind a transparent `Scaffold` and `TopAppBar`.
  2. Added `navigationBarsPadding()` to the bottom `NavigationBar` so unfolded Pixel 10 Pro Fold taskbar never clips navigation labels.
  3. Removed the nested wave inside `HomeAttentionHero` and converted `TowerPanel` / `TowerHeroPanel` to subtle **transparent glass** (`Color.White.copy(alpha = 0.04f..0.08f)`) so content sits directly over the flowing backdrop.
  4. Replaced Material 3's default off-white ripple/indicator on the bottom navigation bar with theme-matched apricot (`LocalRippleConfiguration provides RippleConfiguration(color = palette.brand)`, `indicatorColor = palette.brand.copy(alpha = 0.22f)`).
- **APK builds (all with `-PAIXION_FIREBASE_CONFIG_ENABLED=true` and `processDebugGoogleServices`):**
  - Initial CM+FCM APK: `2be456a33a123ba82ef7bcfddfb2ad41538582c6e9f8dd411001ae22d32dea0a` (`221/221` tests)
  - Full-screen wave APK (verified on Pixel folded + unfolded): `a145d809bd0a73a07624af9e60a060cb13159cd5cbce86560f3fa7c8a68d16bc`
  - Final transparent-glass + apricot-ripple APK (built & tested; pending USB reconnect): `2f3b6f488ea0f7b24e6d167b1466b69c48710c79420ded27727d3a9bc563aa6a` (`221/221` tests, `0` fail/err/skip)
- **Privacy hygiene:** 3 accidental unfolded screenshots showing the Android taskbar overlay (`Google Photos` / `Gemini`) were immediately deleted and never committed. Clean screenshots retained under `docs/evidence/a3-stage2/`.

## Stage 2B — Standalone Mac Bridge Details

- Added `"bridge/"` to `docs/build-scope.json` `allowed_roots` (only change in that file).
- Brought all 6 Bridge files from `bfaf5a0` into the integration branch.
- **Hardening applied:**
  1. `bridge/macos/build_dev_pkg.sh`: bundles `integrations/aixion_deadline_http.py`, `scope_contract_guard.py`, `antigravity/aixion_pre_tool_hook.py`, `codex/aixion_permission_request_hook.py`, and `codex/host_security.py` into `/usr/local/poket-bridge/integrations/`. Explicitly records `python_runtime_bundled: false` and `python_prerequisite: "python3 >= 3.11 required on host"`.
  2. `bridge/poket_bridge.py`: `_default_hook_command()` prefers the bundled hook relative to `__file__`, exports `PYTHONPATH` and `SSL_CERT_FILE=/etc/ssl/cert.pem` (no `verify=False` or `-k`).
  3. `_backup_file()` writes timestamped backups with `0600` owner-only permissions.
  4. **Bug fixed:** `install_hooks()` previously created a new backup on every reinstall, overwriting the clean pre-Poket backup during idempotent reinstalls and breaking byte-for-byte uninstall restore. Now preserves the original backup when a Poket entry is already present.
- **Package artifact (unsigned dev-only — NOT production-ready, NOT signed, NOT notarized):**
  - Path: `/tmp/poket_a3_bridge_dist/PoketBridge-0.1.0-dev-unsigned.pkg` (`60094` bytes)
  - SHA-256: `2b7da7e15d196c58c150b073595d5487516774d7c8a12b46905448dee3d2817e` (`SHA256SUMS.txt: OK`)
- **Tests:** `pytest bridge/tests/test_poket_bridge.py -q` → **`10 passed in 3.66s`**.
- **Isolated expanded-payload lifecycle test:** `detect` (`agy 1.6.3`, `codex-cli 0.180.0`) → no-consent fails closed → `--consent` installs with `0600` backup → idempotent reinstall preserves original backup → `uninstall` restores original bytes **byte-for-byte**.

## Phase 3 — Unified Acceptance Evidence

- **Pairing API lifecycle:** `POST /agents/pairing-codes` (`200`) → `status` (`PENDING`) → `redeem` (`200`, `agent_7f3cb6c1a3f4`) → `status` (`PAIRED`) → replay (`409`).
- **Bridge-installed `agy` hook + inline FCM + cellular Pixel:**
  - `wifi_on=0`, `adb reverse --list` empty, Pixel locked (`showing=true mDreamingLockscreen=true`).
  - Device registered: `device_6b53e020c106` (token redacted).
  - Approval `approval_ceadbde95319` (`audit_f6a43d2e3b8d` at `20:41:14.911634Z`).
  - Automatic inline dispatch: `notification_daaef96d6fbc` → `push_status: "SENT"`, `push_attempts: 1`, `push_error: null`.
  - Android logcat: `02:11:19.225 I AixionFCM: Push received`; `02:11:19.508 NotificationRecord(id=-2034893657, channel=aixion_agent_tasks, importance=4, vis=PRIVATE)`.
  - Approved: `audit_02e40f70dfab` at `20:41:43.155637Z`.
  - Claimed: `audit_d848b20a72cc` at `20:41:44.901298Z`, hook stderr `decision: "auto_approve"`.
  - Marker: `A3_UNIFIED_BRIDGE_PIXEL_FCM_OK`, `agy` exit `0` (`DONE`).
  - Replay `APPROVE`: `409`; conflicting `DENY`: `409`; revoke `agent_f59d8ad5b08e`: `200` → post-revoke probe: `401`.
  - Bridge uninstall cleanly removed `.agents/hooks.json`.
- **Codex `0.180.0` via Bridge-installed hook:** `PARTIAL_BLOCKED` (did not emit `PermissionRequest` in 3 PTY attempts; investigate `matcher: "*"` / PTY startup timing vs A1's working config).

## Cleanup & Protection Verification

- Background daemons canceled/stopped; `/tmp/poket_a3_staging` deleted.
- `PORT_18088_FREE`, `PORT_8000_FREE`, `NO_CLOUDFLARED_RUNNING`.
- `~/.cloudflared/config.yml` SHA-256 unchanged: `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`.
- `CODEX_MARKER_ABSENT`.
- `main`, `integ/b04-v4-remote`, and `feat/poket-delivery-slice-v1` untouched.
- Zero secrets/credentials committed. `$0` spend.

## Next Decision Needed

1. Reconnect Pixel via USB briefly to install & visually inspect the final transparent-glass + apricot-ripple APK (`2f3b6f48...`).
2. Investigate why `codex-cli 0.180.0` did not trigger the Bridge-installed `.codex/hooks.json` in PTY (compare `matcher: "*"` vs omitting `matcher` as in A1 v1.30).
3. Decide when to run a clean separate-Mac `.pkg` test and whether to merge `feat/poket-a3-stage2-integration-v1` into `feat/poket-delivery-slice-v1`.
