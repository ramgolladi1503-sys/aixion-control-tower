# Poket v1.56 — Codex Desktop Hook-Trust Falsification Report

- **Date:** 2026-12-25 (`2026-12-25T01:03Z`)
- **Baseline Commit:** `5694225404a0e9afb155553d0a4ea9f7f2a76dd3` (executed after explicit user `"yes"` authorizing one reversible `[hooks.state]` trust test)
- **App / Runtime:** `/Applications/ChatGPT.app` (`com.openai.codex`, version **`26.1218.51550`**, build **`48034`**) bundling **`codex-cli 0.180.0-alpha.5.1`**
- **Outcome Classifications:** **`GUI_HOOK_DISPATCH_VERIFIED`** + **`GUI_PERMISSION_REQUEST_HOOK_VERIFIED`** *(still NOT a Pixel LTE Approve/Deny proof yet)*

## 1. Definitive Result: **All 4 Hook Events Fired From Native `ChatGPT.app` GUI**

After explicitly trusting the 4 disposable probe hooks via Codex CLI's interactive **`Hooks need review → 2. Trust all and continue`** (which persisted `[hooks.state]` entries inside `~/.codex/config.toml`), a fresh thread in **`ChatGPT.app 26.1218.51550`** fired **10 events directly from `/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex` (`pid 19885`)**:

| Event | Correlation ID | Session ID | Tool | Timestamp (UTC) |
|---|---|---|---|---|
| `SessionStart` | `e812da560441` | `01a2aab9-814c-7181-bdc9-b0074d8ddae6` | `null` | `01:03:35.918Z` |
| `UserPromptSubmit` | `62176c43002e` | `01a2aab9-814c-7181-bdc9-b0074d8ddae6` | `null` | `01:03:36.380Z` |
| `PreToolUse` (×3) | `ccaff6aaadc7`, `f7950b96112a`, `80cb89c05781` | `01a2aab9-814c-7181-bdc9-b0074d8ddae6` | `Bash` | `01:03:39Z..45Z` |
| `SessionStart` | `900378d540b9` | `01a2aab9-adc0-73b2-87ce-528f891908a8` | `null` | `01:03:50.004Z` |
| `UserPromptSubmit` | `40f6046ff840` | `01a2aab9-adc0-73b2-87ce-528f891908a8` | `null` | `01:03:51.703Z` |
| `PreToolUse` (×2) | `414e65f414de`, `67a5fe6d2065` | `01a2aab9-adc0-73b2-87ce-528f891908a8` | `Bash` | `01:03:54Z..56Z` |
| **`PermissionRequest`** | **`215056edfa0f`** | `01a2aab9-adc0-73b2-87ce-528f891908a8` | **`Bash`** | **`01:03:56.170Z`** |

## 2. Exact Mechanism Proven

- Codex persists per-hook trust under `[hooks.state]` in `~/.codex/config.toml`:
  - `pre_tool_use:0:0` → `sha256:bfed087a94d80cd133bbcb7f94da32578de422affe036e4a1c22e61a75b1480b`
  - `permission_request:0:0` → `sha256:bdec84c2768eac0d95f1e3badc47d9a270a9322e5dfa38a43b1dfa5b435293a9`
  - `session_start:0:0` → `sha256:e551cd633c3101c3c52bed5bce5fb5b9302259bfbe6141266dfd2626c3786185`
  - `user_prompt_submit:0:0` → `sha256:633ec0f25b1b2d9bc0a83564b1915cf2af238c35bf6529e4b0811884cdc74a67`
- **Why `e8cafb2` previously failed:** Project `trust_level = "trusted"` alone does NOT trust individual hooks, and `ChatGPT.app` silently skips unreviewed hooks. Once reviewed in CLI once, `ChatGPT.app` **natively dispatches all 4 events including `PermissionRequest`**!

## 3. Byte-for-Byte Rollback & Parity (6/6 Match)

- `~/.codex/config.toml` restored from backup: `3183a98b4d6df02d4ef0bb2fafb8addc95a14f76ae1e5603a370b1b00512d231` (**exact match**)
- `~/.codex/hooks.json`: `3ddfbda8b5dbb686de2359c9db7669e46516f575e8557a2ea7a08a408cf05263`
- `~/.claude/settings.json`: `aea9106a85864bd389795e546015ab3805edd6308976d06f2fbce74fc2910883`
- `~/Library/Application Support/Claude/claude_desktop_config.json`: `6f446a7e13d2ccb75fa1faf9a1553df6e64aa09231566366e01ee42c8c8cc74f`
- `~/.gemini/config/hooks.json`: `ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356`
- `~/.cloudflared/config.yml`: `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`
- Removed `/tmp/poket_v156_codex_trust_ws/.codex/` and `/tmp/poket_v156_codex_trust_home/`.

## 4. Next Step for `3/3` Native Desktop GUI Completion

Wire `integrations/codex/aixion_permission_request_hook.py` (using `integrations/aixion_deadline_http.py`'s `User-Agent: PoketBridge/0.2`) into a disposable workspace, trust that single hook via Codex CLI review, and run **one harmless Approve + one harmless Deny on Pixel LTE** inside `ChatGPT.app`. **No `codex app-server` workaround is needed!**
