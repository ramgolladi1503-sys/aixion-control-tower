# Poket v1.56 — Implementation & Test Evidence

- **Date:** 2026-12-25
- **Baseline:** `e7568a9c9ac1da561acd305b46b9be7dbe038d9b`
- **Authorization Scope Executed:** Local code changes, isolated unit/contract tests, documentation, secret scan, commit & push. Zero live pushes, zero Pixel actions, zero KBA/global config edits, zero staging/production changes.

## Changed Code Files

1. `integrations/aixion_deadline_http.py`
   - Added `DEFAULT_USER_AGENT = "PoketBridge/0.2"`.
   - Emits `User-Agent: PoketBridge/0.2` when caller omits `User-Agent` (case-insensitive check), preserving any caller-supplied `User-Agent`.
   - Eliminates the Cloudflare WAF `HTTP 403 error code: 1010` block discovered during Phase 1.
2. `integrations/test_aixion_deadline_http.py`
   - Added `test_default_user_agent_header_is_sent` and `test_explicit_user_agent_header_is_preserved`.
3. `bridge/poket_bridge.py`
   - Hardened `_reject_global_config_workspace()` to reject `~/.claude` and `~/Library/Application Support/Claude` in addition to `~/.codex` and `~/.gemini`.
4. `bridge/desktop_operator.py` *(new)*
   - Implements explicit, fail-closed modes: `discover`, `prepare`, `exercise`, `verify`, `cleanup`, `report`.
   - Enforces forward-only state machine, `max_attempts=1`, no auto-retry after `AMBIGUOUS_TIMEOUT`, no implicit escalation to `exercise` without `--live-authorized=<app>`, and global config SHA-256 parity checks.
5. `bridge/tests/test_desktop_operator.py` *(new)*
   - 6 isolated unit/contract tests covering `discover`, global config rejection, explicit authorization guard, `AMBIGUOUS_TIMEOUT` no-retry, selective `cleanup` + global hash parity, and CLI exit code `2` refusal.

## Test Results

- `PYTHONPATH=. /Users/madhuram/AixionLab/.venvs/poket-b01/bin/pytest integrations/test_aixion_deadline_http.py bridge/tests/test_desktop_operator.py bridge/tests/test_poket_bridge.py bridge/tests/test_connectivity_ws1.py -q` → **`35 passed in 17.78s`**.
- `PYTHONPATH=. python3 bridge/desktop_operator.py discover` → succeeded read-only (reported `Antigravity.app 2.42.0`, `ChatGPT.app 26.1218.51550`, `Codex.app` absent, `Claude.app` metadata, global config SHA-256 hashes).

## Remaining Blockers / Unverified Items

- **Codex / ChatGPT Desktop (`26.1218.51550`):** `RESEARCH_ONLY` — no live attach or hook probe authorized yet.
- **Claude Desktop (`19.28495.1`):** `RESEARCH_ONLY` — no Poket Claude approval hook adapter authored yet.
- **Antigravity Desktop without wrapper:** Code fix (`DEFAULT_USER_AGENT`) is unit-tested locally; live re-verification against Cloudflare HTTPS without wrapper awaits separate authorization if desired.
- **v1.55 stale-token authorization audit:** Preserved as `UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`.
- **Hosted CI (`PK08_HOSTED_CI`):** `PARTIAL_BLOCKED`.
- **Public Distribution:** `BLOCKED` (Developer ID signing, notarization, 24/7 hosting, CI).
