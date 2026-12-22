# B01 Independent Review (Claude Code `2.1.221`)

**Reviewer:** Claude Code (`claude -p`, read-only, did not execute original B01 tests)  
**Reviewed Commit:** `52d4d40e78c4067c6ad2f4a7149146921cc957e6` (`feat/poket-b01-native-codex-proof`)  
**Raw Evidence Reviewed:** `/tmp/poket_b01/b01_live_proof.json`, `/tmp/poket_b01/pty_esc_result.json`, `/tmp/poket_b01/codex_exec_control.json`, live disk check (`b01_marker_a.txt` exists=`true`, `b01_marker_b.txt` exists=`false`).  
**Verdict:** **`CONDITIONAL`**

---

## 1. Genuine Interactive Pause / Approval / Denial / Continuation
- Test A and B carry real session/invocation binding (`source_session_id`, `source_invocation_id`, distinct `approval_id`s, distinct `review_fingerprint`s) and plausible elapsed times (`14.11s` / `22.25s`) consistent with a human/agent pause-and-decide loop rather than an instant scripted call.
- **Weakness:** For `test_a`/`test_b`, the only evidence is self-reported booleans (`hook_fired`, `sent_cr`, `decision_status`) inside the harness's own JSON — no raw PTY transcript or raw hook payload is attached, unlike `pty_esc_result.json`, which does include a raw `hook_event_sample`.
- `bad_fingerprint_http: 409` and `decision_http: 200` for both cases corroborate real fingerprint-binding behavior.

## 2. Markers, Replay Protection, Restart Recovery
- Disk check corroborates both interactive cases exactly: `b01_marker_a.txt` exists (approve), `b01_marker_b.txt` absent (deny).
- Duplicate-decision (`409`) and replay-consume (`409`) protections both verified.
- **`test_d_restart` open issue:** Uses a third `approval_id` (`approval_2709a789150a`) with no recorded pre-restart state. Post-restart returned `status_after_restart: "BLOCKED"` instead of `"PENDING_REVIEW"`. Artifact alone cannot distinguish intentional fail-closed vs. state-transition defect — needs pre-restart state and root-cause explanation.

## 3. `legacy_mode: true` — Unverified Requirements
- Running with `legacy_mode=true` verifies approve/deny/marker mechanics but does **not** exercise ScopeContract pinning, 6-field hook verification, lease-expiry checks, or immutable `AgentTask` binding in the live interactive PTY run.

## 4. `--dangerously-bypass-hook-trust`
- Disables Codex's hook-trust verification before execution. Contained to disposable sandbox `/private/tmp/poket_b01/disposable_repo`, so blast radius was bounded, but hook-trust enforcement cannot be claimed verified from this run.
- `codex_exec_control.json` showed `stderr: "Reading additional input from stdin..."`, so verify command delivery cleanly before treating it as a conclusive negative control.

## 5. Exact Conditions Before Promoting `B01 → B02`
1. Explain and resolve `status_after_restart: "BLOCKED"` vs expected `"PENDING_REVIEW"` with pre-restart state captured.
2. Re-run (or document non-impact) with `legacy_mode=false` to confirm ScopeContract pinning, 6-field hook verification, and immutable `AgentTask` binding.
3. Re-run without `--dangerously-bypass-hook-trust`, or explicitly scope the PASS claim to exclude hook-trust verification.
4. Confirm command delivery in `codex_exec_control.json` (resolve stdin ambiguity).
5. Attach raw PTY transcript / raw hook payload for `test_a`/`test_b` (matching `pty_esc_result.json`).
6. Have the independent reviewer execute (not just inspect) restart and non-legacy cases before opening B02.
