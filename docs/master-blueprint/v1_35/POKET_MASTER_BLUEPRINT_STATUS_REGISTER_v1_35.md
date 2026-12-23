# Poket Master Blueprint Status Register — v1.35 (Append-Only)

**Date (UTC):** 2026-12-23
**Branch:** `feat/poket-a3-stage2-integration-v1`
**Prior Register:** `docs/master-blueprint/v1_34/POKET_MASTER_BLUEPRINT_STATUS_REGISTER_v1_34.md`

## CURRENT AUTHORITY (v1.35)

- **Login Connectivity Root Cause & Fix:** **`PASS`** (baked-in ephemeral `ngrok-free.dev` returned `HTTP 404` because staging was stopped after teardown; DNS/TLS healthy). Verified live pure-cellular (`wifi_on=0`, zero `adb reverse`) login (`401` invalid pw → `200` login → `200` `/auth/me` → `200` `/projects` → `200` `/notifications/devices` → `200` `/approvals` → `204` logout → `200` re-login).
- **Login Branding Polish:** **`PASS`** (replaced `3+1` wrapped chips with single centered line `"Approve on the go · Manage agents · Track activity"`; **`221/221`** unit tests passed; APK `6364d6bb...`).
- **Overall A3:** **`IN_PROGRESS`** (Bridge-installed Codex `0.180.0` `.codex/hooks.json` check, unfolded branded login capture, and clean-Mac `.pkg` test remain open).
- **Preserved Gates:** A1 `PASS_VERIFIED` (v1.31), A2 `PASS_VERIFIED` (v1.29), PK-08 Hosted PR CI `PARTIAL_BLOCKED`.
