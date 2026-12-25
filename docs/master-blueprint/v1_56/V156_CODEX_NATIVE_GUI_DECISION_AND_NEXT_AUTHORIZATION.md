# Poket v1.56 — Codex Native GUI Decision & Next Authorization

- **Date:** 2026-12-25
- **Baseline Commit:** `ce86208b9e7ab5d1695a538970bd39828f450bc5`

## Single Recommended Next Bounded Authorization

### **Codex Hook-Trust Falsification Test** (Disposable Workspace Only)
Because our read-only investigation identified **unapproved per-hook trust** as the #1 documented reason Codex Desktop silently skips `.codex/hooks.json` (`openai/codex`), the **smallest, fastest, highest-signal** next step is:

1. Create a fresh disposable git workspace `/tmp/poket_v156_codex_trust_ws` with a no-network, fail-closed probe `.codex/hooks.json` (`SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PermissionRequest`).
2. **Explicitly trust that one disposable workspace hook** using Codex's documented CLI `/hooks` review flow (recording exact trust-store diff/rollback; zero edits to `~/.codex/hooks.json`).
3. Open a fresh thread in **`ChatGPT.app 26.1218.51550`** and trigger a harmless `Needs approval` prompt (`curl -I https://example.com`, denied locally).
4. **Binary Decision:**
   - **If `codex_probe.jsonl` logs events from `ChatGPT.app`:** Hook-trust was the sole blocker! Immediately wire `integrations/codex/aixion_permission_request_hook.py` (with `User-Agent: PoketBridge/0.2`) for the final `3/3` native GUI Approve + Deny proof on Pixel LTE.
   - **If `codex_probe.jsonl` remains empty even AFTER explicit per-hook trust:** Officially close `.codex/hooks.json` as unsupported on `ChatGPT.app 26.1218.51550` and pivot cleanly to the **Poket-launched `codex app-server`** JSON-RPC adapter (clearly labeled as a Poket-owned session).

## Explicit Permission Boundary

- No live approval, FCM push, Pixel tap, or managed daemon socket connection is needed for this falsification probe.
- Requires explicit authorization to run Codex's documented trust step for the single disposable workspace and clean it up immediately afterward.
