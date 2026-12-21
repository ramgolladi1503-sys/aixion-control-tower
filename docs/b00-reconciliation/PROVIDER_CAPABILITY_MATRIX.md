# Provider Capability Matrix (B00 Reconciliation)

> Distinguishes **installed hook / CLI** from **live verified connection**.

| Capability | Codex CLI | Antigravity (`agy`) | Claude Code CLI |
|---|---|---|---|
| **Installed Path & Version** | `/usr/local/bin/codex` (`codex-cli 0.167.0`) | `/Users/madhuram/.local/bin/agy` (`1.5.30`) | `/Users/madhuram/.local/bin/claude` (`2.1.221`) |
| **Auth / Enrollment** | ChatGPT login (`VERIFIED`) | Local session (`IMPLEMENTED_UNPROVEN`) | `claude.ai` Pro OAuth (`VERIFIED` after re-login) |
| **Agent / Session Identification** | `codex:v1:session:...` + `codex:v1:...` invocation ID (`VERIFIED` in hook + tests) | `agent_id` + `project_id` + heartbeat lease (`PARTIAL` — unit tests only) | No Control Tower agent enrollment adapter yet (`NOT IMPLEMENTED`) |
| **Approval & Denial** | `PermissionRequest` hook (`VERIFIED_LIVE` w/ Android 15 emulator tap `allow` & `deny`; interactive TUI separate) | `PreToolUse` hook (`auto_approve` / `deny`, `VERIFIED_TEST` only) | Read-only diff reviewer (`integrations/claude/review_diff.py`, `VERIFIED_LIVE` `APPROVED` w/ context); **no `PermissionRequest` approval hook wired yet** |
| **Denial Feedback (`PG-11`)** | Returns `"Control Tower decision: DENIED"` (`VERIFIED`); free-text founder reason propagation (`PG-11`) **OPEN** | Fail-closed `deny` message (`VERIFIED_TEST`) | `NOT IMPLEMENTED` |
| **New Instructions / Steering** | `NOT IMPLEMENTED` (App Server separate/unverified) | `NOT IMPLEMENTED` | `NOT IMPLEMENTED` |
| **Execution Result Observation** | `codex exec` exit code + JSONL log + `git diff` SHA-256 (`VERIFIED_LIVE` on `WO-AGILE-001`) | `UNVERIFIED` | `review_diff.py` JSON verdict + SHA-256 (`VERIFIED_LIVE`) |
| **Restart / Reconnect Behavior** | `FI-07` (`1.04s` `SIGTERM` recovery), `54/54` restart/schema/provenance tests (`VERIFIED`) | `test_sqlite_antigravity_restart.py` exists (`PARTIAL` — not live-verified here) | Re-runnable stateless CLI (`--strict-mcp-config --settings '{"hooks":{}}' --tools ""`) |
| **Known Limitations** | Interactive TUI keystroke pause/resume unproven in this session; `DEF-001` resolved cleanly | No live CLI pause/resume run against `agy 1.5.30` | OAuth session can expire (`rc=1`, fails closed cleanly); read-only review only |
