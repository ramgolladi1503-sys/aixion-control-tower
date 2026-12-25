# Poket v1.57 — Release Gates & Blockers

- **Date:** 2026-12-25

| Gate | Status | Notes |
|---|---|---|
| `V157_DEV_PKG_BUILD_AND_PROOF` | **`PACKAGE_PAYLOAD_RUNTIME_PASS` / `BROWSER_E2E_PASS`** | `PoketBridge-0.3.0-dev-unsigned.pkg` (`102,307` B, SHA-256 `c630f56a...fceaa`), payload secret-scan clean, isolated runtime security checks + 8/8 real-browser E2E passed (`python_runtime_bundled: false`; `INSTALLED_PKG_PASS=NOT_TESTED`) |
| `V157_BROWSER_ONBOARDING_E2E` | **`BROWSER_E2E_PASS`** | All 9 real-browser steps passed on `http://127.0.0.1:56231` (zero console/page errors, clean uninstall, `6/6` global config SHA-256 unchanged) |
| `V157_CONNECT_DESKTOP_APPS_UI_AND_API_SECURITY` | **`UNIT_TESTS_PASS`** | Local Bridge UI panel + CSRF (`X-Poket-CSRF`), `Host`, `Origin`, loopback, `CSP`, `X-Frame-Options: DENY` hardening; public staging `/api/onboarding/*` verified `404` |
| `V157_LIVE_USER_ONBOARDING` | **`LIVE_USER_ONBOARDING_NOT_VERIFIED`** | Requires separate bounded live real-browser onboarding smoke |
| `V157_SELF_SERVICE_ONBOARDING_ENGINE` | **`UNIT_TESTS_PASS`** | `bridge/desktop_onboarding.py` + adversarial tests (`tmp_path` only; zero real installs) |
| `V156_NATIVE_GUI_3_OF_3` | **`PASS_VERIFIED`** | Preserved from `01a7995` (Antigravity `2.42.0`, Claude `Code` tab `20.3155.1`, Codex `26.1218.51550`) |
| `V155_STALE_TOKEN_AUTH_AUDIT` | **`UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`** | Preserved untouched |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** | Unchanged |
| `PUBLIC_DISTRIBUTION` | **`BLOCKED`** | Requires Developer ID signing, notarization, 24/7 hosting, CI |
