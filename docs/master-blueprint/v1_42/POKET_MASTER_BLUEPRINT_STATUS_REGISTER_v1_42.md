# Poket Master Blueprint Status Register — v1.42 (Append-Only)

**Date (UTC):** 2026-12-24
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `396dc605da2336e93679576408abe96f06ec8d47`)

## CURRENT AUTHORITY (v1.42)

- **`PERSISTENT_PUBLIC_ENDPOINT`:** **`PASS_LIVE`** (`https://staging-poket.aixionlab.com/`, `$0`, single-Mac dev, **NOT 24/7**).
- **`HUMAN_APPROVE_LTE`:** **`PASS_VERIFIED`** (`approval_8452f177678e`, auto-FCM `SENT`, active `15s` lease heartbeat `200 live=True`, real owner tap on locked LTE Pixel → **`APPROVED`** at `30.13s`, replay/conflict `409`, revoke `200→401`).
- **Android Footer UX Fix:** `Last Action` / `HTTP 409` error now renders directly above the Approve/Deny footer (`palette.danger`, `LiveRegionMode.Polite`), surfacing backend `detail` verbatim. `223/223` Android, `17/17` Bridge, `2/2` backend tests passed.
- **Honest Open Items:**
  - `HUMAN_APPROVE_AND_RESUME`: `PARTIAL_VERIFIED` on new URL (inline script called `/claim` `404` instead of `/consume`, so marker not written in this run; v1.37 proved live `agy` hook resume on ngrok).
  - `A3_UNFOLDED_BRANDED_LOGIN`: `NOT_RUN` (Pixel stayed folded `1080x2364`).
  - `A3_CLEAN_MAC_PKG`: `CLEAN_MAC_NOT_RUN`.
  - `PK08_HOSTED_CI`: `PARTIAL_BLOCKED`.
