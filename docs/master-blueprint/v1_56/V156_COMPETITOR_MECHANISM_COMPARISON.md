# Poket v1.56 — Competitor Mechanism Comparison

- **Date:** 2026-12-25
- **Purpose:** Compare how public mobile-approval tools intercept AI coding agents vs Poket's architecture and evidence bar.

| Tool | Interception Mechanism | Daemon / Relay | Transport / Encryption | Target Runtimes | Native Desktop GUI Proof? | Security / Fail-Closed Model |
|---|---|---|---|---|---|---|
| **Agent Approve** (`agentapprove.com`) | CLI installer (`npx agentapprove`) adds pre-execution approval hooks/plugins that pause tool execution and wait for remote decision. | Local hook process → cloud dashboard/mobile relay. | HTTPS / outbound relay. | Primarily hook-capable CLI coding agents. | **Not verified** for native vendor desktop chat/GUI windows without hooks. | Out-of-band approve/deny before execution; depends on vendor hook contract. |
| **AgentPager** (GitHub) | `PreToolUse` / `PermissionRequest` lifecycle hooks bridging local CLI agent prompts to mobile/Telegram/WeChat. | Local bridge process + messaging bot/relay. | Outbound API/webhook to chat platform. | CLI coding agents (Claude Code, Codex). | **No** — targets CLI hook events. | Hook waits for decision; risk profile depends on chat-platform auth & callback validation. |
| **Agents At Work** (`agentsatwork.app` / MIT `aaw-core`) | Hooks → local `aaw-core` engine → WebSocket relay → mobile app. | macOS GUI manager / Linux `systemd` + `tmux` daemon. | QR-paired E2EE (AES-256-GCM) over WebSocket relay. | CLI coding agents (Claude Code, Codex, Gemini CLI, etc.). | **No** — explicitly engineered around CLI hooks / managed `tmux` sessions, not vendor GUI windows. | Strong transport story (QR-paired E2EE); still bounded by vendor hook availability. |
| **Poket** (`aixion-control-tower`, current) | Workspace-local blocking hooks (`PreToolUse` for Antigravity, `PermissionRequest` for Codex); self-contained macOS `.pkg` Bridge (`0.2.0-dev`, bundled Python `3.12.16`). | Isolated FastAPI backend + Cloudflare Tunnel (`staging-poket.aixionlab.com`) + FCM v1 push to Android Pixel. | TLS 1.3 HTTPS, scoped bearer agent tokens, owner session auth, server-side lease/heartbeat, replay/conflict `409`, one-time `/consume`, fail-closed expiry. | **`CLI_E2E_VERIFIED`:** `agy 1.6.4` (full approve+resume on Mac 2), `codex-cli 0.180.0` (fail-closed timeout). **Planned:** Claude Code CLI + native desktop GUIs. | **No (`GUI_NOT_VERIFIED`)** — explicitly tracked honestly as unverified until tested in each native app. | Strongest governance/audit baseline: fail-closed deny on timeout/network failure, server-verified `/consume`, immutable audit trail, `UNREGISTERED`-only FCM token purge. |

## Key Strategic Takeaway

- **Every inspected competitor relies on vendor lifecycle hooks or managed CLI/tmux sessions** — none provides verified magic interception of closed vendor desktop GUI windows without hooks.
- **Poket should NOT chase fragile UI automation / Accessibility clicking.** Instead, Poket's durable advantage is:
  1. Honest capability reporting (distinguishing `CLI_E2E_VERIFIED` from `GUI_NOT_VERIFIED`).
  2. One normalized, fail-closed approval protocol backed by per-runtime adapters (hooks first, official RPC like Codex `app-server` only if exposed and documented).
  3. End-to-end cryptographic/server-side governance (one-time `/consume`, lease heartbeats, `409` replay rejection, `401` revocation, audit log) that chat-bot relays lack.
