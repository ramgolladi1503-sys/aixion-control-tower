# Poket v1.56 — Autonomous Operator Workflow

- **Date:** 2026-12-25
- **Implementation:** `bridge/desktop_operator.py` (tests: `bridge/tests/test_desktop_operator.py`)
- **HTTP Transport Fix:** `integrations/aixion_deadline_http.py` (`DEFAULT_USER_AGENT = "PoketBridge/0.2"`)
- **Global Guard Hardening:** `bridge/poket_bridge.py` (`_reject_global_config_workspace` now blocks `~/.codex`, `~/.gemini`, `~/.claude`, and `~/Library/Application Support/Claude`)

## Zero-Manual-Setup UX & Operator Contract

The target UX requires the user **only** to approve/deny a real protected Poket request on their Pixel (or grant a specific authorization). They should never have to create folders, paste test prompts, copy IDs, or type `"done"` / `"approved"`.

## Explicit Runner Modes (No Implicit Escalation)

| Mode | Side Effects | Authorization Required |
|---|---|---|
| `discover` | **Read-only.** Inventories installed `.app` bundles (`Info.plist`), CLIs (`--version`), and global config SHA-256 hashes (never contents). | None |
| `prepare` | Creates an isolated disposable workspace, records created paths and pre-change global config SHA-256 hashes, refuses symlinks and all 4 global config roots. | Local operator invocation |
| `exercise` | Guarded live-test gate. Refuses unless `--live-authorized=<app>` matches `--app`. Enforces `max_attempts=1`. | **Separate explicit live-test authorization per desktop app** |
| `verify` | Records sanitized correlation/decision/audit evidence; validates state transition. | Active `EXERCISING` state |
| `cleanup` | Deletes **only** files recorded in `created_paths` and verifies post-run global config SHA-256 parity. | Safe from `VERIFIED`, `ABORTED`, or `AMBIGUOUS_TIMEOUT` |
| `report` | Emits sanitized JSON summary of run state and evidence. | None |

## Orchestration State Machine

```mermaid
stateDiagram-v2
    [*] --> INIT
    INIT --> DISCOVERED: discover()
    DISCOVERED --> PREPARED: prepare()
    DISCOVERED --> REPORTED: report()
    PREPARED --> EXERCISING: exercise(--live-authorized=app)
    PREPARED --> ABORTED: abort
    PREPARED --> CLEANED: cleanup()
    EXERCISING --> VERIFIED: verify()
    EXERCISING --> AMBIGUOUS_TIMEOUT: mark_ambiguous_timeout()
    EXERCISING --> ABORTED: abort
    AMBIGUOUS_TIMEOUT --> CLEANED: cleanup() (NEVER auto-retry)
    VERIFIED --> CLEANED: cleanup()
    ABORTED --> CLEANED: cleanup()
    CLEANED --> REPORTED: report()
```

## Trust Boundaries & Failure Handling

- **Ambiguous timeouts fail closed without retry:** Once `state == "AMBIGUOUS_TIMEOUT"`, calling `exercise()` raises `OperatorError`.
- **Trusted operator `ScopeContract`:** Never self-declared by an untrusted task; never enables global `legacy_mode=true`.
- **No UI click automation or forged human decisions:** Human Pixel Approve/Deny remains mandatory.
- **Global config protection:** `~/.gemini`, `~/.codex`, `~/.claude`, and `~/Library/Application Support/Claude` are rejected as workspaces in both `bridge/poket_bridge.py` and `bridge/desktop_operator.py`.
