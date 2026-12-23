# Poket A1 Closure — Real Cellular FCM + Codex Fail-Closed Report

**Date (UTC):** 2026-12-23
**Branch:** `feat/poket-delivery-slice-v1`
**Base Commit:** `86f2e4529c9872fd5ad5491a2170dc2f72336738` (A2 Closure, v1.29)
**A1 Verdict:** **`PARTIAL_BLOCKED`** *(see exact FCM inline-dispatcher gap below; both real end-to-end provider demonstrations and all security/revocation checks PASSED)*

## Executive Summary

On an isolated disposable staging environment (`127.0.0.1:18088` + `https://inductile-saberlike-elfriede.ngrok-free.dev`, disposable SQLite DB, zero touch to live B04 port `8000`, `aixioncontroltower.aixionlab.com`, `~/.cloudflared/config.yml`, `main`, `integ/b04-v4-remote`, or `docs/build-scope.json`), we executed both required A1 closure demonstrations with the physical **Pixel 10 Pro Fold** on **pure cellular** (`wifi_on=0`, `adb reverse --list` empty):

1. **Codex 0.180.0 Native `PermissionRequest` 8s Timeout over Public HTTPS — `PASS`**
2. **Antigravity (`agy`) Genuine Cellular Same-Session Approval & Resume — `PASS`**
3. **Firebase FCM HTTP v1 Push Acceptance & Device Registration — `PASS` (manual dispatch), `BLOCKED_CONFIG_GAP` (automatic inline dispatch)**
   - First APK (`840561fa...`) was missing `processDebugGoogleServices` (built without `-PAIXION_FIREBASE_CONFIG_ENABLED=true`). Rebuilt and installed `app-debug.apk` (`a1b59e0898831757e9acefbf7f7ea9f2b1570dbfbaf0fa593a96924b3e10a8f2`) with `-PAIXION_FIREBASE_CONFIG_ENABLED=true` and `-PAIXION_API_BASE_URL=https://inductile-saberlike-elfriede.ngrok-free.dev/`.
   - Over pure cellular, the Pixel registered live FCM device `device_efd5cadbd58d` (`POST /notifications/devices HTTP/1.1 200 OK`).
   - Because the staging `uvicorn` process ran with `AIXION_PROFILE=test` and **without `AIXION_PUSH_DISPATCH_ENABLED=true`**, `notification_6b722c9b0139` stayed `PENDING` (`push_attempts: 0`) when `approval_728dd1163d9d` was created. The founder honestly reported `"no notification"`.
   - When dispatched via the backend's own `_send_fcm_to_token`, Firebase accepted the HTTP v1 push (`FCM_SEND_RESULT: None`, HTTP 200). No automatic lock-screen banner was independently confirmed by the founder before opening Poket to approve `approval_728dd1163d9d`.
   - Therefore, A1 is truthfully recorded as **`PARTIAL_BLOCKED`** strictly for the automatic inline lock-screen push banner confirmation (`AIXION_PUSH_DISPATCH_ENABLED=true`), while preserving every passing result below.

## Phase 2 — Codex `0.180.0` Native `PermissionRequest` Timeout (Public HTTPS)

- **Endpoint:** `https://inductile-saberlike-elfriede.ngrok-free.dev` (`SSL_CERT_FILE=/etc/ssl/cert.pem`)
- **Agent:** `agent_7d151d523de8` (`CODEX`)
- **CLI:** `codex-cli 0.180.0` (auto-updated from `0.167.0`)
- **Invocation flags:** `--dangerously-bypass-hook-trust --enable hooks -s workspace-write -a on-request -C /tmp/poket_a1c_staging/ws`
  - Key finding: On macOS, `/tmp` is writable inside Codex's `workspace-write` sandbox. Targeting a marker outside `/tmp` (`/Users/madhuram/AixionLab/.poket_a1c_codex_timeout_should_not_exist.txt`) and requesting escalation (`sandbox_permissions=require_escalated`) triggered a real native `PermissionRequest`.
  - Key finding: `codex-cli 0.180.0` requires `--dangerously-bypass-hook-trust` (or persisted trust) for project hooks to execute; this does **not** bypass approvals or sandboxing.
- **Timeout config:** `AIXION_CODEX_APPROVAL_TIMEOUT_SECONDS=8`
- **Emitted approval:** `approval_0f59e049d6a0` (`Codex permission: Bash`)
- **Review fingerprint:** `sha256:review-v1:ffcbf7d2dec25192328a35f04aa53df50f355aa9bfcee7bf4821f0e2dbcf35ec`
- **Created:** `2026-12-23T19:56:23.567115Z`
- **Outcome:** `status = EXPIRED`, hook stderr `{"component":"aixion_approval_hook","provider":"CODEX","event":"terminal_decision","correlation_id":"fe6f3b519fa6df76","approval_id":"approval_0f59e049d6a0","attempt":null,"decision":"deny"}`
- **Protected marker exists:** `False` (`CODEX_MARKER_ABSENT`)
- **Driver note:** Python test driver exited early on `KeyError: 'approval_id'` (API returns `id`), causing `BrokenPipeError` on `stdout.flush()` only; the hook still completed its 8s timeout, transitioned the approval to `EXPIRED`, emitted `decision: "deny"`, and prevented marker creation.
- **Security checks (all passed):**
  - Late `APPROVE` (valid `review_fingerprint`): `409` (`Approval cannot transition from EXPIRED to APPROVED`)
  - Replay `APPROVE` (valid `review_fingerprint`): `409`
  - Conflicting `DENY` (valid `review_fingerprint`): `409` (`Approval cannot transition from EXPIRED to DENIED`)
  - Stale `review_fingerprint`: `409` (`Approval changed after it was reviewed. Reload and review the current request before deciding.`)
  - Missing `review_fingerprint` field name: `409` (`Native tool approvals require the reviewed snapshot fingerprint. Reload and review the request.`)
  - Token revoke (`POST /agents/agent_7d151d523de8/token/revoke`): `200`
  - Post-revoke probe: `401` (`Invalid or expired session`)

