# Poket Release Readiness Decision

**Date:** 2026-12-22  
**Branch:** `feat/poket-android-hardening-v1`  
**Decision:** **`HOLD — HARDENED FOR EMULATOR, NOT YET RELEASED`**

## Rationale

### Verified Green
- **Forged Dark UI recovered & WCAG AA verified:** `204 / 204` Android unit tests PASS (`cc4b9a1`).
- **`DEF-001` CLOSED (54 / 54 PASS):** All 8 restart/provenance/scope/schema suites pass (`23.21s`) without weakening `UNCLASSIFIED_TASK_DENIED`.
- **`DEF-002` CLOSED (APPROVED):** Claude Code full-context retest returned `APPROVED` (`44.77s`, `scope_compliant=true`), eliminating the diff-only false positive.
- **Live Fault Injection (`FI-01..FI-09`):** **`9 / 9` PASS** — zero unauthorized executions, zero duplicate committed decisions (`[200, 409]`, replay `409`), `1.04s` `SIGTERM` restart recovery.
- **Live Emulator-Tap Regression (`aixion_arm64_api35`):** Approve (`allow`) and Deny (`deny`) PASS.

### Remaining Items Keeping Decision at `HOLD`
1. **`DEF-003` (P2):** Execute the full 4-hour endurance soak with ANR/crash/memory telemetry.
2. **`DEF-004` (P2):** Complete physical Android handset acceptance (`adb reverse tcp:8000 tcp:8000` over USB; TLS/VPN required before any off-LAN access).

**No merge to `main`, deployment, or unattended autonomous execution is authorized.**
