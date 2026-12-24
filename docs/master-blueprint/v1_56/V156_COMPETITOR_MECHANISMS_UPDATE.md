# Poket v1.56 — Competitor Mechanisms Update

- **Date:** 2026-12-25
- **Purpose:** Separate marketing claims from source-documented mechanisms across comparable mobile-approval tools.

| Product | Documented Mechanism | Owns Session vs Attaches to Vendor GUI | Replay / Timeout / Auth | Native Vendor GUI Interception Evidence |
|---|---|---|---|---|
| **Agent Approve** (`agentapprove.com`) | Pre-execution approval hooks/plugins installed via CLI (`npx agentapprove`). | Hooks into CLI agent executions; does not document attaching to closed vendor GUI processes. | Out-of-band approve/deny via relay. Specific server-side lease/replay guarantees not independently audited. | **Unverified** for hookless vendor desktop GUIs. |
| **AgentPager** (GitHub) | `PreToolUse` / `PermissionRequest` hooks bridging CLI coding agents (Claude Code, Codex) to mobile/Telegram/WeChat. | CLI hook-based; does not attach to vendor GUI sockets. | Depends on hook wait/exit semantics and chat-platform callback auth. | **No** — CLI hook target only. |
| **Agents At Work** (`agentsatwork.app` / MIT `aaw-core`) | Hooks → local `aaw-core` engine → QR-paired E2EE (AES-256-GCM) WebSocket relay → mobile app. | **Owns sessions:** macOS GUI wrapper / Linux `systemd` + `tmux` daemon manages agent sessions directly rather than hijacking vendor desktop chat windows. | Strong transport encryption (AES-256-GCM, QR pairing); local daemon coordinates prompt locks. | **No** — managed sessions/CLI hooks, not hookless vendor GUI interception. |
| **Poket** (`aixion-control-tower`) | Workspace-local hooks (`PreToolUse`, `PermissionRequest`) + `bridge/desktop_operator.py` + FastAPI backend + Cloudflare HTTPS + FCM v1. | Attaches cleanly via documented workspace hook inside native **Antigravity Desktop (`2.42.0`)** (`GUI_PASS_VERIFIED`). Codex/Claude GUI remain `RESEARCH_ONLY`. | TLS 1.3 HTTPS, scoped agent tokens, server-side lease/heartbeat, one-time `/consume`, replay/conflict `409`, `401` revocation, fail-closed expiry, `UNREGISTERED`-only FCM cleanup. | **Yes (1 of 3):** `Antigravity.app 2.42.0` proven natively (`e7568a9`). |

## Honest Conclusion

No inspected competitor proves hookless interception of closed vendor desktop GUI windows. Poket's durable path is **official hooks/RPC per runtime + server-verified fail-closed governance + honest per-app GUI verification gates**.
