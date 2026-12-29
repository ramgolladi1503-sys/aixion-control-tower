# Poket Master Blueprint Status Register — v1.58 (Append-Only)

- **Baseline:** `7b45fee27d686a0b2bd214eb21359faf53541f4e` (v1.57 dev `.pkg` proof)
- **Branch:** `feat/poket-p0-m1-remote-control-tower`

| Gate | Status | Notes |
|---|---|---|
| `V1582_CLAUDE_PACKAGED_HOOK_CONTRACT` | **`PASS`** | Made `--config` optional (`resolve_config_path()` → `--config` or `AIXION_CLAUDE_CONFIG`), failing closed with `exit 0` JSON `deny`; 3/3 as-generated commands passed from extracted `.pkg` (`18,285,048` B, SHA-256 `3c2e68ebabb70f9a59a30b0a60a2648c9c139bcd5c56b015becd29c55e8d412d`); `46 passed in 8.53s`; `6/6` parity |
| `V1581_PACKAGED_HOOK_CORRECTION` | **`PASS`** | Removed `/usr/bin/python3` demo fallback; added `poket-bridge hook <antigravity|claude|codex>` launcher + fail-closed `build_hook_command()` |
| `V158_SELF_CONTAINED_BUILD` | **`PASS`** | `PoketBridge-0.3.0-dev-unsigned-arm64.pkg` (`18,284,807` B, SHA-256 `317d9b36eec28e9b99c6ca131296d866acbc87c98764e9b937fa54115d2f1850`), pinned CPython `3.12.16` (`arm64`) |
| `V158_PAYLOAD_RUNTIME_ISOLATION` | **`PASS`** | `env -i PATH=/usr/bin:/bin`, `-I -s -c` wrapper, `EXTERNAL_IMPORTS=0`, zero non-system dylibs |
| `V158_PACKAGED_BROWSER_E2E` | **`PASS`** | 9/9 real-browser steps on `http://127.0.0.1:56891` (Codex `26.1218.51550`), zero console/page errors |
| `V158_SECURITY_REGRESSION` | **`PASS`** | 12/12 HTTP security checks, `PAYLOAD_SECRET_SCAN_CLEAN=TRUE`, `34 passed in 8.39s`, `6/6` global config parity |
| `V158_INSTALLED_PKG` | **`PASS_VERIFIED`** | Genuine macOS Installer on `TARGET=KNOWN_MAC2` (`Madhuris-MacBook-Air.local`): `com.aixion.poketbridge.dev` `0.3.0` (`install-time: 1798206129`), `EXTERNAL_IMPORTS=0`, `INSTALLED_HOOKS_3_OF_3=PASS`, `SECURITY_MATRIX=PASS`, `CLEANUP=PASS`, `GLOBAL_CONFIG_PARITY=PASS` |
| `V159_OFFLINE_RELIABILITY_REGRESSION` | **`LOCAL_INTEGRATION_PASS`** | Fixed 3 stale `ScopeContract` test fixtures (0600 `legacy_mode: true` config) so timeout expiry & live 401 revocation genuinely execute; `41 passed` (reliability), `48 passed` (bridge/onboarding), `4 passed, 2 skipped` (adapter schema); Mac 2 frozen (`DEFERRED_MAC2`) |
| `V1585_MAC2_031_AND_CLAUDE` | **`PASS_VERIFIED`** | Mac 2 upgraded to `0.3.1` (`install-time: 1798221692`, SHA-256 `2db89ceb...`); official signed Claude Desktop `20.3155.1` (`Q6L2SF6YDW`) installed; 5/5 hostile-env Claude `--config` negative tests + HTTP security matrix `PASS` |
| `CLAUDE_PAIRED_APPROVAL` | **`BLOCKED_PLAN_REQUIRED`** | Mac 2 Claude Desktop (`20.3155.1`) is on a Free plan (Code tab requires Pro); disposable `agent_48d561b21d90` revoked (`200`) → `401` & cleaned up (`MAC2_CLEANUP_OK=TRUE`) |
| `V158_SIGNED_NOTARIZED` | **`BLOCKED`** | `0 valid identities found` |
| `V157_DEV_PKG_BUILD_AND_PROOF` | **`PACKAGE_PAYLOAD_RUNTIME_PASS` / `BROWSER_E2E_PASS`** | Preserved from `7b45fee` |
| `V156_NATIVE_GUI_3_OF_3` | **`PASS_VERIFIED`** | Preserved from `01a7995` |
| `V155_STALE_TOKEN_AUTH_AUDIT` | **`UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`** | Preserved untouched |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** | Unchanged |
| `PUBLIC_DISTRIBUTION` | **`BLOCKED`** | Requires Developer ID signing, notarization, 24/7 hosting, CI |
