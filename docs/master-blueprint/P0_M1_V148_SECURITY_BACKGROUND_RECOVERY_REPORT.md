# Poket P0-M1 v1.48 — Security Hardening & Android B2 Background Recovery Report

**Date (UTC):** 2026-12-24
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `68a3f3bceca37f216f5e3f4d624d7955a6f1c0bb`)
**Staging Endpoint:** `https://staging-poket.aixionlab.com/` (`PASS_LIVE`, `$0`, single-Mac dev, **NOT 24/7**)

## 1. WS-3 Security Hardening & Matrix

- **Real defect fixed:** `bridge/connectivity.py` previously used `urllib.request.urlopen()`, which follows HTTP `301`/`302` redirects by default. Added `_NoRedirectHandler` via `urllib.request.build_opener(HTTPSHandler(context=...), _NoRedirectHandler())` so agent credentials (`X-Aixion-Agent-Id`, `X-Aixion-Agent-Token`) can **never** be forwarded to an untrusted redirect target.
- **Regression test added:** `test_redirect_fails_closed_without_forwarding_credentials` in `bridge/tests/test_connectivity_ws1.py` (verifies `302` fails closed and zero headers hit redirect target). Updated `test_tls_mismatch_fails_closed_without_retry` monkeypatch target to `urllib.request.OpenerDirector.open`.

| Check | Expected | Observed | Status |
|---|---|---|---|
| Staging directory modes (`~/.poket-staging`, `data`, `logs`, `~/.cloudflared/poket-staging`) | `0700` | `drwx------` | **`PASS`** |
| Staging secret file modes (`firebase-sa.json`, `v141_test_creds.json`, `config.yml`, `credentials.json`) | `0600` | `-rw-------` | **`PASS`** |
| LaunchAgent plists inline secrets | None | `ZERO_SECRETS_IN_LAUNCHAGENTS` | **`PASS`** |
| HTTP `302` redirect credential forwarding | Fail closed | `302` rejected, `seen_redirect_target == []` | **`PASS`** |
| TLS mismatch / cert error | Fail closed, `0` retries | `tls_error=True`, `sleeps == []` | **`PASS`** |
| Unauth `/auth/me`, `/projects`, `/approvals`, bad Bearer | `401` | `401 / 401 / 401 / 401` | **`PASS`** |
| Production isolation (`~/.cloudflared/config.yml`, port `8000`) | Untouched | SHA-256 `da03e539...`, `PORT_8000_FREE` | **`PASS`** |

## 2. WS-4 Android B2 — Background Airplane-Mode Offline → Online Test

- **Test executed on physical `Pixel_10_Pro_Fold` (`1080x2364`):**
  1. Backgrounded Poket (`HOME`).
  2. Enabled airplane mode (`AIRPLANE_ON=1`).
  3. Brought Poket back to foreground (`pixel_v148_b2_offline.png`): accurately displayed red centered **`"No internet connection. Check your connection."`** (zero false `"Synced"`, zero misleading password error).
  4. Disabled airplane mode & re-enabled Wi-Fi (`AIRPLANE_AFTER=0`, `WIFI_RESTORED=1`).
  5. Captured `pixel_v148_b2_reconnected.png`: Wi-Fi & cellular restored, **zero silent auth retries**, **concrete UX finding:** the stale `"No internet connection. Check your connection."` banner stayed visible on the Login screen after connectivity returned (needs `ConnectivityManager.NetworkCallback` auto-clear in a future slice).
- **`ANDROID_NETWORK_RECOVERY`:** remains **`PARTIAL`** until the stale offline banner auto-clears cleanly on reconnect.

## 3. Regression Tests & Gate Summary

- **Bridge (`pytest bridge/tests/`):** `18/18` passed (`+1` new redirect test).
- **Backend (`test_notification_kind_semantics.py` + `test_p0_m1_reliability_security.py`):** `5/5` passed.
- **Preserved Gates:** `PERSISTENT_PUBLIC_ENDPOINT=PASS_LIVE` (single-Mac, NOT 24/7), `HUMAN_APPROVE_AND_RESUME=PASS_VERIFIED` (v1.43), `A3_UNFOLDED_BRANDED_LOGIN=PASS_VERIFIED` (v1.44), `WS2_FAILURE_INJECTION=PASS_VERIFIED` (v1.45), `NOTIFICATION_KIND_LIVE_PIXEL=PASS_VERIFIED` (v1.46), `PACKAGING_CHECKS=PASS` (v1.47).
- **Open Gates:** `ANDROID_NETWORK_RECOVERY=PARTIAL`, `A3_CLEAN_MAC_PKG=CLEAN_MAC_NOT_RUN`, `PK08_HOSTED_CI=PARTIAL_BLOCKED`.
