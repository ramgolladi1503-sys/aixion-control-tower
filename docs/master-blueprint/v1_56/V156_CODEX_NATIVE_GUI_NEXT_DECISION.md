# Poket v1.56 — Codex Native GUI Next Decision

- **Date:** 2026-12-25
- **Baseline Commit:** `552f22f7197be7d6777cbb525604218d876c1ba6`

## Exact Discovery Changes the Decision

We now have **local, version-specific proof** that `codex-cli 0.180.0-alpha.5.1` (bundled inside `ChatGPT.app 26.1218.51550`) stores **per-hook trust inside global `~/.codex/config.toml` under `[hooks.state]`** (`<hooks_json_path>:<event_name>:<matcher_index>:<hook_index>`). `/Users/madhuram/poket_test/.codex/hooks.json` had zero entry in `[hooks.state]`, whereas every prior working Codex E2E (including PK-11) had one.

## Single Recommended Next Authorization

Authorize **ONE narrow reversible entry under `[hooks.state]` in `~/.codex/config.toml`** for a single disposable probe `/tmp/poket_v156_codex_trust_ws/.codex/hooks.json` (with full pre-change backup + immediate rollback afterward), paired with one fresh `ChatGPT.app` thread checking whether the trusted hook fires:
- **If it fires (`GUI_HOOK_DISPATCH_VERIFIED`):** Immediately swap in `integrations/codex/aixion_permission_request_hook.py` (with `User-Agent: PoketBridge/0.2`) and complete **`3/3` native desktop GUI Approve/Deny proof** on Pixel LTE!
- **If it still does NOT fire (`GUI_HOOK_NOT_FIRED_AFTER_TRUST`):** Close workspace hooks on `ChatGPT.app 26.1218.51550` and build the Poket-launched `codex app-server` JSON-RPC adapter as the documented fallback (clearly labeled as a Poket-owned session).
