# Poket New Chat Continuity Handoff — v1.36 (Append-Only)

## CURRENT AUTHORITY (v1.36)

- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private)
- **Branch:** `feat/poket-a3-stage2-integration-v1` (`/Users/madhuram/AixionLab/poket-a3-stage2-wt`)
- **Fixed & Verified in v1.36:**
  - `bridge/poket_bridge.py`: removed invalid regex `"matcher": "*"` from Codex `PermissionRequest` entry.
  - **`A3_INSTALLED_CODEX_NATIVE`: `PASS_VERIFIED`** (`approval_98382862ade1`, `7.97s` → `EXPIRED`/`deny`, marker absent, `409`/`401`).
  - **`A3_STAGE2B_BRIDGE_PKG`: `PASS_VERIFIED_DEV_MAC`** (`10/10` pytest, dev `.pkg` `8bbaa306...`, absent+existing restore PASS).
  - **`A3_UNIFIED_AGY_FCM`: fail-closed timeout verified** (`approval_c875c5f367df`, `notification_57c7711728a1` `SENT`, locked cellular receipt, no tap in 300s → `EXPIRED`/`deny`, marker absent, `409`/`401`).
- **Remaining Optional/Final Steps to Declare Full A3 `PASS_VERIFIED`:**
  1. One live founder tap on a fresh installed-Bridge `agy` push while locked over cellular.
  2. Fresh unfolded branded-login screenshot.
  3. Clean separate-Mac `.pkg` install test & merge decision into `feat/poket-delivery-slice-v1`.
