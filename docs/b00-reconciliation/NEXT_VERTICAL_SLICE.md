# Next Vertical Slice (Single Smallest Goal)

**Slice ID:** `B01-NATIVE-CODEX-PROOF`  
**Goal:** Produce one **independent, reviewer-reproducible `docs/evidence/B01/` record** proving a **real interactive `codex` CLI (`0.167.0`) shell permission prompt** (not just direct hook-subprocess stdin!) pauses through `integrations/codex/aixion_permission_request_hook.py`, gets **Approved / Denied / Replayed**, and updates (or leaves unchanged) a unique harmless marker file inside a disposable repo on an isolated SQLite DB.

*(Do **not** expand into B02 physical USB, B03 desktop companion, B04 cellular/FCM, or V3 UI integration in this slice.)*

## Prerequisites
1. Running 4-hour soak (`feat/poket-android-hardening-v1`) completes cleanly (`soak_4h_summary.json` = `PASS`) and releases the Mac's emulator/backend resources.
2. Founder explicitly reviews and authorizes starting `B01-NATIVE-CODEX-PROOF`.

## Test Plan
1. Isolated disposable repo + isolated SQLite DB on loopback (`127.0.0.1:8001`).
2. Trigger real `codex` CLI shell command requesting permission to write marker A → Approve → verify marker A exists once and session resumes.
3. Trigger real `codex` CLI shell command requesting permission to write marker B → Deny → verify marker B does **not** exist.
4. Replay the matching claim digest → verify HTTP `409` / single-use rejection.
5. Kill and restart the local API while a request is pending → verify `PENDING_REVIEW` survives and no silent allow occurs.
6. Save redacted evidence JSON (`<= 64 KiB`) under `docs/evidence/B01/`.

## Rollback
- Expire all pending approvals in the disposable SQLite DB, delete the disposable workspace `.codex/hooks.json`, and revert only the evidence PR if rejected. Zero impact on production or user global `~/.codex/config.toml`.

## Measurable Exit Criteria
- Marker A created **exactly once** on Approve; marker B **absent** on Deny.
- Replay / mismatched-hash / expired-lease / restart checks return fail-closed (`409`/`deny`).
- Zero unauthorized filesystem writes.
- Independent reviewer signs off `docs/evidence/B01/<run>.json` (`result: "pass"`, `redacted: true`).
