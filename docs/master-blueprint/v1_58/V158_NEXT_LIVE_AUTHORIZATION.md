# Poket v1.58 — Next Authorization Proposal

## Single Smallest Next Authorization

Authorize running `sudo installer` for `/tmp/poket_v158_bridge_dist/PoketBridge-0.3.0-dev-unsigned-arm64.pkg` (SHA-256 `147d0886f6c4ceb8c2c9f3ea8de90e5da6eb042603d4ab01107d1fb609517052`) on an isolated Apple Silicon test Mac (e.g., Mac 2), followed by verifying `/usr/local/bin/poket-bridge detect`, read-only staging connectivity, and clean receipt removal — to close `V158_INSTALLED_PKG`.

*(Optional separate code follow-up: update the default demo `hook_command` string in `bridge/poket_bridge.py` line 897 to point at the bundled runtime path when running from a self-contained `.pkg`.)*
