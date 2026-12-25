# Poket v1.57 — Test & Security Evidence

- **Date:** 2026-12-25
- **Baseline:** `01a7995c7de33600a930c08417d6f79df9230959`
- **Isolation:** All unit/adversarial tests run against `tmp_path` and fake `HOME`; zero real user workspaces, global configs, staging DB, Pixel, or FCM touched.

## Coverage (`bridge/tests/test_desktop_onboarding.py`)

- Fresh `plan` → consent gate → `install` (`0600`) → `status` → idempotent repeat `install` → `uninstall` → idempotent repeat `uninstall` for all 3 apps (`antigravity`, `claude`, `codex`).
- Preserves unrelated user hooks on both install and uninstall.
- Refuses all 4 forbidden global config roots (`~/.codex`, `~/.gemini`, `~/.claude`, `~/Library/Application Support/Claude`) and symlink workspaces.
- Fails closed on malformed JSON and concurrent SHA-256 mismatch (`CONFLICT`).
- Rejects secret-like strings embedded inside hook commands.
- Accurately marks Claude `classic_chat_mcp` surface `UNSUPPORTED`.
- Keeps Codex in `NEEDS_VENDOR_TRUST` even if `live_verified=True` until `vendor_trust_confirmed=True`.

## Test Suite Result

- **Command:** `PYTHONPATH=. /Users/madhuram/AixionLab/.venvs/poket-b01/bin/pytest bridge/tests/test_desktop_onboarding.py bridge/tests/test_desktop_operator.py bridge/tests/test_poket_bridge.py bridge/tests/test_connectivity_ws1.py integrations/claude/test_claude_hook.py integrations/test_aixion_deadline_http.py -q`
- **Result:** **`50 passed in 21.01s`** (`EXIT_CODE=0`, zero failures).
