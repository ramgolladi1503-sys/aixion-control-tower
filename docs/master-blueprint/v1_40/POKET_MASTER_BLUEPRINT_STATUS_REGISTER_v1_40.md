# Poket Master Blueprint Status Register — v1.40 (Append-Only)

**Date (UTC):** 2026-12-23
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `2c9b2a3d242872d0036108ff844798cf5cc669f9`)

## CURRENT AUTHORITY (v1.40)

- **Dedicated Nonproduction Staging Endpoint (Option A):** **`LIVE` (`$0`, single-Mac dev, NOT 24/7)**
  - URL: `https://staging-poket.aixionlab.com/` (`poket-staging` / `36892121-f43a-4047-9f6a-8e3217cb85b8` → `127.0.0.1:18088`).
  - Runbook: `docs/p0-m1/PERSISTENT_STAGING_CONNECTIVITY_RUNBOOK.md`.
  - Report: `docs/master-blueprint/P0_M1_WS1_V140_LIVE_CONNECTIVITY_REPORT.md`.
  - Live proof: `HTTP 200`, `SSL_VERIFY=0`, `/approvals` & `/projects` `401`, backend & tunnel LaunchAgent restarts both recovered to `200`, live `poket_bridge.py /api/status?probe=1` → `CONNECTED`.
- **Production Isolation:** `~/.cloudflared/config.yml` SHA-256 unchanged (`da03e539...`), `PORT_8000_FREE`, `aixioncontroltower.aixionlab.com` untouched.
- **Open Gates (NOT relabeled as passed):** `PERSISTENT_PUBLIC_ENDPOINT: PARTIAL_LIVE` (Pixel cellular cutover pending), `A3_UNFOLDED_BRANDED_LOGIN: NOT_RUN`, `A3_CLEAN_MAC_PKG: CLEAN_MAC_NOT_RUN`, `PK08_HOSTED_CI: PARTIAL_BLOCKED`.
