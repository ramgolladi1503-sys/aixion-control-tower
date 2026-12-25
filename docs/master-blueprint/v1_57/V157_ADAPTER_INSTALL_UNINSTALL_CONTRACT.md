# Poket v1.57 — Adapter Install / Uninstall Contract

- **Engine:** `bridge/desktop_onboarding.py`
- **Declarative Matrix:** `ADAPTER_CAPABILITY_MATRIX`

| App | Proven Version | Supported Surface | Unsupported Surface | Target File | Separate Vendor Trust Required? |
|---|---|---|---|---|---|
| `antigravity` | `2.42.0` | `desktop_gui` | *(none)* | `.agents/hooks.json` | No (workspace scope consent) |
| `claude` | `20.3155.1` | `code_tab_local` | `classic_chat_mcp` | `.claude/settings.json` | No (Code tab folder selection) |
| `codex` | `26.1218.51550` (`codex-cli 0.180.0-alpha.5.1`) | `desktop_gui` | *(none)* | `.codex/hooks.json` | **Yes (`[hooks.state]` review in `~/.codex/config.toml`)** |

## Safety & Transactional Guarantees

- **Ownership-aware edits:** Preserves all unrelated user hooks/settings; removes only Poket-owned entries (`ANTIGRAVITY_HOOK_NAMESPACE` or `POKET_HOOK_MARKERS[app]`).
- **Atomic writes & backups:** `0600` backup created before modifying existing files; atomic write via `tempfile` + `fsync` + `os.replace` + post-write JSON verification; automatic rollback on failure.
- **Concurrency & tamper checks:** `expected_sha256` mismatch raises `CONFLICT`; malformed JSON, symlinks, non-regular files, and non-owner files fail closed.
- **Global config protection:** Rejects `~/.codex`, `~/.gemini`, `~/.claude`, and `~/Library/Application Support/Claude`.
- **Secret rejection:** Refuses hook commands containing `bearer `, `api_key=`, `token=`, `secret=`, `password=`, or private key headers.
- **No trust spoofing:** Codex remains `NEEDS_VENDOR_TRUST` until explicit user review is confirmed.
