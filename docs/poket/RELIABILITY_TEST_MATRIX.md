# Poket Reliability Test Matrix

**Date:** 2026-12-22  
**Branch:** `feat/poket-android-hardening-v1` (base `cc4b9a1eaade0e78c016da529c00d958b7e79fd4`)

| # | Scenario | Method | Result | Evidence |
|---|---|---|---|---|
| 1 | Approval & denial + duplicate & simultaneous Approve/Deny race | Live `uvicorn` + concurrent threads (`FI-03`) + baseline emulator tap (`cc4b9a1`) | **PASS** | `race_codes=[200, 409]`, `dup_code=409`. Emulator tap Approve `approval_1b9211739ded` (`allow`), Deny `approval_777bb9155253` (`deny`). |
| 2 | Expiration while approval is open | Live governed Codex hook timeout (`6fdb4028`) | **PASS** | `approval_4b6511f23aac` (`c3217ec27e50607c`) returned `deny` (`Approval timed out; the request expired and the Codex request was denied`). |
| 3 | App force-stop, background, and relaunch | `pm clear` + relaunch (`602cadd7`) + stale 401 auto-recovery (`6fdb4028`) | **PASS** | Auto-cleared stale 401, ran `POST /auth/dev-bootstrap 200 OK`, restored Command Center. |
| 4 | Network loss / backend unreachable during hook | Live `SIGTERM` before hook (`FI-09`) | **PASS** | Hook returned `deny` (`Control Tower approval creation remained ambiguous`). |
| 5 | Backend restart while approval pending | Live `SIGTERM` + restart on SQLite (`FI-07`) | **PASS** | `get=200, status=PENDING_REVIEW, recovery_s=1.04`, zero silent allow. |
| 6 | Duplicate notifications / repeated hook requests | `test_agent_task_approval_bridge.py` + `FI-03` | **PASS** | Single-use decision enforced (`409` on replay). |
| 7 | Invalid auth, scope, and review fingerprints | Live `FI-01`, `FI-02`, `FI-04`, `FI-05`, `FI-08` | **PASS** | `401/401/401`, `no_fp=409`, `bad_fp=409`, `forb/trav/bad_sha=deny`, `UNCLASSIFIED_TASK_DENIED`, `dup_key/missing_event=deny`. |
| 8 | Concurrent approvals from multiple agents | Live 3-agent parallel creation (`FI-06`) | **PASS** | `count=3, unique=3`, distinct IDs persisted. |
| 9 | Existing restart/provenance/scope unit suites | `pytest` across 8 test modules | **PASS (54/54)** | All 54 passed (`23.21s`) after `DEF-001` fix (`_configuration()` private-config pass-through + explicit `legacy_mode: true` test fixtures). `UNCLASSIFIED_TASK_DENIED` stays enforced. |
| 10 | Android unit tests + Forged Dark WCAG AA | `./gradlew testDebugUnitTest assembleDebug` (`cc4b9a1`) | **PASS** | **204 / 204** passed. |
| 11 | Security regression (`SEC-01..SEC-07`) | Live hook + scope guard (`/tmp/poket_hardening/security_regression.json`) | **PASS (7/7)** | Env `AIXION_LEGACY_MODE=true`, `tool_input` spoof, malformed string `legacy_mode`, `0644` config, non-loopback HTTP, and out-of-exact-files all denied; authorized scope allowed. |
| 12 | Android 15 lifecycle (`LC-01..LC-05`) | Live `aixion_arm64_api35` (`/tmp/poket_hardening/lifecycle_tests.json`) | **PASS (5/5)** | Cold launch, background/foreground, force-stop/relaunch, landscape/portrait rotation, and network drop/restore all passed (`TOTAL_CRASHES=0`, `TOTAL_ANRS=0`). |
| 13 | 4-hour endurance soak | `scripts/run_emulator_soak.py` → `/tmp/poket_hardening/soak_4h.jsonl` | **RUNNING** | Launched for full `14400s` elapsed duration; not claimed complete until `soak_4h_summary.json` finishes. |
