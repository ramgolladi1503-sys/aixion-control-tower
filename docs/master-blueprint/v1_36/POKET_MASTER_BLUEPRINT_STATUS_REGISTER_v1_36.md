# Poket Master Blueprint Status Register — v1.36 (Append-Only)

**Date (UTC):** 2026-12-23
**Branch:** `feat/poket-a3-stage2-integration-v1`
**Prior Register:** `docs/master-blueprint/v1_35/POKET_MASTER_BLUEPRINT_STATUS_REGISTER_v1_35.md`

## CURRENT AUTHORITY (v1.36)

- **`A3_INSTALLED_CODEX_NATIVE`:** **`PASS_VERIFIED`** — Removed `"matcher": "*"` from `bridge/poket_bridge.py` Codex entry; expanded `.pkg` Bridge-installed `.codex/hooks.json` + `codex-cli 0.180.0` emitted `approval_98382862ade1` over public HTTPS, expired at **`7.97s`**, hook `decision: "deny"`, marker absent, late/replay/conflict/stale-fp **`409`**, revoke **`200`** → **`401`**.
- **`A3_STAGE2B_BRIDGE_PKG`:** **`PASS_VERIFIED_DEV_MAC`** — `10/10` pytest, dev `.pkg` SHA-256 `8bbaa306...`, both pre-existing and absent hook config restore tests **PASS**.
- **`A3_UNIFIED_AGY_FCM`:** **`PARTIAL_BLOCKED`** — Installed-Bridge `agy` emitted `approval_c875c5f367df`, automatic inline FCM `notification_57c7711728a1` → `SENT` (`push_attempts=1`), Android received & displayed while locked (`wifi_on=0`, zero `adb reverse`), timed out fail-closed after 300s with no live founder tap (`EXPIRED`/`deny`, marker absent, `409`/`401`). Prior founder-approved resume proofs (`v1.31`, `v1.33`) preserved.
- **Preserved Gates:** A1 `PASS_VERIFIED` (v1.31), A2 `PASS_VERIFIED` (v1.29), PK-08 Hosted PR CI `PARTIAL_BLOCKED`.
