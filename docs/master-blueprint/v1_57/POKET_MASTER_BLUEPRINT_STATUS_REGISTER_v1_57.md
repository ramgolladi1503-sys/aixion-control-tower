# Poket Master Blueprint Status Register — v1.57 (Append-Only)

- **Baseline:** `01a7995c7de33600a930c08417d6f79df9230959` (v1.56 `3/3` GUI proof)
- **Branch:** `feat/poket-p0-m1-remote-control-tower`

| Gate | Status | Notes |
|---|---|---|
| `V157_DEV_PKG_BUILD_AND_PROOF` | **`PACKAGE_PAYLOAD_RUNTIME_PASS` / `BROWSER_E2E_PASS`** | `PoketBridge-0.3.0-dev-unsigned.pkg` (`102,307` B, SHA-256 `c630f56aeb4d20450de45151239a8cd2533a336b825e8e8401dbf70f19bfceaa`), 24 payload files clean, isolated runtime security + 8/8 Codex browser E2E passed; `INSTALLED_PKG_PASS=NOT_TESTED`, `python_runtime_bundled: false`, `unsigned` / `unnotarized` |
| `V157_BROWSER_ONBOARDING_E2E` | **`BROWSER_E2E_PASS`** | Real browser verified `Discover → Plan (NEEDS_CONSENT) → Consent → Install (INSTALLED_UNVERIFIED) → Status → Disconnect (DISCONNECTED) → Status (NOT_INSTALLED)` on `http://127.0.0.1:56231`; zero console/page errors; `6/6` global config SHA-256 unchanged |
| `V157_CONNECT_DESKTOP_APPS_UI_AND_API_SECURITY` | **`UNIT_TESTS_PASS`** | `Connect Desktop Apps` panel wired in `bridge/poket_bridge.py` with CSPRNG `X-Poket-CSRF`, strict `Host`/`Origin`/loopback checks, `X-Frame-Options: DENY`, `CSP`, no permissive CORS; public staging returns `404` |
| `V157_BRIDGE_ONBOARDING_HTTP_API` | **`UNIT_TESTS_PASS`** | Wired `/api/onboarding/{discover,plan,status,install,uninstall}` into `bridge/poket_bridge.py`; `34/34` `bridge/tests/` passing (consent `428`, forbidden root `409`, Codex `NEEDS_VENDOR_TRUST`) |
| `V157_SELF_SERVICE_ONBOARDING_SMOKE` | **`PASS_VERIFIED`** | Live disposable smoke across `antigravity`, `claude`, `codex` (`plan→install→status→idempotent repeat→uninstall→clean remove`), `claude classic_chat_mcp=UNSUPPORTED`, `6/6` global config SHA-256 unchanged |
| `V157_SELF_SERVICE_ONBOARDING_ENGINE` | **`UNIT_TESTS_PASS`** | `bridge/desktop_onboarding.py` — plan-first, consent-gated, transactional (`0600` backup + atomic replace), idempotent, ownership-aware, Codex `NEEDS_VENDOR_TRUST` enforced, Claude `classic_chat_mcp` marked `UNSUPPORTED` |
| `V156_NATIVE_GUI_ANTIGRAVITY_DESKTOP` | **`PASS_VERIFIED`** | Preserved from `e7568a9` |
| `V156_NATIVE_GUI_CLAUDE_DESKTOP` | **`PASS_VERIFIED`** | Preserved from `ce86208` (`Code` tab only) |
| `V156_NATIVE_GUI_CODEX_DESKTOP` | **`PASS_VERIFIED`** | Preserved from `01a7995` |
| `V155_STALE_TOKEN_AUTH_AUDIT` | **`UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`** | Preserved untouched |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** | Unchanged |
| `PUBLIC_DISTRIBUTION` | **`BLOCKED`** | Requires Developer ID signing, notarization, 24/7 hosting, CI |
