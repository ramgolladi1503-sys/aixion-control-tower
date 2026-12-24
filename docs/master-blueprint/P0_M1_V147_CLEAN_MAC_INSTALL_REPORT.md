# Poket P0-M1 v1.47 — Clean-Mac Bridge Installer Acceptance Report

**Date (UTC):** 2026-12-24
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `5add0c6d4ff41e49981fe520fcb2a1a921120832`)
**Host OS / Arch:** macOS `27.0` (`26A428`), `arm64`
**Signing Identity:** `NO_DEVELOPER_ID_IDENTITY` (unsigned/unnotarized dev preview)
**Clean-Environment Availability:** **NO separate clean Mac or macOS VM available** (`VBoxManage list vms` → `NO_VBOX_VMS`; no `tart`/`utmctl`/`lima`/`multipass`). **`A3_CLEAN_MAC_PKG=CLEAN_MAC_NOT_RUN`**.

## 1. Real Packaging Defect Found & Fixed

- **Defect:** `bridge/macos/build_dev_pkg.sh` did **not** bundle `bridge/connectivity.py` into `/usr/local/poket-bridge/`. Because `v1.40` wired `from connectivity import ...` into `bridge/poket_bridge.py`, installing the previous `.pkg` on a clean Mac without a source checkout would have crashed with `ModuleNotFoundError: No module named 'connectivity'`.
- **Fix:** Added `cp "${BRIDGE_DIR}/connectivity.py" "${PAYLOAD_DIR}/connectivity.py"` and listed `"connectivity.py"` in `release-manifest.json`.
- **Rebuilt Artifact (unsigned dev preview — NOT committed to Git):**
  - Path: `/tmp/poket_v147_bridge_dist/PoketBridge-0.1.0-dev-unsigned.pkg`
  - SHA-256: `bd361a7c24de0909bb78985ac330142f1ba386cce23c2f33749e77d21d042cc8` (`SHA256SUMS.txt: OK`)
  - Identifier: `com.aixion.poketbridge.dev`, install location: `/usr/local/poket-bridge/`
  - Signed/notarized: `false` / `false` (Gatekeeper warning expected until Developer ID signing & notarization)
- **Standalone Payload Verification (empty `PYTHONPATH`, `cwd=/tmp`, no repo checkout):**
  - `poket_bridge.detect_tools()` → `STANDALONE_DETECT_OK= True`
  - `create_server(api_base="https://staging-poket.aixionlab.com/")` → `/api/status?probe=1` → **`CONNECTED` (`200`)**

## 2. Gate Table

| Gate | Status | Evidence |
|---|---|---|
| `PACKAGING_CHECKS` | **`PASS`** | Fixed missing `connectivity.py`; rebuilt `.pkg` (`bd361a7c...`); standalone payload `detect` + live staging `CONNECTED 200` |
| `BRIDGE_TESTS` | **`PASS`** | `17/17` passed (`pytest bridge/tests/`) |
| `A3_CLEAN_MAC_PKG` | **`CLEAN_MAC_NOT_RUN`** | No separate clean Mac or macOS VM available |
| `PROD_ISOLATION` | **`PASS`** | `~/.cloudflared/config.yml` SHA-256 unchanged (`da03e539...`), `PORT_8000_FREE`, staging `/health` `200` (`SSL=0`) |
| `PERSISTENT_PUBLIC_ENDPOINT` | **`PASS_LIVE`** | Preserved (`$0`, single-Mac dev, **NOT 24/7**) |
| `HUMAN_APPROVE_AND_RESUME` | **`PASS_VERIFIED`** | Preserved from v1.43 |
| `A3_UNFOLDED_BRANDED_LOGIN` | **`PASS_VERIFIED`** | Preserved from v1.44 (`2076 x 2152`) |
| `WS2_FAILURE_INJECTION` | **`PASS_VERIFIED`** | Preserved from v1.45 (`6/6`) |
| `NOTIFICATION_KIND_LIVE_PIXEL` | **`PASS_VERIFIED`** | Preserved from v1.46 |
| `ANDROID_NETWORK_RECOVERY` | **`PARTIAL`** | B1 live LTE ↔ Wi-Fi `PASS`; B2 background airplane-mode toggle not run |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** | Unchanged, out of scope |

## 3. Specific Remaining Blocker for `A3_CLEAN_MAC_PKG`

Provision a genuinely separate clean Mac or macOS VM (arm64 macOS 14+) and execute `docs/p0-m1/V147_CLEAN_MAC_INSTALL_ACCEPTANCE.md` with `/tmp/poket_v147_bridge_dist/PoketBridge-0.1.0-dev-unsigned.pkg` (`bd361a7c...`). Note: Developer ID Installer signing & Apple notarization are also required before any public distribution.
