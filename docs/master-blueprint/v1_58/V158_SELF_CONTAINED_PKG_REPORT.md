# Poket v1.58 — Self-Contained macOS Distribution Candidate Report

- **Date:** 2026-12-25
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Baseline Commit:** `7b45fee27d686a0b2bd214eb21359faf53541f4e`
- **Builder:** `bridge/macos/build_self_contained_pkg.sh` (distinct from `build_dev_pkg.sh`)

## Acceptance Gates

| Gate | Status | Notes |
|---|---|---|
| `V158_SELF_CONTAINED_BUILD` | **`PASS`** | `PoketBridge-0.3.0-dev-unsigned-arm64.pkg` (`18,281,764` B), pinned CPython `3.12.16` (`arm64`), zero non-system dylibs |
| `V158_PAYLOAD_RUNTIME_ISOLATION` | **`PASS`** | `env -i PATH=/usr/bin:/bin` + `-I -s`; `sys.executable`, `sys.prefix`, `poket_bridge`, `desktop_onboarding` all inside extracted payload; `EXTERNAL_IMPORTS=0` |
| `V158_PACKAGED_BROWSER_E2E` | **`PASS`** | 9/9 real-browser steps on `http://127.0.0.1:56891` (Codex `26.1218.51550`), zero console/page errors, clean uninstall |
| `V158_SECURITY_REGRESSION` | **`PASS`** | 12/12 HTTP security checks passed on packaged runtime + `PAYLOAD_SECRET_SCAN_CLEAN=TRUE` + `34 passed in 8.39s` + `6/6` global config parity |
| `V158_INSTALLED_PKG` | **`NOT_TESTED`** | Unauthorized by scope (`sudo installer` not run; payload extraction only — **do NOT equate with macOS Installer execution**) |
| `V158_SIGNED_NOTARIZED` | **`BLOCKED`** | `0 valid identities found` in codesigning keychain; unsigned & unnotarized |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** | Unchanged |
| `PUBLIC_DISTRIBUTION` | **`BLOCKED`** | Requires Developer ID signing, notarization, 24/7 hosting, CI |

## Artifact Details

- **Path:** `/tmp/poket_v158_bridge_dist/PoketBridge-0.3.0-dev-unsigned-arm64.pkg`
- **SHA-256:** `147d0886f6c4ceb8c2c9f3ea8de90e5da6eb042603d4ab01107d1fb609517052`
- **Size:** `18,281,764` bytes (`17.4 MiB`)
- **Manifest:** `/tmp/poket_v158_bridge_dist/release-manifest.json`
- **Identifier / Version:** `com.aixion.poketbridge.dev` / `0.3.0-dev-unsigned-arm64`
- **Architecture:** `arm64` only (`x86_64` and `universal2` unsupported / untested)
- **Signing / Notarization:** `signed: false`, `notarized: false`, `production_ready: false`

## Embedded Runtime & Provenance

- **Runtime:** CPython `3.12.16` (`arm64` / `macos-aarch64-none`, build tag `20261124`)
- **Source:** Local uv cache (`~/.local/share/uv/python/cpython-3.12.16-macos-aarch64-none`) — zero network downloads
- **Binary SHA-256 (`bin/python3.12`):** `5876b6b67134e32522aea8d9a17cd505dd2cbbdce657a508b09344c24c068be9`
- **License:** Python Software Foundation License Version 2 (`PSF-2.0`), included in payload as `THIRD_PARTY_NOTICES.txt`
- **Third-Party Python Dependencies:** None (`[]`, 100% stdlib)
- **Pruning:** Excluded `site-packages/`, `pip*`, `ensurepip/`, `test/`, `tests/`, `idlelib/`, `tkinter/`, `turtledemo/`, `pydoc_data/`, `lib/tcl*`, `lib/tk*`, `lib/libtcl*`, `lib/libtk*`, `lib/itcl*`, `lib/thread*`, `lib/tdbc*`, `*_tkinter*`, `include/`, `share/man/`, `__pycache__/`, `*.pyc`
- **Dylib Verification:** `otool -L` across all `.so`/`.dylib` files confirmed zero Homebrew, `/usr/local`, or `/opt` links

## Key Engineering Fix Caught During Build Verification

