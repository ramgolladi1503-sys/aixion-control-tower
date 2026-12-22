# Antigravity (`agy 1.5.30`) Capability Matrix & Recommendation (B02)

**Date:** 2026-12-22  
**Branch:** `feat/poket-b02-pixel-codex-evidence` (base `e7229bee5a6085ab288e177eceb80c2543e1f16d`)  
**Correction Note:** Earlier quick inspection checked only whether the literal word `"hook"` appeared in `agy --help`. Full inspection confirms **`agy 1.5.30` supports workspace-local `.agents/hooks.json` (`PreToolUse`), `--settings`, `acp`, and `remote-control`**.

> Status values: `SUPPORTED_VERIFIED` | `SUPPORTED_UNTESTED` | `UNSUPPORTED_DOCUMENTED` | `UNKNOWN`

## 1. Capability Comparison: Antigravity vs. Codex

| Capability | Antigravity (`agy 1.5.30`) | Codex (`codex-cli 0.167.0`) | Evidence / Source |
|---|---|---|---|
| **Observe native permission request** | `SUPPORTED_UNTESTED` | `SUPPORTED_VERIFIED` | `integrations/antigravity/hooks.example.json` (`PreToolUse` matcher incl. `run_command`, `write_file`, `ask_permission`); Codex verified live on Pixel 10 Pro Fold (`b02_codex_raw_hooks_sanitized.jsonl`). |
| **Intercept / pause waiting invocation** | `SUPPORTED_UNTESTED` | `SUPPORTED_VERIFIED` | `integrations/antigravity/aixion_pre_tool_hook.py` synchronously polls Control Tower with 15s liveness heartbeat lease; unit-tested (`test_antigravity_hook_cli.py`), not yet live-run via `agy 1.5.30`. |
| **Present exact action to Poket** | `SUPPORTED_UNTESTED` | `SUPPORTED_VERIFIED` | Hook posts workspace-scoped approval to `POST /agents/approvals`; Codex verified live on Pixel 10 Pro Fold. |
| **Return approval (`auto_approve`) / denial (`deny`)** | `SUPPORTED_UNTESTED` | `SUPPORTED_VERIFIED` | `integrations/antigravity/README.md`: `auto_approve` approves default-policy prompts while honoring explicit user rules; `deny` hard-blocks. Not yet live-run on Pixel 10 Pro Fold with `agy 1.5.30`. |
| **Resume / stop original invocation** | `SUPPORTED_UNTESTED` | `SUPPORTED_VERIFIED` | Codex verified live (`r1_approve=true`, `r2_deny=false`, `r3_approve=true`). Antigravity live host resume pending test. |
| **Denial feedback text (`PG-11`)** | `UNKNOWN` | `SUPPORTED_VERIFIED` (generic `DENIED`) | Free-text founder denial comment propagation remains open. |
| **ACP stdio server (`agy acp`)** | `SUPPORTED_UNTESTED` | N/A | Listed in `agy --help`; not yet evaluated for Poket integration. |
| **Global config modified?** | **NO** (`~/.gemini/config/hooks.json` untouched) | **NO** (`~/.codex/config.toml` untouched) | Verified read-only. |

## 2. Recommendation — **Conclusion A: Native Integration Supported**

Workspace-local **`.agents/hooks.json` (`PreToolUse`)** is officially documented and already implemented in `integrations/antigravity/aixion_pre_tool_hook.py` (`timeout: 960`, heartbeat lease, fail-closed `deny`, single-use `consume`).

### Minimal Physical-Phone Test Plan for Antigravity (Next Step — Pending Founder Approval)
1. Install workspace-local `.agents/hooks.json` **only** inside `/tmp/poket_b02_sandbox` pointing to `integrations/antigravity/aixion_pre_tool_hook.py` (never modifying `~/.gemini/config/hooks.json`).
2. Enroll a disposable `ANTIGRAVITY` external agent on `127.0.0.1:8000` (with the 5 required approval actions) using a `0600` token file.
3. Run `agy -p` inside `/tmp/poket_b02_sandbox` triggering a harmless `run_command` marker write.
4. Execute **Approve → Deny → Approve** physically on the **Google Pixel 10 Pro Fold** (`<PIXEL_10_PRO_FOLD_SERIAL_REDACTED>`).
5. Verify disk markers, exact `auto_approve` / `deny` return, and `HTTP 409` duplicate replay rejection.

**Do NOT promote `B02` or start `B03` until this live Antigravity test runs (or founder formally waives Antigravity from B02).**
