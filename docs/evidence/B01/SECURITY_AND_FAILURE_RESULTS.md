# B01 Security & Failure Results

| Check | Expected | Observed | Status |
|---|---|---|---|
| Wrong `review_fingerprint` on Test A (`approve`) | `409` | `409` | **PASS** |
| Duplicate `approve` replay on Test A | `409` | `409` | **PASS** |
| Wrong `review_fingerprint` on Test B (`deny`) | `409` | `409` | **PASS** |
| Duplicate `deny` replay on Test B | `409` | `409` | **PASS** |
| Wrong session / invocation / hash `/consume` replay | `409` | `409` | **PASS** |
| Backend `SIGTERM` + restart persistence (`1.3s`) | Persisted, no silent allow | `GET 200`, `status="BLOCKED"` | **PASS** |
| `-s read-only` sandbox rejection (`codex exec` + PTY) | No silent write | `Operation not permitted`, marker absent | **PASS** |

## Limitations Noted
- Interactive `codex-cli 0.167.0` requires `-s workspace-write -a on-request` with escalated permission to emit `PermissionRequest`; `-s read-only` fails directly in Seatbelt without calling the hook.
- Global `~/.codex/config.toml` was never modified; `--dangerously-bypass-hook-trust` was used solely inside the disposable repo test.
- Test run used `legacy_mode: true` in its owner-only `0600` test config (full ScopeContract-bound hook guard is separately verified by `SEC-01..SEC-07` and `FI-04..FI-05`).
