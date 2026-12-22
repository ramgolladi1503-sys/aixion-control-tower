# B01 Conditional Closure — Independent Review (Claude Code `2.1.221`)

**Reviewer:** Claude Code (`claude -p`, read-only, did not execute tests)  
**Branch:** `feat/poket-b01-native-codex-proof` (base reviewed `a905a3b5d4f116529e0ea33a4cef20fbb63fef7d`)  
**Verdict:** **`CONDITIONAL`** *(NOT ready to promote `docs/build-scope.json` to `B02`)*

---

## Six-Condition Closure Matrix

| # | Condition | Status | Evidence & Finding |
|---|---|---|---|
| 1 | Pre/post restart state comparison | **VERIFIED** | `approval_a42fb9eb78cf`: `pre_restart_status="BLOCKED"` → `post_restart_status="BLOCKED"`, identical `sha256:review-v1:da2ffcd0...` fingerprint, `1.03s` recovery. Zero state corruption across `SIGTERM` restart. |
| 2 | Non-legacy (`legacy_mode=false`) interactive approval & ScopeContract | **UNRESOLVED** | Approval/replay plumbing works (`approval_8a77f2c9d647`, `bad_fp=409`, `decision=200 APPROVED`, `dup=409`), **but** the `Bash` command (`touch .../c2_out_of_scope.txt`) is gated as an opaque shell-command blob rather than parsed against `ScopeContract` `exact_files`. Shell-content scope containment is **not** proven. |
| 3 | Raw PTY transcript & raw hook-event JSON | **VERIFIED** | Captured authentic `codex-cli 0.167.0` `PermissionRequest` JSON in `docs/evidence/B01/raw_hook_events_redacted.jsonl` matching PTY transcript fragment (ANSI/spinner noise noted as minor caveat). |
| 4 | Without `--dangerously-bypass-hook-trust` | **VERIFIED** | `hook_fired=false`, `marker_exists=false` (`cond4_no_trust_bypass`). Correctly fails closed for untrusted project-local hooks until interactive user trust review. |
| 5 | `codex exec` w/ `stdin=DEVNULL` | **UNRESOLVED** | `command_executed_in_jsonl=true`, `marker_exists=false`, yet `codex exec` returned `rc=0` and still printed `"Reading additional input from stdin..."`. Exit code `0` on a sandbox-blocked tool call is ambiguous for automated callers. |
| 6 | Independent reviewer execution/verdict | **VERIFIED** | Claude Code (`2.1.221`) returned **`CONDITIONAL`** — explicitly blocking promotion until items 2 & 5 are addressed or formally waived by founder scope decision. |

## Remaining Requirements Before Promoting `B01 → B02`
1. Either enforce explicit shell-command scope policy / OS sandbox containment for `Bash` tool calls under `ScopeContract`, **or** have the founder formally record that `B01` covers approval/replay plumbing while shell containment is deferred to OS sandboxing.
2. Clarify `codex exec` exit-code semantics (`rc=0` when Seatbelt rejects a command with `Operation not permitted`) before treating `codex exec` as a reliable non-interactive gate control.
