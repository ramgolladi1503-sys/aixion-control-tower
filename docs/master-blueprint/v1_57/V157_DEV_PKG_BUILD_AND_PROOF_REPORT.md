# Poket v1.57 — Dev macOS `.pkg` Build & Isolated Proof Report

- **Date:** 2026-12-25
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Baseline HEAD:** `eeb2a320567c71cf097b36c6f4037361ce84dc47`
- **Build Script:** `bridge/macos/build_dev_pkg.sh` (bumped `0.1.0-dev-unsigned` → `0.3.0-dev-unsigned`)

## Status Matrix

| Check | Status | Notes |
|---|---|---|
| Package Build | **`BUILD_PASS`** | `PoketBridge-0.3.0-dev-unsigned.pkg` (`102,307` bytes), `pkgbuild` exit `0` |
| Payload Inspection & Secret Scan | **`PAYLOAD_SECRET_SCAN_CLEAN`** | Expanded via `pkgutil --expand` + `gunzip`/`cpio`; 24 payload files verified |
| Extracted Payload Runtime & Security | **`PACKAGE_PAYLOAD_RUNTIME_PASS`** | `env -i` + `PYTHONPATH=/tmp/poket_v157_pkg_extract/usr/local/poket-bridge` (port `56339`), zero repo/venv imports |
| Real-Browser E2E (Packaged Runtime) | **`BROWSER_E2E_PASS`** | 8/8 steps for Codex / ChatGPT Desktop (`26.1218.51550`) on disposable workspace; zero console/page errors |
| Isolated System Installation (`sudo installer`) | **`NOT_TESTED`** | Unauthorized by scope; payload extraction used instead — **do NOT report `INSTALLED_PKG_PASS`** |
| Cleanup & Protected Config Parity | **`PASS_VERIFIED`** | Server PID `48555` stopped, temp extract/workspace dirs removed, `6/6` global config SHA-256 unchanged |
| Targeted Regression Tests | **`PASS_VERIFIED`** | `10 passed in 3.90s` (`test_desktop_onboarding.py`, `test_bridge_onboarding_api.py`) |

## Artifact Details

- **Path:** `/tmp/poket_v157_pkg_dist/PoketBridge-0.3.0-dev-unsigned.pkg`
- **Identifier:** `com.aixion.poketbridge.dev`
- **Version:** `0.3.0-dev-unsigned`
- **Size:** `102,307` bytes (`100K`)
- **SHA-256:** `c630f56aeb4d20450de45151239a8cd2533a336b825e8e8401dbf70f19bfceaa`
- **Manifest:** `/tmp/poket_v157_pkg_dist/release-manifest.json` (`built_at: 2026-12-25T09:28:55Z`)
- **Channel / Trust:** `dev-unsigned`, `signed: false`, `notarized: false`, `production_ready: false`
- **Python Runtime Note:** `python_runtime_bundled: false` (`python3 >= 3.11` required on host). The separate `bridge/macos/build_self_contained_pkg.sh` (`0.2.0-dev-unsigned-arm64`) bundles CPython `3.12.16` and has not yet been rebuilt with v1.57 modules.

### Reproducible Build

```bash
bash bridge/macos/build_dev_pkg.sh /tmp/poket_v157_pkg_dist
```

Note: macOS `pkgbuild` emitted harmless `write: Permission denied` messages during metadata inference; `pkgbuild` exited `0` and all 24 payload files extracted cleanly.

## Newly Bundled v1.57 Payload

- Top-level & `bridge/` package copy: `poket_bridge.py`, `connectivity.py`, `desktop_operator.py`, `desktop_onboarding.py`, `__init__.py`
- Desktop adapters: `integrations/antigravity/aixion_pre_tool_hook.py`, `integrations/claude/aixion_claude_hook.py`, `integrations/codex/aixion_permission_request_hook.py`, `integrations/codex/host_security.py`
- Shared helpers: `integrations/aixion_deadline_http.py`, `integrations/scope_contract_guard.py`

## Security Attack Checks (Extracted Payload Runtime, Port `56339`)

- `GET /` → `200`, contains `Connect Desktop Apps`, `X-Frame-Options: DENY`, CSRF meta tag
- Missing `X-Poket-CSRF` on POST → `403`
- Forged `Host: evil.example.com` → `403`
- Cross-origin `Origin: https://evil.example.com` → `403`
- `consent: false` on install → `428`
- Stale `expected_sha256` on install → `409`
- `claude` `classic_chat_mcp` surface → `UNSUPPORTED`
- Result: `PAYLOAD_RUNTIME_SECURITY_PASS=TRUE`

## Real-Browser E2E (Packaged Runtime)

- Browser subagent `7e7f7921-8b4e-439b-a2d9-44a92be94de3` (`visited_origins: http://127.0.0.1:56339`, `blocked_origins: none`)
- Screenshot: `final_step_8.png`
- Verified 8/8 steps for **Codex / ChatGPT Desktop (`26.1218.51550`)** on `/tmp/poket_v157_pkg_browser_ws`:
  1. `#obAppsList` rendered all 3 desktop apps
  2. Plan returned `NEEDS_CONSENT` (`vendor_trust_required: true`)
  3. Consent + Install transitioned to `NEEDS_VENDOR_TRUST` (NOT `CONNECTED_VERIFIED`)
  4. Status confirmed `NEEDS_VENDOR_TRUST`
  5. Disconnect returned `DISCONNECTED`
  6. Status confirmed `NOT_INSTALLED`
  7. Zero console errors, zero page errors

## Protected Global Config Parity (6/6 Unchanged)

| Path | SHA-256 |
|---|---|
| `~/.codex/config.toml` | `3183a98b4d6df02d4ef0bb2fafb8addc95a14f76ae1e5603a370b1b00512d231` |
| `~/.codex/hooks.json` | `3ddfbda8b5dbb686de2359c9db7669e46516f575e8557a2ea7a08a408cf05263` |
| `~/.claude/settings.json` | `aea9106a85864bd389795e546015ab3805edd6308976d06f2fbce74fc2910883` |
| `~/Library/Application Support/Claude/claude_desktop_config.json` | `6f446a7e13d2ccb75fa1faf9a1553df6e64aa09231566366e01ee42c8c8cc74f` |
| `~/.gemini/config/hooks.json` | `ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356` |
| `~/.cloudflared/config.yml` | `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621` |

## Remaining Release Blockers

- `INSTALLED_PKG_PASS=NOT_TESTED` (requires explicit authorization for `sudo installer` on a test Mac)
- `python_runtime_bundled: false` in `build_dev_pkg.sh` (self-contained v1.57 `.pkg` requires updating `build_self_contained_pkg.sh`)
- `PK08_HOSTED_CI=PARTIAL_BLOCKED`
- `PUBLIC_DISTRIBUTION=BLOCKED` (Developer ID signing, Apple notarization, 24/7 hosting, CI)
- `V155_STALE_TOKEN_AUTH_AUDIT=UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION` (preserved untouched)
