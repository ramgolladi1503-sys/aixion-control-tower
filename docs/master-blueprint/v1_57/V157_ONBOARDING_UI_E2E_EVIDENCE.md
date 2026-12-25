# Poket v1.57 — Onboarding UI & API E2E Evidence

- **Date:** 2026-12-25
- **Classification:** **`UNIT_TESTS_PASS`** + **`ISOLATED_ONBOARDING_PASS`** *(real-browser visual automation not invoked in this checkpoint; `LIVE_USER_ONBOARDING_NOT_VERIFIED`)*

## Security Attack & Contract Tests (`bridge/tests/test_bridge_onboarding_api.py`)

- HTML UI serves `Connect Desktop Apps`, `Code tab local sessions only`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy`, no `Access-Control-Allow-Origin`, and `<meta name="poket-csrf">`.
- Missing `X-Poket-CSRF` on `install` and `uninstall` → **`403 invalid_or_missing_csrf`**.
- Invalid `X-Poket-CSRF` on `install` → **`403 invalid_or_missing_csrf`**.
- Cross-origin `Origin: https://evil.example.com` → **`403 forbidden_origin_host_or_client`**.
- Forged `Host: attacker.example.com` (DNS rebinding) → **`403 forbidden_host_or_client`**.
- Missing consent (`consent: false`) even with valid CSRF → **`428 NEEDS_CONSENT`**.
- Codex install → **`NEEDS_VENDOR_TRUST`** (stays `NEEDS_VENDOR_TRUST` even when `live_verified=True` without trust review).
- Uninstall with valid CSRF removes Poket file cleanly (`DISCONNECTED`).
- Forbidden global config root (`~/.gemini`) → **`409 CONFLICT`**.

## Full Offline Suite Result

- **Command:** `PYTHONPATH=. /Users/madhuram/AixionLab/.venvs/poket-b01/bin/pytest bridge/tests/ integrations/claude/test_claude_hook.py integrations/test_aixion_deadline_http.py -q`
- **Result:** **`51 passed in 23.00s`** (`EXIT_CODE=0`, zero failures).
