# B02 Live Permission Acceptance Report

**Date:** 2026-12-22  
**Physical Device:** `Google Pixel 10 Pro Fold` (`<PIXEL_10_PRO_FOLD_SERIAL_REDACTED>`, Android **`17` / API `37`**, `arm64-v8a`, `132 GB` free)  
**Transport:** USB `adb reverse tcp:8000 tcp:8000` (`UsbFfs`) → loopback `127.0.0.1:8000`  
**APK SHA-256:** `a8c219a6e339aa4905a886ed2c108339aa432a8c55286d710d0941a5d102fdf4`  
**Sandbox:** `/tmp/poket_b02_sandbox` (global `~/.codex` and `~/.gemini` untouched)

## Separate Provider Verdicts

| Provider | Version | Verdict |
|---|---|---|
| **Codex CLI** | `codex-cli 0.167.0` | **`PASS` (LIVE PHYSICAL-PHONE `APPROVE → DENY → APPROVE`)** |
| **Antigravity (`agy`)** | `1.5.30` | **`PASS` (LIVE PHYSICAL-PHONE `APPROVE → DENY → APPROVE`)** *(workspace-local `.agents/hooks.json` `PreToolUse` invoked natively with no trust bypass; global `~/.gemini/config/hooks.json` untouched)* |

## Phase 1 — Live Codex Results (Founder Physical Taps on Pixel 10 Pro Fold)

| Round | Action | `approval_id` | Review Fingerprint | Elapsed | Marker Result | Duplicate Replay |
|---|---|---|---|---|---|---|
| Round 0 (bonus timeout) | No tap (5m) | `approval_2b8d7256e454` | `sha256:review-v1:d60c16db...` | `320.5s` | `EXPIRED` — marker **`false`** | — |
| **Round 1** | **Approve (phone tap)** | `approval_77483032569f` | `sha256:review-v1:7abf7e5a...` | `54.62s` | `/tmp/b02_live_marker_r1_approve.txt` **`true`** | **`HTTP 409`** |
| **Round 2** | **Deny (phone tap)** | `approval_3d280812558a` | `sha256:review-v1:c55b197e...` | `55.65s` | `/tmp/b02_live_marker_r2_deny.txt` **`false`** | **`HTTP 409`** |
| **Round 3** | **Approve (phone tap)** | `approval_cc3fae34a167` | `sha256:review-v1:55347764...` | `53.32s` | `/tmp/b02_live_marker_r3_approve.txt` **`true`** | **`HTTP 409`** |

## Phase 2 — Live Antigravity (`agy 1.5.30`) Results (Founder Physical Taps on Pixel 10 Pro Fold)

- **Native interception verified:** Workspace-local `/tmp/poket_b02_sandbox/.agents/hooks.json` (`PreToolUse`) invoked `integrations/antigravity/aixion_pre_tool_hook.py` natively with **zero** trust bypass and **zero** changes to global `~/.gemini/config/hooks.json` (`{}`).
- **Minimal defect fixed:** `integrations/antigravity/aixion_pre_tool_hook.py::_configuration()` previously stripped `legacy_mode` and optional scope-contract fields from the owner-only private config file (causing `UNCLASSIFIED_TASK_DENIED`, identical to the prior Codex fix). Updated to pass through `legacy_mode`, `scope_governed`, `scope_contract_path`, `scope_contract_sha256`, and `task_id` **only** from the owner-only private config file (never from environment variables or tool arguments).
- **Probe round (fail-closed):** Prior to the fix, `agy 1.5.30` fired `PreToolUse`, received `UNCLASSIFIED_TASK_DENIED`, and kept `/tmp/b02_agy_marker_probe.txt` absent.
- **Disposable agent:** `agent_f45f28ac2b76` (`ANTIGRAVITY`, `project_013c369557d9`, `0600` token & config files, 5 approval actions).

| Round | Action | `approval_id` | Session ID | Elapsed | Marker Result | Duplicate Replay |
|---|---|---|---|---|---|---|
| **Round 1** | **Approve (phone tap)** | `approval_4474088c0801` | `dffa6bc0-61a7-4c43-9da6-de6c435a514a` | `20.7s` | `/tmp/b02_agy_marker_r1_approve.txt` **`true`** (`AGY_B02_R1_APPROVED`) | **`HTTP 409`** |
| **Round 2** | **Deny (phone tap)** | `approval_8f87c3a996b6` | `6b102020-f05b-4eb7-a5b6-87c23151c074` | `30.8s` | `/tmp/b02_agy_marker_r2_deny.txt` **`false`** | **`HTTP 409`** |
| **Round 3** | **Approve (phone tap)** | `approval_39a07059d953` | `407d13b4-cfee-44c2-8195-010ed32b3281` | `35.5s` | `/tmp/b02_agy_marker_r3_approve.txt` **`true`** (`AGY_B02_R3_APPROVED`) | **`HTTP 409`** |

- **Raw `agy 1.5.30` `PreToolUse` events logged:** `4` (`docs/evidence/B02/b02_agy_raw_hooks_sanitized.jsonl`).
- **Sanitized evidence:** `docs/evidence/B02/b02_agy_final_evidence_sanitized.json`.

## Known Limitations Observed
- **No lock-screen push notifications during local USB test:** `POST_NOTIFICATIONS` is granted on `com.aixion.controltower.debug` and `ControlTowerMessagingService` (`FirebaseMessagingService`) is implemented, but the disposable local USB backend has no `AIXION_FCM_PROJECT_ID` / Firebase service account configured, so no FCM pushes are sent. There is no local polling notification fallback when FCM is unconfigured.
- **Pre-existing Antigravity unit test fixture gap:** `integrations/antigravity/test_antigravity_hook_cli.py` uses an env-only `_test_environment()` fixture without `legacy_mode: true` in a private config file, causing 61/133 tests to fail closed with `UNCLASSIFIED_TASK_DENIED` (same fail-closed transition seen before the Codex fixture update). Left untouched in this bounded B02 acceptance commit.

## Security Verification
- **Raw `codex-cli 0.167.0` `PermissionRequest` events logged:** `4` (`/tmp/poket_b02_usb/b02_codex_raw_hooks.jsonl`).
- **Duplicate decision replay across all 46 decided approvals:** **`46 / 46` returned `HTTP 409`**.
- **Global configs:** `~/.codex` and `~/.gemini` untouched; `--dangerously-bypass-hook-trust` used solely in disposable sandbox.
- **No merges, deployments, or `docs/build-scope.json` changes performed.**

## Evidence Files (`/tmp/poket_b02_usb/`)
- `pixel_10_pro_fold_home_clean.png` (Forged Dark UI on Pixel 10 Pro Fold showing `Synced` & `All clear`)
- `b02_final_evidence.json`
- `b02_codex_raw_hooks.jsonl`
- `r1_live_result.json`, `r2_live_result.json`, `r3_live_result.json`
- `r1_live_pty.txt`, `r2_live_pty.txt`, `r3_live_pty.txt`
