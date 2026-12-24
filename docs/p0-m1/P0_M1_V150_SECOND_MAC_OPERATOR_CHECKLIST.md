# Poket P0-M1 v1.50 — Second-Mac Operator Checklist (Private Beta Gate)

**Target Gate:** `A3_CLEAN_MAC_PKG` (currently `CLEAN_MAC_NOT_RUN`)
**Package:** `PoketBridge-0.1.0-dev-unsigned.pkg` (unsigned/unnotarized dev preview)
**Expected SHA-256:** `bd361a7c24de0909bb78985ac330142f1ba386cce23c2f33749e77d21d042cc8`
**Prerequisite:** Host macOS 14+ (arm64), `python3 >= 3.11`, zero existing Poket repo checkout or `~/.config/aixion`.

## Steps

1. **Transfer only package + checksum:** Copy `PoketBridge-0.1.0-dev-unsigned.pkg` and `SHA256SUMS.txt` to the clean Mac.
2. **Verify checksum:** Run `shasum -a 256 -c SHA256SUMS.txt` → expect `OK`.
3. **Install safely (never disable Gatekeeper globally):** Run `sudo installer -pkg PoketBridge-0.1.0-dev-unsigned.pkg -target /` (or right-click → Open in Finder if testing GUI warning). Confirm `/usr/local/poket-bridge/connectivity.py` and `poket_bridge.py` exist.
4. **Verify standalone diagnostics:** Run `python3 /usr/local/poket-bridge/poket_bridge.py detect` → valid JSON matrix; no `ModuleNotFoundError`.
5. **Test staging connectivity:** Start `serve --api-base https://staging-poket.aixionlab.com/` and confirm `GET http://127.0.0.1:<port>/api/status?probe=1` returns `"state": "CONNECTED"` (`200`).
6. **Pair & backup pre-existing hooks:** Snapshot hash of any pre-existing `.agents/hooks.json` / `.codex/hooks.json`. Run `hook-install --provider antigravity --workspace <disposable-ws> --consent` and confirm `0600` backup created.
7. **Live approval round-trip (with founder `READY`):** Trigger one harmless `agy` tool request → cellular Pixel FCM → tap Approve → verify `APPROVED` + `/consume` + marker.
8. **Revoke & verify `401`:** Revoke disposable agent token and verify subsequent API calls return `401`.
9. **Uninstall & rollback check:** Run `uninstall --workspace <disposable-ws>` and verify original `hooks.json` hash matches byte-for-byte, zero orphan processes, and zero global config edits (`~/.codex`, `~/.gemini/config`).
