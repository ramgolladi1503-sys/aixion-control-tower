# Poket Release Readiness Decision

**Date:** 2026-12-22  
**Branch:** `feat/poket-android-hardening-v1`  
**Decision:** **`HOLD — HARDENED FOR EMULATOR, NOT YET RELEASED`**

## Rationale

### Verified Green
- **Forged Dark UI recovered & WCAG AA verified:** `204 / 204` Android unit tests PASS (`cc4b9a1`).
- **Live Fault Injection (`FI-01..FI-09`):** **`9 / 9` PASS** — zero unauthorized executions, zero duplicate committed decisions (`[200, 409]`, replay `409`), `1.04s` `SIGTERM` restart recovery, all malformed/tampered/unclassified/unreachable requests fail closed.
- **Live Emulator-Tap Regression (`aixion_arm64_api35`):** Approve (`allow`) and Deny (`deny`) PASS.
- **Multi-Agent Agile Workflow (`WO-AGILE-001`):** Real Codex + real Claude + real QA `pytest` + real Poket Approve/Deny completed (`10 / 10`).

### Blocking Release / Cloud Promotion
1. **`DEF-001` (P1):** Align `_configuration()` pass-through and update the 7 legacy Codex restart/schema test fixtures to explicitly specify trusted `legacy_mode: true` or a frozen Scope Contract (without weakening `UNCLASSIFIED_TASK_DENIED`).
2. **`DEF-003` (P2):** Execute the full 4-hour endurance soak with ANR/crash/memory telemetry.
3. **`DEF-004` (P2):** Complete physical Android handset acceptance (`adb reverse tcp:8000 tcp:8000` over USB; TLS/VPN required before any off-LAN access).

**No merge to `main`, deployment, or unattended autonomous execution is authorized.**