## Phase 1 — Antigravity (`agy`) Cellular Approval & Same-Session Resume

- **Device:** Physical Pixel 10 Pro Fold (`wifi_on=0`, `adb reverse --list` empty, pure IPv6 cellular `2402:8100:...`)
- **APK:** `com.aixion.controltower.debug`, SHA-256 `a1b59e0898831757e9acefbf7f7ea9f2b1570dbfbaf0fa593a96924b3e10a8f2`, built with `-PAIXION_FIREBASE_CONFIG_ENABLED=true` and `processDebugGoogleServices` (`values.xml` generated)
- **Registered FCM device:** `device_efd5cadbd58d` (`POST /notifications/devices` `200 OK`, token redacted)
- **Agent:** `agent_d7bcb8ab3d0c` (`ANTIGRAVITY`)
- **Emitted approval:** `approval_728dd1163d9d` (`Antigravity approval: write_file`)
- **Review fingerprint (current):** `sha256:review-v1:31938e1ff707a3d8ba5525a1004e3f45be4ca8749197b535e4aeb9b5d3c184e8`
- **Audit trail:**
  - `audit_06e6ce94966b`: `approval.created_by_agent` at `2026-12-23T20:03:24.055463Z`
  - `audit_8e546ff6e0da`: `approval.decision` at `2026-12-23T20:06:28.998970Z` (founder personally tapped **Approve** on Pixel)
  - `audit_1dee689d20b0`: `approval.delivery_claimed` at `2026-12-23T20:06:30.842242Z`
  - `audit_7684e7093111`: `agent.token_revoked` at `2026-12-23T20:06:46.048844Z`
- **Hook stderr:** `{"component":"aixion_approval_hook","provider":"ANTIGRAVITY","event":"terminal_decision","correlation_id":"218573dfe450bd54","approval_id":"approval_728dd1163d9d","attempt":null,"decision":"auto_approve"}`
- **Same-session resume result:** Marker `/tmp/poket_a1c_staging/markers/agy_a1c_approved_marker.txt` created with exact content `A1C_AGY_SAME_SESSION_OK`; `agy` exited `0` with `DONE`.
- **FCM HTTP v1 push:** `notification_6b722c9b0139` stayed `PENDING` (`push_attempts: 0`) because `AIXION_PUSH_DISPATCH_ENABLED=true` was omitted under `AIXION_PROFILE=test`. Calling `_send_fcm_to_token` directly returned `None` (HTTP 200 accepted by Firebase). Founder reported `"no notification"` before opening Poket to approve.
- **Security checks (all passed):**
  - Replay `APPROVE`: `409` (`Approval cannot transition from APPROVED to APPROVED`)
  - Conflicting `DENY`: `409` (`Approval cannot transition from APPROVED to DENIED`)
  - Token revoke (`POST /agents/agent_d7bcb8ab3d0c/token/revoke`): `200`
  - Post-revoke probe: `401` (`Invalid or expired session`)

## Isolation & Cleanup Verification

- `ngrok` (`task-5905`) and isolated `uvicorn` (`task-5907`) killed.
- `/tmp/poket_a1c_staging` removed.
- `PORT_18088_FREE` and `PORT_8000_FREE`.
- `NO_CLOUDFLARED_RUNNING`.
- `~/.cloudflared/config.yml` SHA-256 unchanged: `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`.
- `adb reverse --list` empty.
- Pixel Wi-Fi restored (`svc wifi enable`).
- `CODEX_MARKER_ABSENT` (`/Users/madhuram/AixionLab/.poket_a1c_codex_timeout_should_not_exist.txt`).
- Zero production files, secrets, tokens, or credentials committed.

## Exact Remaining Step to Close A1 (`PASS_VERIFIED`)

Re-run one short cellular approval with `AIXION_PUSH_DISPATCH_ENABLED=true` (and `AIXION_OUTBOX_DISPATCH_MODE=inline`) on the isolated staging backend while the Pixel is locked (`wifi_on=0`, zero `adb reverse`), confirming:
1. `notification_*` automatically transitions from `PENDING` → `SENT` without manual dispatch.
2. Founder confirms the lock-screen notification banner arrived automatically before opening Poket.
