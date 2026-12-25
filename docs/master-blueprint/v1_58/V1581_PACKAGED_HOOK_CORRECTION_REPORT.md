# Poket v1.58.1 — Packaged Hook Runtime Correction Report

- **Date:** 2026-12-25
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Baseline HEAD:** `c5610c9804292d1f67b0c79f12d957969af33373`
- **Scope:** Remove the `/usr/bin/python3 <marker>` demo default from the onboarding UI and wire a stable, isolated `poket-bridge hook <antigravity|claude|codex>` launcher contract backed by bundled CPython `3.12.16`.

## Actual Changes

1. **`bridge/macos/build_self_contained_pkg.sh`:** Added `hook <antigravity|claude|codex> [args...]` subcommand to `bin/poket-bridge` invoking bundled `runtime/bin/python3 -I -s -c ... runpy.run_path(...)` (immune to hostile `PYTHONPATH`/`PYTHONHOME`, zero `/usr/bin/python3`, zero dev venv, zero repo checkout). Unknown adapter exits `2`; missing script exits `127`.
2. **`bridge/desktop_onboarding.py`:** Added `resolve_packaged_runtime_root()` (env override → `/usr/local/poket-bridge` → relocation-safe relative root, never hardcoding `/tmp`) and `build_hook_command()` (strict `shlex.quote`, fails closed with `CONFLICT` if launcher or adapter script is missing, rejects control chars, never falls back to `/usr/bin/python3`). Extended `OnboardingPlan` with `hook_command`, `runtime_source`, `runtime_available`, and `installed_pkg_verified: false`. Updated `_entry_contains_marker` / `_has_poket_hook` / `uninstall` to recognize both legacy script-path markers and `poket-bridge hook <app>`.
3. **`bridge/poket_bridge.py`:** Removed the hardcoded `'/usr/bin/python3 ' + markerMap[lastPlan.app]` demo fallback in `_render_pairing_page()`. Server derives `hook_command` via `onboarding.build_hook_command(app_name, require_available=True)` when omitted (checking `consent is True` first so `consent: false` always returns `428 NEEDS_CONSENT`), and returns the derived `hook_command` in the install response for transparent UI display.
4. **`bridge/tests/test_packaged_hook_commands.py`:** Added 9 unit tests covering all 3 adapters, path-with-spaces quoting, missing launcher fail-closed, missing adapter script fail-closed, unsupported app rejection, install/status/idempotence/uninstall lifecycle, and unrelated-hook preservation.

## Per-Adapter Proof Matrix

| App | Generated Command | Packaged Entrypoint Under Hostile `env -i` | Isolated Event Mapping | Browser Lifecycle | Vendor Trust | Installed `.pkg` Tested |
|---|---|---|---|---|---|---|
| **Antigravity Desktop** | `<root>/bin/poket-bridge hook antigravity` | `RC=0` (bundled CPython `3.12.16`) | `{"decision":"deny","reason":"Aixion approval gate failed: GateError"}` | `NEEDS_CONSENT` → `INSTALLED_UNVERIFIED` → `DISCONNECTED` | Workspace scope consent | `NOT_TESTED` |
| **Claude Desktop (Code tab)** | `<root>/bin/poket-bridge hook claude` *(requires `--config <path>` at runtime)* | `RC=2` without `--config` (expected argparse); `RC=0` with `--config /nonexistent/claude_ws.json` | `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"Poket Claude hook failed closed: ClaudeHookError"}}` | Scope disclosure verified (`Code tab local sessions only`); API round-trip `INSTALLED_UNVERIFIED` → `DISCONNECTED` | Code tab workspace selection | `NOT_TESTED` |
| **Codex / ChatGPT Desktop** | `<root>/bin/poket-bridge hook codex` | `RC=0` (bundled CPython `3.12.16`) | `{"hookSpecificOutput":{"hookEventName":"PermissionRequest","decision":{"behavior":"deny","message":"Aixion approval gate failed: GateError"}}}` | `NEEDS_CONSENT` → `NEEDS_VENDOR_TRUST` → `DISCONNECTED` → `NOT_INSTALLED` | Separate Codex per-hook trust required (`NEEDS_VENDOR_TRUST`) | `NOT_TESTED` |

> **Honest Note (Claude `--config`):** `aixion_claude_hook.py` requires `--config <path>` pointing to the paired workspace config file. The base `poket-bridge hook claude` launcher cleanly forwards all extra arguments (`"$@"`), returning fail-closed `PreToolUse` JSON deny when `--config` is passed.

## Rebuilt Self-Contained Package

- **Path:** `/tmp/poket_v158_bridge_dist/PoketBridge-0.3.0-dev-unsigned-arm64.pkg`
- **Size:** `18,284,807` bytes (`17.4 MiB`)
- **SHA-256:** `317d9b36eec28e9b99c6ca131296d866acbc87c98764e9b937fa54115d2f1850`
- **Manifest:** `/tmp/poket_v158_bridge_dist/release-manifest.json` (`build_commit: c5610c9804292d1f67b0c79f12d957969af33373`, `bundled_python_version: 3.12.16`, `architecture: arm64`, `signed: false`, `notarized: false`, `python_runtime_bundled: true`, `production_ready: false`)
- **Distinction:** Extracted-payload runtime verified only. **`V158_INSTALLED_PKG=NOT_TESTED`** (no `sudo installer` executed).

## Tests, Security & Cleanup

- **Offline regression:** `PYTHONPATH=. /Users/madhuram/AixionLab/.venvs/poket-b01/bin/pytest bridge/tests/ -q` → `43 passed in 6.63s`
- **Payload secret scan:** `PAYLOAD_SECRET_SCAN_CLEAN=TRUE`
- **Hostile env hook execution:** `env -i PATH=/usr/bin:/bin PYTHONPATH=/nonexistent/evil PYTHONHOME=/nonexistent/evil`; invalid adapter exited `2`
- **HTTP security matrix (port `57955`):** `GET /` `200` (zero `/usr/bin/python3`), missing consent `428`, missing CSRF `403`, forged `Host` `403`, cross-origin `Origin` `403`, malformed JSON `400`, stale SHA `409`, Claude `classic_chat_mcp` `UNSUPPORTED`, all 3 adapters derived server-side without `/usr/bin/python3`
- **Browser E2E (`bb4a90e0-8f78-41a1-8f94-fc4aee824f43`):** Host-verified origin `http://127.0.0.1:57955`, `blocked_origins: none`, screenshot `final_step_20.png`, `console_error_count: 0`, `page_error_count: 0`
- **Cleanup:** Daemon stopped, `PORT_57955_IN_USE=0`, `CODEX_HOOK_LEFT=FALSE`, `AGY_HOOK_LEFT=FALSE`, temp dirs removed (`/tmp/poket_v158_bridge_dist/` preserved)
- **Protected global configs:** `6/6` SHA-256 hashes unchanged
- **Preserved gates:** `V158_INSTALLED_PKG=NOT_TESTED`, `V158_SIGNED_NOTARIZED=BLOCKED`, `PK08_HOSTED_CI=PARTIAL_BLOCKED`, `PUBLIC_DISTRIBUTION=BLOCKED`, `V156_NATIVE_GUI_3_OF_3=PASS_VERIFIED`, `V155_STALE_TOKEN_AUTH_AUDIT=UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`
