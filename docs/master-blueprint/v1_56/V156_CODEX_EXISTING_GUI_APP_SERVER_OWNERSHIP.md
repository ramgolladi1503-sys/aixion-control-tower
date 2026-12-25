# Poket v1.56 — Codex Existing-GUI App Server Ownership

- **Date:** 2026-12-25
- **Baseline Commit:** `ce86208b9e7ab5d1695a538970bd39828f450bc5`
- **Mode:** Read-only process/socket metadata + official `openai/codex` documentation. **Zero socket connections or RPC calls made.**

## 1. Local Process Tree & Socket Metadata (Redacted, Read-Only)

| PID | PPID | User | Process / Role |
|---|---|---|---|
| `8708` | `1` | `madhuram` | `~/.codex/packages/app-server-daemon/.../codex app-server --listen unix:// --analytics-default-enabled --managed-daemon` |
| `19847` | `1` | `madhuram` | `/Applications/ChatGPT.app/Contents/MacOS/ChatGPT` |
| `19970` | `19939` | `madhuram` | `/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex app-server --listen stdio://` |

- **Socket file metadata only (never opened):**
  - `srw-------@ 1 madhuram staff /Users/madhuram/.codex/ipc/ipc.sock` (owner-only `0600`, `Nov 20 15:03`).
- **No `/tmp/*codex*` Unix sockets found.**

## 2. Official App Server Approval Protocol

- **Request:** Server emits JSON-RPC `item/commandExecution/requestApproval` to connected client(s) declaring approval capability.
- **Response:** Client replies `accept`, `decline`, or `cancel` keyed by request ID.
- **Resolution:** Server broadcasts `serverRequest/resolved` so clients clear the prompt.
- **Managed Daemon (`--managed-daemon`):** Designed to run persistently bound to `CODEX_HOME` so local clients (Desktop, CLI, remote proxies) can share state and thread-writer locks.

## 3. Evidence-Based Feasibility Classification

| Integration Path | Classification | Rationale |
|---|---|---|
| **(a) Poket-launched `codex app-server`** | **`SUPPORTED_DOCUMENTED`** | Officially documented `--listen ws://` or `--listen unix://` JSON-RPC protocol (`item/commandExecution/requestApproval`). **Different product UX:** creates a Poket-owned session, not the user's pre-existing `ChatGPT.app` window. |
| **(b) Attach external client to existing `ChatGPT.app` managed daemon (`PID 8708`)** | **`UNPROVEN`** | `--managed-daemon` is designed for multi-client sharing, but it is **unverified** whether `ChatGPT.app 26.1218.51550` routes its GUI approvals through `PID 8708` vs its private `stdio://` child (`PID 19970`), and whether external clients pass socket ACL/auth checks. |
| **(c) Workspace-local `.codex/hooks.json` with explicit hook trust** | **`UNPROVEN`** (elevated priority after trust discovery!) | Prior negative result (`e8cafb2`) lacked explicit per-hook trust review. Must be tested before concluding hooks cannot intercept Codex Desktop. |
| **(d) Undocumented injection / private `stdio://` interception** | **`BLOCKED_BY_POLICY`** | Explicitly prohibited (unsafe, fragile, violates native approval integrity). |

## 4. Honest Boundary

**Never** present a Poket-launched `codex app-server` session as equivalent to intercepting an existing `ChatGPT.app` GUI-owned session. Keep the two clearly labeled.
