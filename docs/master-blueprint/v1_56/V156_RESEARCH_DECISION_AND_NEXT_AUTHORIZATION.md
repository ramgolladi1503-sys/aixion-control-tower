# Poket v1.56 — Research Decision & Next Authorization Request

- **Date:** 2026-12-25
- **Baseline:** `bb194c3d213c7c4f72a447b1830d87dca055a7b7` (`feat/poket-p0-m1-remote-control-tower`)
- **Decision (Updated post-Phase 1):** **Antigravity Desktop (`2.42.0`)** is now **`PASS_VERIFIED`** for native GUI **Approve** (`V156_NATIVE_GUI_ANTIGRAVITY_APPROVE`) and **Deny** (`V156_NATIVE_GUI_ANTIGRAVITY_DENY`). **Codex/ChatGPT Desktop (`26.1218.51550`)** and **Claude Desktop (`19.28495.1`)** remain **`RESEARCH_ONLY`**. **v1.56 is NOT a three-app completion yet.**

## Summary of Findings

1. **Antigravity Desktop (`2.42.0`)** — **Best first GUI proof candidate.** Already has a production-grade workspace hook adapter (`integrations/antigravity/aixion_pre_tool_hook.py`) proven end-to-end on `agy 1.6.4` (v1.54 Mac 2). Only the native GUI execution path remains unverified.
2. **Codex / ChatGPT Desktop (`26.1218.51550`)** — **Second candidate.** `/Applications/Codex.app` is absent; `/Applications/ChatGPT.app` (`com.openai.codex`) is installed. Needs verification of whether GUI sessions honor `.codex/hooks.json` `PermissionRequest` or expose an official `app-server` endpoint.
3. **Claude Desktop (`19.28495.1`)** — **Third candidate.** No Poket Claude approval hook adapter exists yet (only read-only `review_diff.py`). Official hooks apply to Claude Code agentic loops; classic chat/MCP approvals remain unverified.
4. **Competitors (Agent Approve, AgentPager, Agents At Work)** — All rely on vendor hooks or managed CLI/`tmux` daemons; none demonstrates verified hookless interception of vendor native desktop GUI windows.

## Recommended Next Separately Authorized Action

Authorize **one bounded native-GUI proof for Antigravity Desktop (`Antigravity.app 2.42.0`)**:
- Disposable workspace `/tmp/poket_v156_agy_gui_ws` only (never modify `~/.gemini/config/hooks.json`).
- Temporary scoped staging agent identity (revoked to `401` immediately after test).
- Two harmless `write_file` requests from inside the real `Antigravity.app` GUI window:
  1. One **Approve** on Pixel LTE → confirm original GUI session resumes and writes `v156_gui_approve_marker.txt`.
  2. One **Deny** on Pixel LTE → confirm original GUI session blocks execution and `v156_gui_deny_marker.txt` does **not** exist.
- Immediate cleanup: revoke token, verify `401`, uninstall workspace hook, remove temporary credentials, preserve production and global configs.

## Explicit Boundaries (No Unapproved Action)

- This v1.56 investigation **grants no authorization** to modify hooks, app configs, backend, staging, Pixel, or production.
- Protected baselines (`A3_CLEAN_MAC_PKG=PASS_VERIFIED`, v1.55 FCM gates `PASS_VERIFIED`, `PK08_HOSTED_CI=PARTIAL_BLOCKED`, `PUBLIC_DISTRIBUTION=BLOCKED`) remain unchanged.
