# Poket A3 — Final Unified Acceptance Report (v1.36)

**Date (UTC):** 2026-12-23
**Integration Branch:** `feat/poket-a3-stage2-integration-v1` (worktree: `/Users/madhuram/AixionLab/poket-a3-stage2-wt`)
**Base Commit:** `da3525d8b0272af725a65925389ee735260ac08e` (v1.35)
**Overall `A3_STATUS`:** **`PARTIAL_BLOCKED`** *(major fix verified: installed-Bridge `codex-cli 0.180.0` `PermissionRequest` 8s timeout now **PASS_VERIFIED**; `agy` automatic FCM lock-screen delivery + fail-closed timeout verified; only live founder tap for the fresh `approval_c875c5f367df`, unfolded branded login capture, and separate clean-Mac `.pkg` test remain open)*

## Acceptance Gate Matrix

| Gate | Status | Evidence |
|---|---|---|
| `A3_STAGE2A_UI` | **`PASS_VERIFIED` (folded)** | `221/221` unit tests; branded `Poket by AixionLab` Sky/Lavender glass APK (`6364d6bb...`) verified on pure cellular (`v1.35`). |
| `A3_STAGE2B_BRIDGE_PKG` | **`PASS_VERIFIED_DEV_MAC`** | `10/10` pytest (`1.35s`); fixed Codex `matcher: "*"` regex bug in `bridge/poket_bridge.py`; unsigned dev `.pkg` (`8bbaa306...`, `SHA256SUMS OK`); both absent-config and pre-existing-config byte-for-byte uninstall restore **PASS** (`PHASE1_LIFECYCLE_BOTH_CASES=PASS`). Separate clean-Mac test: `NOT_RUN`. |
| `A3_INSTALLED_CODEX_NATIVE` | **`PASS_VERIFIED`** | Expanded `.pkg` Bridge-installed `.codex/hooks.json` + bundled hook script + `codex-cli 0.180.0` PTY (`--dangerously-bypass-hook-trust --enable hooks -s workspace-write -a on-request`): emitted **`approval_98382862ade1`** over public HTTPS (`[30.8s]`), expired at **`7.97s`** (`[38.8s]`), returned `decision: "deny"`, marker absent, late/replay/conflicting/stale-fp all **`409`**, revoke **`200`** → **`401`**. |
| `A3_UNIFIED_AGY_FCM` | **`PARTIAL_BLOCKED`** | Expanded `.pkg` Bridge-installed `.agents/hooks.json` emitted **`approval_c875c5f367df`** while Pixel was locked on pure cellular (`wifi_on=0`, zero `adb reverse`, `device_64729764c868`). Automatic inline dispatch: `notification_57c7711728a1` → `SENT` (`push_attempts=1`, zero manual send). Android received & posted (`03:37:43.561 AixionFCM: Push received`, `03:37:43.852 NotificationRecord(id=793528928, importance=4, vis=PRIVATE)`). No founder tap arrived within 300s → **proved fail-closed timeout** (`EXPIRED` / `decision: "deny"`, marker absent, late/conflict `409`, revoke `200`→`401`). Prior founder-approved same-session resume proofs remain preserved (`approval_31da2b81e353` v1.31, `approval_ceadbde95319` v1.33). |
| `A3_FOLDED_UNFOLDED` | **`PARTIAL_BLOCKED`** | Clean folded screenshots verified (`pixel_a3c_*`, v1.35) + earlier unfolded wave screenshots (`pixel_a3_fs_unfolded_*`, v1.33). Fresh unfolded branded-login capture: `NOT_RUN`. |
| `A3_GIT_SYNC` | **`PASS`** | Pushed & verified on `origin/feat/poket-a3-stage2-integration-v1`. |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** | Unchanged (out of scope). |

## Root Cause Fixed in `bridge/poket_bridge.py`

1. Removed `"matcher": "*"` from Codex's `PermissionRequest` entry in `bridge/poket_bridge.py` to match the verified native `codex-cli 0.180.0` schema (omitting `matcher` matches all `PermissionRequest` events cleanly).
2. Confirmed why earlier PTY automation missed `codex-cli 0.180.0`: Codex emits OSC `startup/trust` (`Enter` required to accept trust), then an optional Recap modal (`Esc` dismisses), before the composer accepts prompt text.

## Artifacts & Checksums

- **Unsigned dev `.pkg` (NOT signed / NOT notarized / NOT production-ready):**
  - Path: `/tmp/poket_a3f_bridge_dist/PoketBridge-0.1.0-dev-unsigned.pkg`
  - SHA-256: `8bbaa3060a5bcdc6128b394d91d38c112b1251705e6d10f36305f66a44e8fcd3`
- **APK (`-PAIXION_FIREBASE_CONFIG_ENABLED=true`, staging URL):**
  - SHA-256: `6364d6bb91c0e136f426d21c43eb138f5c88f91ee4ac68a84bf781052b8f26ec`
- **Bridge source backup:** `origin/feat/poket-bridge-installer-v1` @ `bfaf5a0123583762bc1b8ee8aaf35446c4054916`

## Cleanup & Isolation

- `ngrok` (`task-6565`) & `uvicorn` (`task-6577`) stopped.
- Bridge uninstall cleanly removed both `.agents/hooks.json` and `.codex/hooks.json`.
- `/tmp/poket_a3f_staging` and `/tmp/poket_a3f_pkg_expand` deleted.
- `PORT_18088_FREE`, `PORT_8000_FREE`, `NO_CLOUDFLARED_RUNNING`.
- `~/.cloudflared/config.yml` SHA-256 unchanged (`da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`).
- `CODEX_MARKER_ABSENT=TRUE`, `AGY_MARKER_ABSENT=TRUE`.
- Pixel Wi-Fi restored (`wifi_on=1`), `adb reverse --list` empty.
- Protected branches (`main`, `integ/b04-v4-remote`, `feat/poket-delivery-slice-v1`) untouched. `$0` spend. Zero secrets committed.
