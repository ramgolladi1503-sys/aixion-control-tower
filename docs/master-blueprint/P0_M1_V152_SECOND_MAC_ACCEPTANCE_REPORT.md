# Poket P0-M1 v1.52 — Physical Second-Mac Acceptance Report

**Date (UTC):** 2026-12-24
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `34760d551e15db2c0dedd49821c546112a399a39`)
**Mac 2 Target:** `Madhuris-MacBook-Air.local` (`madhu@192.168.29.216`, `arm64`, `macOS 27.0.1 (26A434)`)
**SSH Host Key Verified:** `256 SHA256:DQIIaY0uFmQpMUQPeZGdt+4PD76zV/kN1T+Zf6Yc1Sg` (ED25519 exact match)
**Package Installed:** `PoketBridge-0.2.0-dev-unsigned-arm64.pkg` (`21 MiB`, unsigned/unnotarized dev preview)
**Package SHA-256:** `61998bdea954fc126026c584a81e38dd4b1ba09dad2ade33e1015be04aef9fd3` (`OK` on Mac 2)

## 1. Live Verification Results on Mac 2

- **Receipt & Paths (`MAC2_CLEAN_INSTALL=PASS_VERIFIED`):**
  - `pkgutil --pkg-info com.aixion.poketbridge.dev` → `version: 0.2.0`, `volume: /`, `install-time: 1798134180`.
  - `/usr/local/bin/poket-bridge` → symlink to `/usr/local/poket-bridge/bin/poket-bridge`.
  - `/usr/local/poket-bridge/VERSION` → `0.2.0-dev-unsigned-arm64`.
  - Bundled files present (`poket_bridge.py`, `connectivity.py`, `bin/poket-bridge`, `runtime/`, `integrations/`, `web/`).
  - Global configs untouched (`ABSENT`: `~/.config/aixion`, `~/.poket-staging`, `~/.codex/hooks.json`, `~/.gemini/config/hooks.json`); `NO_POKET_LAUNCHAGENTS`.
  - Gatekeeper preserved: `GATEKEEPER=assessments enabled`.
- **Self-Contained Runtime (`MAC2_NO_EXTERNAL_PYTHON=PASS_VERIFIED`):**
  - System Python stayed untouched: `SYS_PY3=Python 3.9.6`; `BREW=ABSENT`; no repo checkout on Mac 2.
  - Embedded runtime under `env -i PATH=/usr/bin:/bin:/usr/sbin:/sbin HOME=/tmp`: `/usr/local/poket-bridge/runtime/bin/python3` → **`3.12.16` (`OpenSSL 3.5.9 29 Sep 2026`)**.
  - `/usr/local/bin/poket-bridge detect` ran cleanly and truthfully reported `codex`, `agy`, and `claude` as `not_installed`.
  - Both bundled hook modules (`aixion_pre_tool_hook.py`, `aixion_permission_request_hook.py`) imported cleanly under embedded Python `-E -s`.
- **Live Staging Connectivity & Restart (`MAC2_STAGING_CONNECTIVITY=PASS_VERIFIED`):**
  - Run 1 (`PORT=55492`): **`CONNECTED` (`200`)** via `/usr/local/poket-bridge/runtime/bin/python3` against `https://staging-poket.aixionlab.com/`.
  - Run 2 / restart (`PORT=55495`): **`CONNECTED` (`200`)** via `/usr/local/poket-bridge/runtime/bin/python3`.
  - Unauthenticated `GET https://staging-poket.aixionlab.com/approvals` → **`401`**.
- **Minor Cosmetic Finding Logged:** `VERSION` file reports `0.2.0-dev-unsigned-arm64`, whereas `poket_bridge.py detect` emits `"bridge_version": "0.1.0-dev-unsigned"` (non-blocking constant mismatch).
- **Mac 1 Production Isolation:** `~/.cloudflared/config.yml` SHA-256 unchanged (`da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`), `PORT_8000_FREE`, staging `/health` `200` (`SSL=0`).

## 2. Gate Matrix

| Gate | Status | Notes |
|---|---|---|
| `SELF_CONTAINED_PKG_BUILD` | **`PASS`** | Embedded CPython `3.12.16`, `21 MiB`, `$0` cost |
| `MAC2_PACKAGE_SHA` | **`PASS`** | `61998bdea954fc126026c584a81e38dd4b1ba09dad2ade33e1015be04aef9fd3` |
| `MAC2_CLEAN_INSTALL` | **`PASS_VERIFIED`** | Receipt `0.2.0`, paths/symlink ok, Gatekeeper enabled |
| `MAC2_NO_EXTERNAL_PYTHON` | **`PASS_VERIFIED`** | Embedded `3.12.16`; system `3.9.6` & `BREW=ABSENT` |
| `MAC2_STAGING_CONNECTIVITY` | **`PASS_VERIFIED`** | 2x `CONNECTED 200`, unauth `401` |
| `MAC2_GENUINE_AGENT_APPROVAL_AND_RESUME` | **`NOT_RUN`** | `agy`/`codex` absent; awaits operator authorization |
| `MAC2_REVOCATION_AND_RESTORE` | **`NOT_RUN`** | Awaits paired Mac 2 agent identity & disposable hook |
| `A3_CLEAN_MAC_PKG` | **`PARTIAL_VERIFIED`** | Clean install/runtime/connectivity `PASS`; agent E2E pending |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** | Unchanged |
| Public Distribution | **`BLOCKED`** | Needs Developer ID signing, notarization, 24/7 host, CI |
