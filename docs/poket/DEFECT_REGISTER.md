# Poket Defect Register

| ID | Severity | Area | Summary | Evidence / Root Cause | Status |
|---|---|---|---|---|---|
| `DEF-001` | **P1 (Test/Config Compatibility)** | Codex hook restart & schema tests | 7 tests fail with `UNCLASSIFIED_TASK_DENIED`: 5 in `backend/tests/test_sqlite_codex_permission_restart.py` and 2 in `integrations/codex/test_codex_permission_request_schema.py`. | `_configuration()` in `integrations/codex/aixion_permission_request_hook.py` drops custom keys (`legacy_mode`, `scope_governed`, `scope_contract_path`, `scope_contract_sha256`), and legacy test fixtures predate fail-closed `UNCLASSIFIED_TASK_DENIED` hardening. **Security behavior is correctly fail-closed.** | **OPEN** |
| `DEF-002` | **P2** | Claude Code reviewer adapter | `integrations/claude/review_diff.py` sends diff-only text without surrounding unchanged file lines. | Caused false-positive `CRITICAL` finding on `_TASKS` reset in `WO-AGILE-001` (`setup_function()` existed at `tests/test_app.py:6`). | **OPEN** |
| `DEF-003` | **P2** | Soak validation | Full 4-hour emulator/backend endurance soak has not yet been executed. | Requires dedicated 4-hour run window. | **OPEN** |
| `DEF-004` | **P2** | Physical device | No physical Android handset attached (`adb devices -l` empty). | `PHYSICAL_DEVICE_PENDING`. | **OPEN** |
