# Poket v1.47 — Clean-Mac `.pkg` Install Acceptance Protocol

**Status:** `A3_CLEAN_MAC_PKG=CLEAN_MAC_NOT_RUN` (requires a separate clean Mac or freshly provisioned macOS VM — never claim `PASS` on the developer Mac).

## Prerequisites

- Separate clean macOS 14+ host or VM (no pre-existing `~/.poket-staging`, `~/.config/aixion`, `~/.codex/hooks.json`, or `~/.agents/hooks.json`).
- Built dev package artifact: `PoketBridge-0.1.0-dev-unsigned.pkg` (verify SHA-256 against `SHA256SUMS.txt`).
- Production signing/notarization status: **unsigned dev preview** (`Developer ID Installer` signing & Apple notarization required before public distribution).

## Execution Checklist

1. **Install:** Run `sudo installer -pkg PoketBridge-0.1.0-dev-unsigned.pkg -target /` (or GUI double-click in a clean VM). Verify `/usr/local/bin/poket-bridge` (or documented install prefix) and bundled hook scripts exist with expected permissions.
2. **Detect:** Run `poket-bridge detect` and verify honest JSON compatibility matrix (never fabricates IDE interception).
3. **Consent & Backup:** In a disposable repo, run `poket-bridge hook-install --provider antigravity --workspace <ws> --consent`. Verify `.agents/hooks.json` is written and pre-existing config backed up with `0600`.
4. **Idempotent Reinstall:** Re-run `hook-install` and verify clean pre-Poket backup is **preserved** (never overwritten).
5. **Pairing & Revocation:** Pair against `https://staging-poket.aixionlab.com/` via QR/code, verify `POST /agents/pairing-codes/redeem`, then revoke and confirm `401`.
6. **Live Approval:** Execute one harmless approval with auto-FCM to Pixel and verify `APPROVED` + `/consume`.
7. **Uninstall & Restore:** Run `poket-bridge uninstall --workspace <ws>` and verify byte-for-byte restoration of pre-Poket `hooks.json` and zero global config mutations (`~/.codex`, `~/.gemini/config`).
