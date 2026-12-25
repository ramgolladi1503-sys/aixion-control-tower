# Poket v1.57 — Onboarding UI & API E2E Evidence

- **Date:** 2026-12-25
- **Classification:** **`UNIT_TESTS_PASS`** + **`ISOLATED_ONBOARDING_PASS`** + **`BROWSER_E2E_PASS`** (`http://127.0.0.1:56231`, zero console/page errors; `LIVE_USER_ONBOARDING_NOT_VERIFIED` preserved for real user workspaces)

## Real-Browser E2E Smoke (2026-12-25)

1. `#obAppsList` rendered all 3 apps: `Google Antigravity Desktop` (`2.42.0`, `.agents/hooks.json`), `Codex / ChatGPT Desktop` (`26.1218.51550`, `.codex/hooks.json`, `Vendor hook trust required`), `Claude Desktop (Code tab local sessions)` (`20.3155.1`, `.claude/settings.json`).
2. Entered `/tmp/poket_v157_browser_smoke_ws` → clicked **Preview Changes** → `#obPreview` displayed `NEEDS_CONSENT` with `pre_sha256: null` and rollback guarantee.
3. Checked `#obConsentCheck` → `#obInstallBtn` enabled → clicked **Connect & Install Hook** → `Installed — State: INSTALLED_UNVERIFIED`.
4. Clicked **Check Status** → `Status: INSTALLED_UNVERIFIED`.
5. Clicked **Disconnect** & accepted confirm dialog → `Disconnected — State: DISCONNECTED`.
6. Clicked **Check Status** → `Status: NOT_INSTALLED`.
7. Verified `.agents/hooks.json` absent on disk; server stopped; temp dir removed; `6/6` global config SHA-256 unchanged.
8. Zero console errors or uncaught page errors.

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
