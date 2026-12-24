# Poket P0-M1 v1.52 — Self-Contained Mac Bridge Package Report

**Date (UTC):** 2026-12-24
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `9f34da35718323129e61b1810e5128203715ffaf`)
**Status:** **`SELF_CONTAINED_PKG_BUILD=PASS`** | Mac 2 transfer & install awaiting host-key confirmation, SSH access, and explicit `sudo installer` consent.

## 1. Bundling Strategy & Artifact

- **Build script:** `bridge/macos/build_self_contained_pkg.sh`
- **Strategy:** Embeds locally cached relocatable Astral `python-build-standalone` CPython **`3.12.16`** (`macos-aarch64-none`, `OpenSSL 3.5.9`), pruned of `test/`, `idlelib/`, `tkinter/`, `include/`, and caches. Zero downloads, `$0` cost, links only against built-in macOS frameworks & `/usr/lib/*` (zero `/opt/homebrew` references).
- **Artifact (local only, NOT committed):** `/tmp/poket_v152_bridge_dist/PoketBridge-0.2.0-dev-unsigned-arm64.pkg`
  - **Size:** `21,968,565` bytes (~`21 MiB`)
  - **SHA-256:** `61998bdea954fc126026c584a81e38dd4b1ba09dad2ade33e1015be04aef9fd3` (`SHA256SUMS.txt: OK`)
  - **Install prefix:** `/usr/local/poket-bridge/` + CLI symlink `/usr/local/bin/poket-bridge`
  - **Signed / Notarized:** `false` / `false` (`UNSIGNED DEVELOPMENT BUILD — NOT FOR PRODUCTION`)
  - **Minimum macOS / Arch:** `14.0` / `arm64`

## 2. Hermetic Clean-Environment Smoke Test (Mac 1)

Executed against expanded `.pkg` payload with `env -i PATH=/usr/bin:/bin:/usr/sbin:/sbin HOME=/tmp`, `cwd=/tmp`, zero repo, zero Homebrew:
- Embedded runtime: `runtime/bin/python3` → `3.12.16` (`OpenSSL 3.5.9`).
- `poket_bridge.py detect`: valid JSON matrix, honestly reports `codex: not_installed` when `PATH` is constrained.
- Live staging probe (`/api/status?probe=1` against `https://staging-poket.aixionlab.com/`): **`CONNECTED` (`200`)** using `sys.executable` strictly inside `/runtime/bin/python3`.
- Bundled hooks import (`-E -s`): `aixion_pre_tool_hook.py` & `aixion_permission_request_hook.py` both `HOOK_IMPORT_OK`.
- Regression: `pytest bridge/tests/` → **`18/18` passed**.
- Production isolation: `~/.cloudflared/config.yml` SHA-256 unchanged (`da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`), `PORT_8000_FREE`, staging `/health` `200` (`SSL=0`), `/approvals` `401`.

## 3. Gate Matrix (Current Checkpoint)

| Gate | Status | Notes |
|---|---|---|
| `SELF_CONTAINED_PKG_BUILD` | **`PASS`** | `21 MiB`, embedded CPython `3.12.16`, hermetic `CONNECTED 200` |
| `MAC2_PACKAGE_SHA` | `NOT_RUN` | Pending transfer after SSH host-key verification |
| `MAC2_CLEAN_INSTALL` | `NOT_RUN` | Pending explicit founder approval for `sudo installer` |
| `MAC2_NO_EXTERNAL_PYTHON` | `NOT_RUN` | Pending Mac 2 install |
| `MAC2_STAGING_CONNECTIVITY` | `NOT_RUN` | Pending Mac 2 install |
| `MAC2_GENUINE_AGENT_APPROVAL_AND_RESUME` | `NOT_RUN` | `agy`/`codex` absent on Mac 2 |
| `MAC2_REVOCATION_AND_RESTORE` | `NOT_RUN` | Pending Mac 2 install |
| `A3_CLEAN_MAC_PKG` | `CLEAN_MAC_NOT_RUN` | Preserved until Mac 2 checks complete |
| `PK08_HOSTED_CI` | `PARTIAL_BLOCKED` | Unchanged |

## 4. Phase 2 Blocker (Operator Action Required)

Non-interactive SSH (`BatchMode=yes`) to `madhu@192.168.29.216` returned `Permission denied (publickey,password,keyboard-interactive)`.
Cached `known_hosts` ED25519 fingerprint: `SHA256:DQIIaY0uFmQpMUQPeZGdt+4PD76zV/kN1T+Zf6Yc1Sg`.
To proceed: confirm the fingerprint out of band on Mac 2, then either authorize key-based SSH / AirDrop transfer and explicitly approve `sudo installer -pkg ./PoketBridge-0.2.0-dev-unsigned-arm64.pkg -target /`.