1. **Wrapper isolation (`bin/poket-bridge`):** Original `-E` flag ignored `PYTHONPATH` and `PYTHONHOME`, causing `ModuleNotFoundError: No module named 'poket_bridge'` under strict isolation. Replaced with `-I -s -c` that explicitly prepends `BRIDGE_ROOT` to `sys.path` and executes `poket_bridge.py` via `runpy.run_path` — ignoring hostile user `PYTHONPATH`/`PYTHONHOME` env vars while running strictly inside the bundled runtime.
2. **Known Minor Follow-Up:** The local Bridge UI JS (`bridge/poket_bridge.py` line 897) still passes `/usr/bin/python3 <marker>` as the default demo `hook_command` string when clicking Install; a follow-up should default it to the bundled runtime path when invoked from a self-contained `.pkg`.

## Isolation & Security Verification

- **Strict import check (`env -i PATH=/usr/bin:/bin`):** `ISOLATION_PYTHON_VERSION=3.12.16`, `ISOLATION_ARCH=arm64`, `EXTERNAL_IMPORTS=0`, `V158_PAYLOAD_RUNTIME_ISOLATION=PASS`.
- **CLI wrapper smoke (`env -i PATH=/usr/bin:/bin`):** `bin/poket-bridge detect` returned `bridge_version: "0.3.0-dev-unsigned-arm64"`.
- **12/12 HTTP Security Checks (port `56891`):**
  - `GET /` → `200`, `X-Frame-Options: DENY`, `CSP`, `nosniff`, no CORS, CSRF meta tag
  - Missing / invalid `X-Poket-CSRF` → `403` / `403`
  - Forged `Host: evil.example.com` → `403`
  - Cross-origin `Origin: https://evil.example.com` → `403`
  - Malformed JSON → `400`
  - Missing consent (`consent: false`) → `428`
  - Forbidden global root (`~/.codex`) & symlink to `~/.codex` → rejected (`400`/`403`/`409`)
  - Claude `classic_chat_mcp` → `UNSUPPORTED`
  - Stale `expected_sha256` → `409`
  - Concurrent external modification → `409`
  - Codex round-trip: `NEEDS_CONSENT` → `NEEDS_VENDOR_TRUST` → `DISCONNECTED`
  - Public staging `/api/onboarding/discover` → `404`
- **Real-Browser E2E (`0b879bb8-41d9-47d0-b5ef-dfba67d3eafb`):**
  - Host-verified origin `http://127.0.0.1:56891`, `blocked_origins: none`, screenshot `final_step_12.png`
  - All 9/9 steps passed: 3 apps listed, Claude Code-tab-only disclosure shown, Codex `NEEDS_CONSENT` → Consent + Install (`NEEDS_VENDOR_TRUST`, NOT `CONNECTED_VERIFIED`) → Status (`NEEDS_VENDOR_TRUST`) → Disconnect (`DISCONNECTED`) → Status (`NOT_INSTALLED`), `console_error_count: 0`, `page_error_count: 0`.

## Cleanup & Protected Config Parity (6/6 Unchanged)

- Temporary server PID `51554` stopped; `PORT_IN_USE=0`; `CODEX_HOOK_EXISTS_AFTER_UNINSTALL=FALSE`; temp dirs `/tmp/poket_v158_{pkg_expand,pkg_extract,sec_ws,browser_ws,srv.log,pid.txt,port.txt}` removed.
- Preserved artifact: `/tmp/poket_v158_bridge_dist/`.
- Offline regression: `PYTHONPATH=. /Users/madhuram/AixionLab/.venvs/poket-b01/bin/pytest bridge/tests/ -q` → `34 passed in 8.39s`.

| Protected Config | SHA-256 |
|---|---|
| `~/.codex/config.toml` | `3183a98b4d6df02d4ef0bb2fafb8addc95a14f76ae1e5603a370b1b00512d231` |
| `~/.codex/hooks.json` | `3ddfbda8b5dbb686de2359c9db7669e46516f575e8557a2ea7a08a408cf05263` |
| `~/.claude/settings.json` | `aea9106a85864bd389795e546015ab3805edd6308976d06f2fbce74fc2910883` |
| `~/Library/Application Support/Claude/claude_desktop_config.json` | `6f446a7e13d2ccb75fa1faf9a1553df6e64aa09231566366e01ee42c8c8cc74f` |
| `~/.gemini/config/hooks.json` | `ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356` |
| `~/.cloudflared/config.yml` | `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621` |

## Preserved Historical Gates

- `A3_CLEAN_MAC_PKG=PASS_VERIFIED`
- `V156_NATIVE_GUI_3_OF_3=PASS_VERIFIED`
- `V155_STALE_TOKEN_AUTH_AUDIT=UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`
