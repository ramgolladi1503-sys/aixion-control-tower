# Poket v1.57 — Connect Desktop Apps UI Implementation

- **Date:** 2026-12-25
- **Baseline:** `17d5c1e515ef3ebd4e5cc431aa7ab9addaf22f4e`
- **File:** `bridge/poket_bridge.py` (`_render_pairing_page()`)

## Implemented User-Facing Features

- **Connect Desktop Apps panel** integrated directly into Poket Bridge's local web UI (no Terminal, no manual JSON/TOML edits):
  - App selector: **Google Antigravity Desktop**, **Claude Desktop (`Code` tab local sessions only)**, **Codex / ChatGPT Desktop**.
  - Explicit disclosure that Claude supports **`Code` tab local sessions only** (not classic chat/MCP) and Codex requires separate per-hook trust review in `~/.codex/config.toml`.
  - Read-only discovery table (`GET /api/onboarding/discover`) showing detected versions, target file paths, and consent/trust requirements.
  - Explicit absolute workspace folder input (never guesses or silently selects a user directory).
  - **Preview Changes (`Plan`)** → displays exact target path, `pre_sha256`, and rollback guarantee.
  - **Explicit Consent checkbox + Connect & Install Hook** (disabled until previewed + checked + no double-submit; binds `expected_sha256: lastPlan.pre_sha256` and sends `X-Poket-CSRF`).
  - **Check Status** → displays honest states (`NOT_INSTALLED`, `NEEDS_CONSENT`, `NEEDS_VENDOR_TRUST`, `INSTALLED_UNVERIFIED`, `CONNECTED_VERIFIED`, `UNSUPPORTED`, `CONFLICT`, `DISCONNECTED`).
  - **Disconnect (`Remove Workspace Hook`)** → confirmation prompt, sends `X-Poket-CSRF`, preserves unrelated user hooks, and clearly explains that paired agent credentials are **not** revoked by hook removal.
- **Accessibility & responsiveness:** Semantic `<label>`, `aria-label`, `aria-live="polite"`, `role="status"`, keyboard-operable native controls, flex-wrap mobile/desktop layout.
