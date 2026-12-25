# Poket v1.57 — Self-Service Native Desktop Onboarding Design

- **Date:** 2026-12-25
- **Baseline:** `01a7995c7de33600a930c08417d6f79df9230959` (`v1.56` `3/3` native desktop GUI `PASS_VERIFIED`)
- **Engine:** `bridge/desktop_onboarding.py` (reuses `bridge/desktop_operator.py`)

## 5-Step User-Facing Onboarding Flow

1. **Choose app:** Antigravity Desktop / Claude Desktop (`Code` tab local sessions) / Codex (`ChatGPT.app`) Desktop.
2. **Detect & explain:** Read-only probe shows installed `.app` version vs proven version (`2.42.0`, `20.3155.1`, `26.1218.51550`), exact GUI surface supported, unsupported surfaces (`classic_chat_mcp` for Claude), and vendor trust prerequisites (Codex `[hooks.state]` review).
3. **Review changes & consent:** Plan-first preview (`plan()`) shows exact target path, pre-change SHA-256, and rollback guarantee. Never writes without `consent_granted=True`.
4. **Connect & verify:** Transactional atomic write (`0600`) with owner-only backup. Status stays `NEEDS_VENDOR_TRUST` (Codex) or `INSTALLED_UNVERIFIED` until a real live GUI approval passes — **never** `CONNECTED_VERIFIED` from local file presence alone.
5. **Disconnect & restore:** `uninstall()` removes only Poket-owned entries, preserves unrelated user hooks, and removes empty files cleanly.

## Onboarding States

`NOT_INSTALLED` · `NEEDS_CONSENT` · `NEEDS_VENDOR_TRUST` · `INSTALLED_UNVERIFIED` · `CONNECTED_VERIFIED` · `UNSUPPORTED` · `CONFLICT` · `DISCONNECTED`
