# Poket v1.56 — Bridge Gap Analysis & Native GUI Test Plan

- **Baseline:** `bb194c3d213c7c4f72a447b1830d87dca055a7b7`
- **Status:** Design & test plan only (no code or config modified in v1.56).

## 1. Current Bridge Gaps (vs Native Desktop Goal)

| Area | Current State (`bridge/poket_bridge.py` & `integrations/`) | Gap to Close |
|---|---|---|
| **Capability Reporting** | `detect_tools()` reports `cli_integration`, `desktop_gui_integration` (hardcoded `unsupported_by_default`), `ide_extension_integration`, `managed_session`. | Add explicit capability flags per detected runtime version (`supports_workspace_hooks`, `gui_verified`, `rpc_server_available`, `event_schema_version`) and detect installed `.app` bundles (`/Applications/Antigravity.app`, `ChatGPT.app`, `Claude.app`) separately from CLIs. |
| **Claude Approval Adapter** | Only `integrations/claude/review_diff.py` (read-only diff review) exists. `_reject_global_config_workspace()` checks `~/.codex` and `~/.gemini`, not `~/.claude` or `~/Library/Application Support/Claude`. | Add a minimal `integrations/claude/aixion_claude_hook.py` adapter (`PreToolUse` / `PermissionRequest`), add `~/.claude` and `~/Library/Application Support/Claude` to forbidden global roots, and add unit tests before any live Claude test. |
| **Normalized Protocol Contract** | Antigravity and Codex hook scripts duplicate HTTP/deadline/heartbeat logic partially (sharing `integrations/aixion_deadline_http.py`). | Standardize a runtime-agnostic approval envelope across adapters: `runtime_kind` (`gui`|`cli`), `app_name`, `app_version`, `hook_event`, `session_id`, `conversation_id`, `invocation_id`, `idempotency_key`, `tool_name`, `redacted_summary`, `deadline_utc`. |
| **GUI Session Identity & Correlation** | Works cleanly for `agy` CLI (`cascade_id` / `conversationId`) and `codex` CLI. | Verify whether native desktop GUIs emit stable `conversationId` / `session_id` fields so Pixel approvals clearly distinguish GUI sessions from CLI sessions and correlate unambiguously on `/consume`. |
| **Redaction & Audit** | Hook payloads avoid secrets; backend stores structured audit events. | Ensure every adapter applies uniform secret redaction (`token`, `api_key`, `Authorization`, env dumps, large file contents) before posting to staging and emits a local non-sensitive correlation log line for GUI diagnostics. |
| **Fail-Closed Expiry & Uninstallation** | `timeout: 960`, fail-closed deny, `poket-bridge uninstall` removes workspace entries cleanly (`deleted_empty` verified on Mac 2). | Preserve identical fail-closed expiry and clean uninstall rollback for every new adapter (including Claude `.claude/settings.json` surgical removal that preserves user-owned entries). |

## 2. Explicit Non-Goals

- **No unsupported UI automation:** Do NOT use macOS Accessibility API clicking, AppleScript synthetic keystrokes, screenshot OCR, or private-memory injection.
- **No global hook modification by default:** All initial GUI proofs must use disposable workspaces and workspace-local hook files only.

## 3. Ordered Minimal Native-GUI Proofs (Future, Separately Authorized)

### Phase 1 (Recommended First): Antigravity Desktop (`Antigravity.app 2.42.0`)
- **Why first:** Reuses the already-proven `integrations/antigravity/aixion_pre_tool_hook.py` (which is `CLI_E2E_VERIFIED` on `agy 1.6.4`), requires **zero** new adapter code to probe, and has the clearest official `.agents/hooks.json` contract.
- **Bounded Proof:**
  1. Create a disposable workspace `/tmp/poket_v156_agy_gui_ws`.
  2. Install workspace-local `.agents/hooks.json` pointing to a fresh, temporary scoped staging agent identity (never modifying `~/.gemini/config/hooks.json`).
  3. Open `/tmp/poket_v156_agy_gui_ws` inside **Antigravity Desktop (`Antigravity.app 2.42.0`)**.
  4. **Test A (Approve):** Trigger harmless `write_file` → `./v156_gui_approve_marker.txt` (`V156_AGY_GUI_APPROVE_OK`). Approve on Pixel LTE. Verify original GUI session resumes, `/consume` recorded, marker created with exact text.
  5. **Test B (Deny):** Trigger harmless `write_file` → `./v156_gui_deny_marker.txt`. Deny on Pixel LTE. Verify original GUI session receives deny decision and marker is **absent**.
  6. **Cleanup:** Revoke temporary agent identity (`401`), uninstall workspace hook, delete temporary secrets, confirm global `~/.gemini/config/hooks.json` untouched.

### Phase 2: Codex / ChatGPT Desktop (`ChatGPT.app 26.1218.51550`)
- **Why second:** Existing `integrations/codex/aixion_permission_request_hook.py` is already tested against `codex-cli 0.180.0`, but `/Applications/Codex.app` is absent and we must verify whether `ChatGPT.app` invokes `.codex/hooks.json` `PermissionRequest` or exposes an attachable `app-server`.
- **Bounded Proof:** Disposable workspace with read-only hook trace first, then harmless approve/deny if GUI triggers the hook.

### Phase 3: Claude Desktop (`Claude.app 19.28495.1`)
- **Why third:** Requires authoring `integrations/claude/aixion_claude_hook.py` first and verifying the split between Claude Desktop **Code tab** (hook-capable) vs **classic chat/MCP** approvals.
- **Bounded Proof:** Unit-test Claude hook adapter → verify on `claude 2.1.221` CLI → then run bounded approve/deny test in `Claude.app` Code tab.
