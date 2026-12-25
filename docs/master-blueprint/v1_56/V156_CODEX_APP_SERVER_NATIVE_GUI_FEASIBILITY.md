# Poket v1.56 — Codex App Server Native GUI Feasibility

- **Date:** 2026-12-25
- **Baseline:** `e8cafb2842f405fbfc1102fab8c7f9e48e4ab3f9`
- **Decision:** **`UNPROVEN_REQUIRES_AUTHORIZED_EXPERIMENT`** *(for attaching to an existing `ChatGPT.app`-owned session)*; **`SUPPORTED_DOCUMENTED`** *(for a Poket-launched `codex app-server` instance — which is a different product experience)*.

## 1. Local Read-Only Process Evidence (`ChatGPT.app 26.1218.51550`)

- `/Applications/Codex.app`: `ABSENT`
- `/Applications/ChatGPT.app` (`com.openai.codex`, version `26.1218.51550`, build `48034`): running (`PID 19847`)
- **Two distinct `codex app-server` processes observed (no socket opened or touched):**
  1. `PID 8708`: `/Users/madhuram/.codex/packages/app-server-daemon/.../CodexCLI.app/Contents/MacOS/codex app-server --listen unix:// --analytics-default-enabled --managed-daemon`
  2. `PID 19970`: `/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex app-server --listen stdio://`
- **Prior bounded negative result (preserved):** With `[features] hooks = true`, `trust_level = "trusted"`, `.git` root (`poket_test · master`), fresh thread, all 4 hook events in `.codex/hooks.json`, and a live native `Needs approval` dialog (`curl -I https://example.com`), **zero hooks fired** (`codex_probe.jsonl` empty/absent).

## 2. Official Codex App Server Protocol Map

- **Hierarchy:** `Thread` (session history) → `Turn` (single user request lifecycle) → `Item` (individual message, file edit, or command execution).
- **Approval Lifecycle:**
  - Server → Client request: `item/commandExecution/requestApproval` (contains `approvalId`, command metadata, working directory, reason).
  - Client → Server response: `accept`, `decline`, or `cancel` keyed by request ID.
  - Resolution broadcast: `serverRequest/resolved` clears prompt state across connected clients.
- **Multi-Client / Observer Model (Official Docs):**
  - App Server supports WebSocket/Unix transports (`--listen ws://...` or `--listen unix://...`).
  - Only clients declaring approval-handling capabilities during initialization receive interactive `item/commandExecution/requestApproval` requests; passive observers can stream `item/started`, `item/delta`, `item/completed` without blocking.
- **Sources:** `codex-docs.com` App Server reference, `openai/codex` (`codex-rs/app-server`), OpenAI developer docs (`chatgpt.com`).

## 3. Critical Distinction: Three Different Integration Models

| Model | Description | Same Existing `ChatGPT.app` GUI Window? | Status |
|---|---|---|---|
| **(a) Poket-launched App Server** | Poket spawns its own `codex app-server --listen ws://127.0.0.1:<port>` | **No** — separate Poket-owned session (different UX) | `SUPPORTED_DOCUMENTED` |
| **(b) Attach to existing `ChatGPT.app` managed daemon (`PID 8708`)** | External client connects to app-managed `unix://` socket | **Potentially Yes** | **`UNPROVEN_REQUIRES_AUTHORIZED_EXPERIMENT`** |
| **(c) Workspace-local `.codex/hooks.json`** | Hook script intercepts `PermissionRequest` / `PreToolUse` | Tested on `ChatGPT.app 26.1218.51550` | **`GUI_HOOK_NOT_FIRED_WITH_PERMISSION_DIALOG`** |

## 4. Explicit Unknowns

- Whether `ChatGPT.app`'s `--managed-daemon` socket enforces private peer auth/ACL blocking external clients.
- Whether `ChatGPT.app` routes approvals exclusively over its private `stdio://` child (`PID 19970`) rather than exposing them to secondary clients on `PID 8708`.
- Whether resolving an approval from a second client properly emits `serverRequest/resolved` and updates the native `ChatGPT.app` UI cleanly without desyncing thread state.

## 5. Smallest Separately Authorized Future Experiment

1. **Do NOT modify `ChatGPT.app`, `~/.codex/`, or existing threads.**
2. First test **(a)** — spawn a disposable loopback `codex app-server --listen ws://127.0.0.1:<ephemeral>` client in isolation to verify `item/commandExecution/requestApproval` → Poket Pixel Approve/Deny → `serverRequest/resolved` (proves protocol adapter safely).
3. Only with **separate explicit authorization**, inspect socket path permissions of `PID 8708` read-only and test whether a read-only observer handshake is permitted or rejected by the managed daemon.
