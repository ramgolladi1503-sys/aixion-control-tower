# Poket Emulator Soak Report

**Status:** **NOT RUN (4-Hour Endurance Window Pending)**

> Per truthfulness rules, this report does **not** claim 4-hour soak completion.

## Completed Shorter Verification Evidence
- **Live Fault Injection (`FI-01..FI-09`):** `9 / 9 PASS` (`0` unauthorized executions, `0` duplicate committed decisions, `1.04s` backend `SIGTERM` restart recovery).
- **Android Unit Tests (`testDebugUnitTest`):** `204 / 204 PASS`.
- **Live Emulator-Tap Regression (`aixion_arm64_api35`):** Approve (`approval_1b9211739ded`, `allow`) & Deny (`approval_777bb9155253`, `deny`) both **PASS**.

## Required Next Step for Full 4-Hour Soak
Run a dedicated 4-hour loop exercising `scripts/run_poket_fault_injection.py` + emulator UI rotations/restarts + memory/ANR monitoring (`adb shell dumpsys meminfo com.aixion.controltower.debug`, `adb logcat -d | grep -i ANR`) and record full elapsed duration, total requests, timeouts, crashes, ANRs, and recovery times.
