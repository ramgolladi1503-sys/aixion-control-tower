# Poket v1.58.2 — Claude Packaged Hook Contract Report

- **Date:** 2026-12-25
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Baseline HEAD:** `9ef26a30b3a6a9447987d5eff4dfb9e0a1a1411f`

## Root Cause & Resolution

- **Root Cause:** `integrations/claude/aixion_claude_hook.py` required `--config` in `argparse` (`required=True`). When the onboarding-generated command `<root>/bin/poket-bridge hook claude` ran without manual extra flags, `argparse` exited `2` with empty stdout before reaching the fail-closed `try/except` handler.
- **Resolution:** Added `resolve_config_path(explicit, environ)` inside `integrations/claude/aixion_claude_hook.py` and made `--config` optional (`required=False, default=None`). Priority order:
  1. Explicit `--config <path>` (preserves full backwards compatibility).
  2. `AIXION_CLAUDE_CONFIG` or `AIXION_HOOK_CONFIG` environment variable.
  3. Fail closed with `ClaudeHookError` inside the `try/except` block, emitting a vendor-accurate JSON `deny` payload (`PreToolUse` or `PermissionRequest` matching stdin) with `exit 0`. Never searches untrusted `cwd` or hardcodes developer paths/secrets.

## As-Generated Hook Execution Matrix (Extracted Payload, Hostile `env -i`)

| App | Literal Generated Command (read from on-disk JSON) | Valid Event RC | Vendor-Shaped Fail-Closed Response | Malformed Stdin RC | Lifecycle State | Caveats |
|---|---|---|---|---|---|---|
| **Antigravity Desktop** | `<extract>/bin/poket-bridge hook antigravity` | `0` | `{"decision":"deny","reason":"Aixion approval gate failed: GateError"}` | `0` | `INSTALLED_UNVERIFIED` → `DISCONNECTED` | `INSTALLED_PKG_NOT_TESTED` |
| **Claude Desktop (Code tab)** | `<extract>/bin/poket-bridge hook claude` | `0` | `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"Poket Claude hook failed closed: ClaudeHookError"}}` | `0` | `INSTALLED_UNVERIFIED` → `DISCONNECTED` | Requires `--config` or `AIXION_CLAUDE_CONFIG` when paired; `classic_chat_mcp=UNSUPPORTED`; `INSTALLED_PKG_NOT_TESTED` |
| **Codex / ChatGPT Desktop** | `<extract>/bin/poket-bridge hook codex` | `0` | `{"hookSpecificOutput":{"hookEventName":"PermissionRequest","decision":{"behavior":"deny","message":"Aixion approval gate failed: GateError"}}}` | `0` | `NEEDS_VENDOR_TRUST` → `DISCONNECTED` | Separate Codex per-hook trust required; `INSTALLED_PKG_NOT_TESTED` |

## Verification Classifications

- **`UNIT_TEST_PASS`:** `PYTHONPATH=. /Users/madhuram/AixionLab/.venvs/poket-b01/bin/pytest bridge/tests/ -q` → `46 passed in 8.53s` (includes 3 new Claude `--config`/malformed-stdin/`PermissionRequest`/corrupted-config tests)
- **`EXTRACTED_PAYLOAD_PASS`:** All 3 on-disk generated commands executed as-is under `env -i PATH=/usr/bin:/bin PYTHONPATH=/nonexistent/evil PYTHONHOME=/nonexistent/evil`; `EXTERNAL_IMPORTS=0`; `PAYLOAD_SECRET_SCAN_CLEAN=TRUE`
- **`BROWSER_E2E_PASS`:** Preserved from v1.58.1 (`http://127.0.0.1:57955`, command strings unchanged)
- **`INSTALLED_PKG_NOT_TESTED`:** No `sudo installer` executed
- **`LIVE_APPROVAL_NOT_TESTED`:** No live Pixel approval executed in v1.58.2 (v1.56 3/3 native GUI proof preserved)

## Rebuilt Package Artifact

- **Path:** `/tmp/poket_v158_bridge_dist/PoketBridge-0.3.0-dev-unsigned-arm64.pkg`
- **Size:** `18,285,048` bytes (`17.4 MiB`)
- **SHA-256:** `3c2e68ebabb70f9a59a30b0a60a2648c9c139bcd5c56b015becd29c55e8d412d`
- **Manifest:** `/tmp/poket_v158_bridge_dist/release-manifest.json` (`bundled_python_version: 3.12.16`, `architecture: arm64`, `signed: false`, `notarized: false`, `production_ready: false`)

## Cleanup & Protected Global Config Parity (6/6 Unchanged)

- Removed `/tmp/poket_v1582_{expand,extract,ws}`; preserved `/tmp/poket_v158_bridge_dist/`.
- `6/6` protected global config SHA-256 hashes unchanged:
  - `~/.codex/config.toml`: `3183a98b4d6df02d4ef0bb2fafb8addc95a14f76ae1e5603a370b1b00512d231`
  - `~/.codex/hooks.json`: `3ddfbda8b5dbb686de2359c9db7669e46516f575e8557a2ea7a08a408cf05263`
  - `~/.claude/settings.json`: `aea9106a85864bd389795e546015ab3805edd6308976d06f2fbce74fc2910883`
  - `~/Library/Application Support/Claude/claude_desktop_config.json`: `6f446a7e13d2ccb75fa1faf9a1553df6e64aa09231566366e01ee42c8c8cc74f`
  - `~/.gemini/config/hooks.json`: `ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356`
  - `~/.cloudflared/config.yml`: `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`
- Preserved gates: `V158_INSTALLED_PKG=NOT_TESTED`, `V158_SIGNED_NOTARIZED=BLOCKED`, `PK08_HOSTED_CI=PARTIAL_BLOCKED`, `PUBLIC_DISTRIBUTION=BLOCKED`, `V156_NATIVE_GUI_3_OF_3=PASS_VERIFIED`, `V155_STALE_TOKEN_AUTH_AUDIT=UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`.
