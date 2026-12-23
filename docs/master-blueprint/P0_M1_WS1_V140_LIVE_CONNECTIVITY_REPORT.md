# Poket P0-M1 WS-1 — Live Persistent Staging Connectivity Report (v1.40)

**Date (UTC):** 2026-12-23
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `2c9b2a3d242872d0036108ff844798cf5cc669f9`)
**Staging Endpoint:** `https://staging-poket.aixionlab.com/` (tunnel `poket-staging` / `36892121-f43a-4047-9f6a-8e3217cb85b8` → `http://127.0.0.1:18088`)
**Cost:** `$0` (existing domain `aixionlab.com` + Cloudflare free-tier tunnel)
**Availability:** Single-Mac development staging (**NOT 24/7** when host Mac sleeps/powers off).

## 1. Live Infrastructure Verification

- Dedicated staging tunnel `poket-staging` created with credentials stored at `~/.cloudflared/poket-staging/credentials.json` (`0600`).
- Separate config `~/.cloudflared/poket-staging/config.yml` (`0600`) validated with `cloudflared tunnel ingress validate` (`OK`); catch-all `http_status:404`.
- DNS CNAME `staging-poket.aixionlab.com` verified routed to `tunnelID=36892121-f43a-4047-9f6a-8e3217cb85b8`. *(Initial `route dns` defaulted to prod tunnel ID from `~/.cloudflared/config.yml`; caught immediately and re-routed with `--config` to `36892121...`.)*
- Two linted LaunchAgents loaded (`com.aixion.poket-staging-backend`, `com.aixion.poket-staging-cloudflared`).
- Public HTTPS health: `{"status":"ok","service":"aixion-control-tower"}` (`HTTP 200`, `SSL_VERIFY=0`).
- TLS cert: `CN=aixionlab.com`, issuer `Let's Encrypt / YE2`, valid `Dec 22 2026 – Mar 22 2027`.
- Unauthenticated protection: `GET /approvals` → `401`, `GET /projects` → `401`.
- Independent restarts:
  - Backend restart (`launchctl kickstart -k`): `AFTER_BACKEND_RESTART_HTTPS=200`.
  - Tunnel restart (`launchctl kickstart -k`): `AFTER_TUNNEL_RESTART_HTTPS=200`.
- Production untouched: `~/.cloudflared/config.yml` SHA-256 `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`, `PORT_8000_FREE`, `aixioncontroltower.aixionlab.com` returns `530` (unchanged).

## 2. Bridge Integration & Fixes

- Wired `bridge/connectivity.py` (`validate_endpoint_url` + `BridgeConnectivitySupervisor`) into `bridge/poket_bridge.py` (`create_server()` and `/api/status`, with optional `?probe=1`).
- Fixed two real-world macOS/Cloudflare defects found by live probing:
  1. `_default_ssl_context()` now loads `/etc/ssl/cert.pem` on macOS Python.org builds (strict verification preserved, never `CERT_NONE`).
  2. Added `User-Agent: PoketBridge/0.1` header so Cloudflare edge does not reject default `Python-urllib` with HTTP `403`.
- Verified live `poket_bridge.py` `/api/status?probe=1` against `https://staging-poket.aixionlab.com/`: `state="CONNECTED"`, `last_status_code=200`, `last_error=null`.

## 3. Gate Matrix

| Gate | Status | Notes |
|---|---|---|
| Dedicated tunnel + DNS + LaunchAgents (`$0`) | `PASS` | `poket-staging` (`36892121...`) → `127.0.0.1:18088` |
| Public HTTPS health + valid TLS + `401` unauth | `PASS` | `HTTP 200`, `SSL_VERIFY=0`, `/approvals` & `/projects` `401` |
| Independent backend & tunnel restart recovery | `PASS` | Both returned `HTTP 200` automatically |
| Bridge `serve`/`/api/status` live `CONNECTED` | `PASS` | Strict TLS + `User-Agent: PoketBridge/0.1` |
| Production isolation (`config.yml`, port `8000`) | `PASS` | SHA-256 unchanged (`da03e539...`), `PORT_8000_FREE` |
| Pixel cellular live proof on `staging-poket.aixionlab.com` | `NOT_RUN` | Pending fresh staging-configured APK install & owner ready |
| Installed-Bridge live agent approve/resume on new URL | `NOT_RUN` | Human-dependent; awaiting owner `READY` |
| `PERSISTENT_PUBLIC_ENDPOINT` | `PARTIAL_LIVE` | DNS, tunnel, LaunchAgents, TLS, and live Bridge `PASS`; Pixel cellular cutover pending |
| `A3_UNFOLDED_BRANDED_LOGIN` | `NOT_RUN` | Pixel remained folded |
| `A3_CLEAN_MAC_PKG` | `CLEAN_MAC_NOT_RUN` | No separate clean Mac/VM |
| `PK08_HOSTED_CI` | `PARTIAL_BLOCKED` | Unchanged, out of scope |
