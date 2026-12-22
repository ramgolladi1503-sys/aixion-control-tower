# B01 Acceptance Decision

**Date:** 2026-12-22  
**Branch:** `feat/poket-b01-native-codex-proof`  
**Recommendation:** **`CONDITIONAL` (per independent Claude Code review in `INDEPENDENT_REVIEW.md` — do NOT promote `docs/build-scope.json` to `B02` until conditions 1–6 are resolved)**

## Summary
- **Precondition:** 3-hour soak **`PASS_3H_OBSERVED`** (`11,307.0s`, `38/38`, `0` crashes/ANRs/failures). Original 4h target explicitly noted as shortened by founder authorization.
- **Primary Proof:** Real interactive **`codex-cli 0.167.0`** PTY session triggered genuine `PermissionRequest` hooks through `integrations/codex/aixion_permission_request_hook.py`:
  - **Test A (Approve):** `approval_562e7c32f8c2` → `b01_marker_a.txt` created (**`true`**) in `14.11s`.
  - **Test B (Deny):** `approval_1c7eada8e150` → `b01_marker_b.txt` absent (**`false`**) in `22.25s`.
  - **Test C (Replay / Wrong Fingerprint / Duplicate):** All **`409`**.
  - **Test D (Restart):** `approval_2709a789150a` survived `SIGTERM` + restart (`1.3s`, `status="BLOCKED"`).

**Stopped after B01. No merge to `main`, no deployment, no Android UI change, no `B02` started.**
