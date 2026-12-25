# Poket v1.56 — Codex Desktop Hook-Trust Falsification Report

- **Date:** 2026-12-25
- **Baseline Commit:** `552f22f7197be7d6777cbb525604218d876c1ba6` (`feat/poket-p0-m1-remote-control-tower`)
- **App / Runtime Rechecked:** `/Applications/ChatGPT.app` (`com.openai.codex`, version **`26.1218.51550`**, build **`48034`**) bundling **`codex-cli 0.180.0-alpha.5.1`**
- **Outcome Classifications:** **`BLOCKED_GLOBAL_TRUST_WRITE`** + **`BLOCKED_GUI_AUTOMATION_UNAVAILABLE`** *(zero mutations, zero live approvals, zero config edits)*

## 1. Smoking-Gun Root Cause Discovery (Read-Only Evidence)

1. **Bundled binary confirms persisted per-hook trust is enforced:**
   `codex --help` on `codex-cli 0.180.0-alpha.5.1` explicitly documents:
   ```
   --dangerously-bypass-hook-trust
       Run enabled hooks without requiring persisted hook trust for this
       invocation. DANGEROUS. Intended only for automation that already vets
       hook sources
   ```
   *(We did NOT use this flag.)*
2. **Exact trust storage location discovered in global `~/.codex/config.toml` (section headers only, zero values read):**
   Codex persists per-hook trust directly inside **global `~/.codex/config.toml`** under **`[hooks.state]`**, keyed per exact file path, event, matcher index, and hook index:
   - `[hooks.state."/tmp/poket_pk11_live/ws/.codex/hooks.json:permission_request:0:0"]` *(prior working PK-11 E2E)*
   - `[hooks.state."/Users/madhuram/.codex/hooks.json:session_start:0:0"]`
   - Plus 9 other historical workspace hook entries.
3. **Why prior probe `e8cafb2` fired zero events:**
   - `/Users/madhuram/poket_test/.codex/hooks.json` had **NO** entry in `[hooks.state]` inside `~/.codex/config.toml`.
   - Project-level `trust_level = "trusted"` does **NOT** substitute for per-hook `[hooks.state]` trust.

## 2. Why Execution Stopped Cleanly Before Mutating Anything

1. **`BLOCKED_GLOBAL_TRUST_WRITE`:** Persisted per-hook trust writes directly to **global `~/.codex/config.toml` (`[hooks.state]`)**. Rule 3 of this authorization forbids modifying `~/.codex/config.toml` without a separate narrow authorization.
2. **`BLOCKED_GUI_AUTOMATION_UNAVAILABLE`:** `/Applications/ChatGPT.app` (`26.1218.51550`) has `NSAppleScriptEnabled = false`, `NO_SDEF` (no AppleScript dictionary), and only `codex://` URL scheme — no supported way to launch a fresh GUI thread autonomously.

## 3. Protected Global Config SHA-256 Parity (Pre == Post, 6/6 Match)

- `~/.codex/config.toml`: `3183a98b4d6df02d4ef0bb2fafb8addc95a14f76ae1e5603a370b1b00512d231` (`UNCHANGED`)
- `~/.codex/hooks.json`: `3ddfbda8b5dbb686de2359c9db7669e46516f575e8557a2ea7a08a408cf05263` (`UNCHANGED`)
- `~/.claude/settings.json`: `aea9106a85864bd389795e546015ab3805edd6308976d06f2fbce74fc2910883` (`UNCHANGED`)
- `~/Library/Application Support/Claude/claude_desktop_config.json`: `6f446a7e13d2ccb75fa1faf9a1553df6e64aa09231566366e01ee42c8c8cc74f` (`UNCHANGED`)
- `~/.gemini/config/hooks.json`: `ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356` (`UNCHANGED`)
- `~/.cloudflared/config.yml`: `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621` (`UNCHANGED`)

## 4. Cleanup & Preserved Gates

- No disposable workspace created (`/tmp/poket_v156_codex_trust_ws` = `ABSENT`).
- **Final product acceptance criterion** (*existing Codex Desktop GUI → Poket Pixel decision → same GUI session resumes/blocks*) remains **UNVERIFIED**.
- Preserved: Antigravity Desktop (`2.42.0`) **`GUI_PASS_VERIFIED`**, Claude Desktop `Code` tab (`20.3155.1`) **`GUI_PASS_VERIFIED`**, v1.55 stale-token auth audit **`UNRESOLVED_GOVERNANCE_RECORDING_DEVIATION`**.
