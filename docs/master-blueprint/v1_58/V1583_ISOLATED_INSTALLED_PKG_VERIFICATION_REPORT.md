# Poket v1.58.3 — Isolated Installed-Package Verification Report (BLOCKED at Preflight)

- **Date:** 2026-12-25
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Starting HEAD:** `cca0992bfd7cada876a0c3056a1aa805945a261f`
- **Worktree:** `/Users/madhuram/AixionLab/poket-p0-m1-wt`
- **Overall Gate Decision:** **`V158_INSTALLED_PKG=BLOCKED`** (Preflight Hard Stop #3 triggered — **no package copied, no `sudo installer` run, no files modified or removed on test Mac**)

---

## 1. Preflight Verification Summary

| Check | Result | Evidence |
|---|---|---|
| **1. Repo / Branch / HEAD / Clean Tree** | `PASS` | `feat/poket-p0-m1-remote-control-tower` at `cca0992bfd7cada876a0c3056a1aa805945a261f`, clean tracked tree |
| **2. Isolated Test Host Distinct from Primary** | `PASS` | **Primary Dev Mac:** `RAMs-MacBook-Pro.local`, `macOS 27.0 (26A428)`, `arm64`, user `madhuram`, no Poket receipt or `/usr/local/poket-bridge`. **Isolated Test Mac (Mac 2):** `Madhuris-MacBook-Air.local`, `macOS 27.0.1 (26A434)`, `arm64`, user `madhu`, `382Gi` free on `/`, SSH key auth (`BatchMode=yes`, `StrictHostKeyChecking=yes`). |
| **3. Existing Poket Inventory on Test Mac** | **`STOP / BLOCKED`** | **Existing installation detected:** `/usr/local/bin/poket-bridge -> /usr/local/poket-bridge/bin/poket-bridge` (`root:wheel`, Dec 24 23:12), `/usr/local/poket-bridge/` (`VERSION`: `0.2.0-dev-unsigned-arm64`, `root:wheel`, Dec 24 22:48), and package receipt `com.aixion.poketbridge.dev` (`version: 0.2.0`, `volume: /`, `install-time: 1798134180`, `2784` files tracked via `pkgutil --files`). |
| **4. Artifact Integrity (Primary Mac)** | `PASS` (not copied to Mac 2 due to Stop #3) | `/tmp/poket_v158_bridge_dist/PoketBridge-0.3.0-dev-unsigned-arm64.pkg`, `18,285,048` bytes, SHA-256 `3c2e68ebabb70f9a59a30b0a60a2648c9c139bcd5c56b015becd29c55e8d412d` (`MATCH`). Unsigned/unnotarized development build, `arm64` only, `bundled_python_version: 3.12.16`. |
| **5. Reversible Cleanup Plan** | `BLOCKED` | Because an earlier `0.2.0` package receipt (`com.aixion.poketbridge.dev`, `2784` files) already occupies `/usr/local/poket-bridge` and `/usr/local/bin/poket-bridge`, installing `0.3.0` would overwrite an existing receipt/installation. Stopped without modifying or removing it. |

### Additional Mac 2 Read-Only Inventory Details

- **LaunchAgents / LaunchDaemons (`poket`):** `NO_POKET_LAUNCHCTL`, `NO_LAUNCHD_PLISTS`.
- **Running Processes:** `pgrep -af poket` matched only its own transient SSH command shell PID (`44251`), which had already exited on immediate `ps -p 44251` check (no persistent Poket daemon running).
- **Protected Global Configs on Mac 2 (`/Users/madhu/...`):** `6/6` `ABSENT` (clean).

---

## 2. Not Executed Due to Preflight Hard Stop #3

- **Bounded Installation (`sudo installer -pkg ... -target /`):** `NOT_EXECUTED` (blocked by pre-existing `0.2.0-dev-unsigned-arm64` installation and `com.aixion.poketbridge.dev` receipt on Mac 2).
- **Installed Runtime Verification (`env -i` launcher check):** `NOT_EXECUTED`.
- **Installed Hook Invocations (Antigravity / Claude / Codex):** `NOT_EXECUTED`.
- **Browser E2E on Installed Bridge:** `NOT_EXECUTED`.
- **Security Checks on Installed Bridge:** `NOT_EXECUTED`.
- **Live Pixel Approval / Denial:** `NOT_EXECUTED` (out of scope; `V156_NATIVE_GUI_3_OF_3=PASS_VERIFIED` preserved).

### Static Inspection Note (`Claude` Onboarding Contract)

- Static read of `bridge/desktop_onboarding.py` (`build_hook_command()`) confirmed it emits `<root>/bin/poket-bridge hook claude` and does **not** supply `--config`, `AIXION_CLAUDE_CONFIG`, or `AIXION_HOOK_CONFIG`.
- Status recorded honestly: **`CLAUDE_PAIRED_APPROVAL_NOT_VERIFIED`**.

---

## 3. Regression Tests & Protected Global Config Parity (Primary Mac)

- **Bridge Unit/Regression Tests:** `PYTHONPATH=. /Users/madhuram/AixionLab/.venvs/poket-b01/bin/pytest bridge/tests/ -q` → **`46 passed in 13.97s`**.
- **Primary Mac Protected Global Config Parity (`6/6` Unchanged vs v1.58.2):**
  - `~/.codex/config.toml`: `3183a98b4d6df02d4ef0bb2fafb8addc95a14f76ae1e5603a370b1b00512d231`
  - `~/.codex/hooks.json`: `3ddfbda8b5dbb686de2359c9db7669e46516f575e8557a2ea7a08a408cf05263`
  - `~/.claude/settings.json`: `aea9106a85864bd389795e546015ab3805edd6308976d06f2fbce74fc2910883`
  - `~/Library/Application Support/Claude/claude_desktop_config.json`: `6f446a7e13d2ccb75fa1faf9a1553df6e64aa09231566366e01ee42c8c8cc74f`
  - `~/.gemini/config/hooks.json`: `ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356`
  - `~/.cloudflared/config.yml`: `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`

---

## 4. Gate Status

- `V158_INSTALLED_PKG`: **`BLOCKED`**
- `CLAUDE_PAIRED_APPROVAL_NOT_VERIFIED`: **`RECORDED`** (static check: `build_hook_command()` does not emit `--config` or `AIXION_CLAUDE_CONFIG`/`AIXION_HOOK_CONFIG`)
- `V158_SIGNED_NOTARIZED`: **`BLOCKED`**
- `PK08_HOSTED_CI`: **`PARTIAL_BLOCKED`**
- `PUBLIC_DISTRIBUTION`: **`BLOCKED`**
- `V155_STALE_TOKEN_AUTH_AUDIT`: **`UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`**
- `V156_NATIVE_GUI_3_OF_3`: **`PASS_VERIFIED`** (preserved)

---

## 5. One Next Narrow Authorization

Explicitly authorize **removing** the pre-existing `com.aixion.poketbridge.dev` `0.2.0-dev-unsigned-arm64` installation (`2784` files in `/usr/local/poket-bridge`, symlink `/usr/local/bin/poket-bridge`, and receipt) on **Mac 2** (`Madhuris-MacBook-Air.local`) — or provide a clean isolated Apple Silicon test Mac — and then run interactive `sudo installer -pkg PoketBridge-0.3.0-dev-unsigned-arm64.pkg -target /` to execute `v1.58.3` installed-package verification.
