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
| **Antigravity (`agy`)** | `1.5.30` | **`BLOCKED_PROVIDER_CAPABILITY`** *(CLI `--help` exposes no native hook/settings interception flag for live pause/resume; `integrations/antigravity/aixion_pre_tool_hook.py` remains unit-tested only, not claimed as live native B02 pass)* |

## Phase 1 — Live Codex Results (Founder Physical Taps on Pixel 10 Pro Fold)

| Round | Action | `approval_id` | Review Fingerprint | Elapsed | Marker Result | Duplicate Replay |
|---|---|---|---|---|---|---|
| Round 0 (bonus timeout) | No tap (5m) | `approval_2b8d7256e454` | `sha256:review-v1:d60c16db...` | `320.5s` | `EXPIRED` — marker **`false`** | — |
| **Round 1** | **Approve (phone tap)** | `approval_77483032569f` | `sha256:review-v1:7abf7e5a...` | `54.62s` | `/tmp/b02_live_marker_r1_approve.txt` **`true`** | **`HTTP 409`** |
| **Round 2** | **Deny (phone tap)** | `approval_3d280812558a` | `sha256:review-v1:c55b197e...` | `55.65s` | `/tmp/b02_live_marker_r2_deny.txt` **`false`** | **`HTTP 409`** |
| **Round 3** | **Approve (phone tap)** | `approval_cc3fae34a167` | `sha256:review-v1:55347764...` | `53.32s` | `/tmp/b02_live_marker_r3_approve.txt` **`true`** | **`HTTP 409`** |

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
