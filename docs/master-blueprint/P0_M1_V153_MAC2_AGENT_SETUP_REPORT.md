# Poket P0-M1 v1.53 — Mac 2 Official Antigravity CLI Setup Report

**Date (UTC):** 2026-12-24
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `601899ac2f795f2d80a503068b20ced035ed6eaa`)
**Mac 2 Target:** `Madhuris-MacBook-Air.local` (`madhu@192.168.29.216`, `arm64`, `macOS 27.0.1 (26A434)`)
**SSH Host Key Verified:** `256 SHA256:DQIIaY0uFmQpMUQPeZGdt+4PD76zV/kN1T+Zf6Yc1Sg` (ED25519)

## 1. Official Antigravity CLI Provenance & Installation

- **Official vendor bootstrapper:** `https://antigravity.google/cli/install.sh` (inspected read-only before running; verifies SHA-512 checksum against Google's release manifest, requires zero `sudo`, installs solely to `$HOME/.local/bin/agy`).
- **Installed binary on Mac 2:** `/Users/madhu/.local/bin/agy` (`Mach-O 64-bit executable arm64`, `315,470,000` bytes)
- **Version:** `1.6.4`
- **SHA-256:** `13582618a5470511c1fdecfb77f725757076785defb807e6803a06413e43f926` (**exact match with Mac 1**)
- **Code Signature:** `Developer ID Application: Google LLC (EQHXZ8M8AV)`, `TeamIdentifier=EQHXZ8M8AV`, **`CODESIGN_STRICT=OK`**.
- **Note:** `/Users/madhu/.local/bin` is not yet in Mac 2's default shell `PATH` (installer intentionally did not edit shell profile).

## 2. Bridge Detection & Disposable Workspace

- **`poket-bridge detect` (with `~/.local/bin` in `PATH`):**
  - `agy`: `installed: true`, `path: "/Users/madhu/.local/bin/agy"`, `version: "1.6.4"`, `cli_integration.status: "supported_workspace_hooks"`, `supported: true`.
  - `codex` & `claude`: `installed: false`, `status: "not_installed"`.
- **Disposable workspace created:** `/tmp/poket_v153_mac2_ws` (contains only `README.txt`; zero hooks, zero secrets, zero repo checkout).
- **Global configs & Gatekeeper untouched:** `ABSENT` (`~/.config/aixion`, `~/.codex/hooks.json`, `~/.gemini/config/hooks.json`); `GATEKEEPER=assessments enabled`.

## 3. Bridge `VERSION` Constant Fix (Mac 1)

- Updated `bridge/poket_bridge.py` (`_resolve_bridge_version()`) to read from the adjacent `VERSION` file when present (defaulting to `0.2.0-dev-unsigned-arm64`), eliminating the `0.1.0` vs `0.2.0` discrepancy in future builds. Mac 2 was **not** silently reinstalled.
- Regression: `pytest bridge/tests/` → **`18/18` passed**.
- Production isolation: `~/.cloudflared/config.yml` SHA-256 unchanged (`da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`), `PORT_8000_FREE`, staging `/health` `200` (`SSL=0`).

## 4. Gate Status Table

| Gate | Status | Notes |
|---|---|---|
| `MAC2_OFFICIAL_AGENT_PROVENANCE` | **`PASS_VERIFIED`** | Official `antigravity.google/cli/install.sh`, SHA-512 verified, `Google LLC (EQHXZ8M8AV)` `CODESIGN_STRICT=OK` |
| `MAC2_AGENT_INSTALL` | **`PASS_VERIFIED`** | `/Users/madhu/.local/bin/agy` `1.6.4` (`arm64`), SHA-256 matches Mac 1 |
| `MAC2_AGENT_DETECTION` | **`PASS_VERIFIED`** | `poket-bridge detect` reports `agy 1.6.4` `supported_workspace_hooks` |
| `MAC2_DISPOSABLE_WORKSPACE` | **`PASS_VERIFIED`** | `/tmp/poket_v153_mac2_ws` created, zero hooks/secrets |
| `MAC2_GENUINE_AGENT_APPROVAL_AND_RESUME` | **`NOT_RUN`** | Requires explicit operator authorization for pairing, hook install, and live Pixel approval |
| `MAC2_REVOCATION_AND_RESTORE` | **`NOT_RUN`** | Pending paired Mac 2 agent identity & disposable hook test |
| `A3_CLEAN_MAC_PKG` | **`PARTIAL_VERIFIED`** | Clean install + embedded Python + staging + official `agy` all `PASS`; E2E approval pending |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** | Unchanged |

## 5. Reversible Next Phase Plan (Requires Separate Operator Authorization)

1. Interactive `agy` Google sign-in on Mac 2 (only if `agy -p` requires auth on Mac 2).
2. Issue a separate revocable Mac 2 agent identity & token (`0600`) against `https://staging-poket.aixionlab.com/`.
3. Install workspace-local hook inside `/tmp/poket_v153_mac2_ws/.agents/hooks.json` with `--consent` (`global_configs_modified: false`).
4. Ask founder `READY`, trigger one harmless `write_file` marker on Mac 2, approve on LTE Pixel, verify `/consume` + marker + replay `409`.
5. Revoke Mac 2 token (`200→401`) and run `poket-bridge uninstall --workspace /tmp/poket_v153_mac2_ws` to prove clean rollback.
