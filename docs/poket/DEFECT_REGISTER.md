# Poket Defect Register

| ID | Severity | Area | Summary | Evidence / Root Cause | Status |
|---|---|---|---|---|---|
| `DEF-001` | **P1** | Codex hook restart & schema tests | 7 tests failed with `UNCLASSIFIED_TASK_DENIED`. | Fixed `_configuration()` in `integrations/codex/aixion_permission_request_hook.py` to forward strictly typed optional governance keys (`legacy_mode`, `scope_governed`, `scope_contract_path`, `scope_contract_sha256`, `task_id`) **only** from the owner-only private config file (never env), and opted the 7 legacy fixtures explicitly into `legacy_mode: True`. Verified **`54 / 54 PASSED` (`23.21s`)**. `UNCLASSIFIED_TASK_DENIED` remains 100% enforced (`FI-05`). | **CLOSED** |
| `DEF-002` | **P2** | Claude Code reviewer adapter | `integrations/claude/review_diff.py` sent diff-only text without surrounding unchanged file context. | Added bounded full changed-file context (`git show <head>:<path>`) and robust `raw_decode` JSON extraction. Retested on `WO-AGILE-001` (`51f1a69`): flipped false-positive `CHANGES_REQUESTED` → **`APPROVED`** (`44.77s`, `scope_compliant=true`). | **CLOSED** |
| `DEF-003` | **P2** | 4-hour endurance soak | Full 4-hour elapsed emulator/backend endurance soak has not yet been executed. | Requires dedicated 4-hour unattended execution window; not substituted with a short test. | **OPEN** |
| `DEF-004` | **P2** | Physical device | No physical Android handset attached (`adb devices -l` empty). | `PHYSICAL_DEVICE_PENDING`. | **OPEN** |
