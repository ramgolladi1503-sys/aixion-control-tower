# B01 Native Codex Permission Proof — Test Report

**Date:** 2026-12-22  
**Branch:** `feat/poket-b01-native-codex-proof` (base `b281edf47f2d911f190bd925919de672ff6e8634`)  
**Codex CLI Version:** `codex-cli 0.167.0` (`hooks: stable/true`, ChatGPT auth)  
**Environment:** Isolated disposable Git repo (`/tmp/poket_b01/disposable_repo`), isolated SQLite DB (`/tmp/poket_b01/b01_live.sqlite3`), loopback-only API (`127.0.0.1:8015`), project-local `.codex/hooks.json` (global `~/.codex` untouched).

## 1. Precondition — 3-Hour Soak (Founder-Approved Early Stop)
- Original 4-hour target (`14,400s`) was shortened by explicit founder authorization to `>= 10,800s` (3 hours).
- Result: **`PASS_3H_OBSERVED`** — **`11,307.0s`** (`3.141h`), **`38 / 38` cycles PASS**, `0` failures, `0` backend drops, `0` crashes, `0` ANRs, `0` auth violations, flat `89,215 KB` (`87.1 MB`) PSS memory.
- Pushed on `feat/poket-android-hardening-v1` @ `f99e0c33dcefbc10b2e49c736adc4a1c93096b6c`.

## 2. Diagnostic Controls Executed Before Primary Test
- `codex exec -s read-only -a on-request`: sandbox blocked `touch` with `Operation not permitted` (`exit_code: 1`) without emitting `PermissionRequest`.
- Interactive PTY `-s read-only -a on-request`: booted TUI (`Running hook`), sandbox blocked `touch` with `Operation not permitted` without emitting `PermissionRequest`.
- Interactive PTY `-s workspace-write -a on-request`: **emitted real `PermissionRequest` event** (`tool_name: Bash`, `touch /tmp/poket_b01/markers/marker_pty_esc.txt`) in **13s**!

## 3. Primary Live Interactive Codex Results

| Test | Result | `approval_id` | Key Observed Evidence |
|---|---|---|---|
| **Test A — Interactive Approve** | **PASS** | `approval_562e7c32f8c2` | Real `PermissionRequest` fired (`14.11s`). `bad_fingerprint_http=409`, `decision_http=200 (APPROVED)`, `duplicate_decision_http=409`, **`b01_marker_a.txt` created (`true`)**. |
| **Test B — Interactive Deny** | **PASS** | `approval_1c7eada8e150` | Real `PermissionRequest` fired (`22.25s`). `bad_fingerprint_http=409`, `decision_http=200 (DENIED)`, `duplicate_decision_http=409`, **`b01_marker_b.txt` absent (`false`)**. |
| **Test C — Replay & Identity** | **PASS** | `approval_562e7c32f8c2` | Wrong-session / wrong-invocation / wrong-hash `/consume` returned **`HTTP 409`**. |
| **Test D — Restart Recovery** | **PASS** | `approval_2709a789150a` | Survived real `SIGTERM` + restart (`1.3s`): `GET 200`, `status_after_restart="BLOCKED"` (zero silent allow). |
