# Poket New Chat Continuity Handoff — v1.35 (Append-Only)

## CURRENT AUTHORITY (v1.35)

- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private)
- **Branch:** `feat/poket-a3-stage2-integration-v1` (`/Users/madhuram/AixionLab/poket-a3-stage2-wt`)
- **Verified in v1.35:** Connectivity root cause proven (`HTTP 404` when staging stopped) + live pure-cellular login/invalid-pw/`GET /auth/me`/logout/re-login **PASS** + single-line login polish (**`221/221`** tests, APK `6364d6bb...`).
- **Still Open Before Overall A3 PASS:**
  1. Investigate Codex `0.180.0` Bridge-installed `.codex/hooks.json` (`matcher: "*"` vs omitting `matcher`).
  2. Capture unfolded branded login screenshot.
  3. Optional clean separate-Mac `.pkg` install test & merge decision into `feat/poket-delivery-slice-v1`.
  4. Note: ephemeral staging tunnel is stopped on closeout (so the debug APK will show `"Unable to connect to Poket. Try again."` until a staging or production backend is running).
