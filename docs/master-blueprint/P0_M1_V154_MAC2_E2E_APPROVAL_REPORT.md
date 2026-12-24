# Poket P0-M1 v1.54 — Mac 2 Genuine Agent Approval & Clean-Mac Package Acceptance Report

- **Date (UTC):** `2026-12-24` (local IST `2026-12-25 00:44–00:48`)
- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private)
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Baseline commit:** `bbd38397d8f0ccf2b5d103ea8850956231251167` (v1.53)
- **Staging endpoint:** `https://staging-poket.aixionlab.com/` (Mac 1 backend `127.0.0.1:18088`, single-Mac availability, **NOT 24/7**)
- **Second Mac (clean test subject):** `Madhuris-MacBook-Air.local` (`arm64`, `macOS 27.0.1 (26A434)`), pinned ED25519 host key `SHA256:DQIIaY0uFmQpMUQPeZGdt+4PD76zV/kN1T+Zf6Yc1Sg`
- **Installed Bridge package:** `com.aixion.poketbridge.dev` `0.2.0` (`PoketBridge-0.2.0-dev-unsigned-arm64.pkg`, SHA-256 `61998bdea954fc126026c584a81e38dd4b1ba09dad2ade33e1015be04aef9fd3`, bundled CPython `3.12.16`, zero Homebrew/host Python deps)
- **Official agent CLI:** `/Users/madhu/.local/bin/agy` `1.6.4` (SHA-256 `13582618a5470511c1fdecfb77f725757076785defb807e6803a06413e43f926`)
- **Mobile device:** Physical Pixel 10 Pro Fold (`com.aixion.controltower.debug` `0.1.0`, cellular LTE, `Wi-Fi is disabled`)

## Gate Verdict Summary

| Gate | Status | Notes |
|---|---|---|
| `MAC2_CLEAN_INSTALL` | **`PASS_VERIFIED`** | Preserved from v1.52 (`com.aixion.poketbridge.dev` `0.2.0`) |
| `MAC2_NO_EXTERNAL_PYTHON` | **`PASS_VERIFIED`** | Bundled CPython `3.12.16` executed hook directly |
| `MAC2_STAGING_CONNECTIVITY` | **`PASS_VERIFIED`** | `GET /agents/identity` `200`, live approval & consume over HTTPS |
| `MAC2_AGENT_DETECTION` | **`PASS_VERIFIED`** | Official `agy 1.6.4` detected & used |
| `FCM_REGISTRATION_RECOVERY` | **`PASS_VERIFIED`** | Root cause: stale pre-update tokens (`FCM_ERROR_404`). Fixed via Pixel cellular re-login → `device_4039c92a884a` (`token_sha256_prefix12: feb4bb58160e`) |
| `MAC2_GENUINE_AGENT_APPROVAL_AND_RESUME` | **`PASS_VERIFIED`** | Real `agy 1.6.4` hook → `approval_0baa0f2a0c92` → FCM `SENT` → Pixel LTE human Approve → `/consume` (`1` row) → same-session resume → exact `marker.txt` |
| `MAC2_REPLAY_CONFLICT_NEGATIVE` | **`PASS_VERIFIED`** | Replay `409`, conflict `409`, double-consume `409` |
| `MAC2_REVOCATION_AND_RESTORE` | **`PASS_VERIFIED`** | `POST /agents/agent_837b3b8fbe1a/token/revoke` `200` → `GET /agents/identity` `401`; `poket-bridge uninstall` `deleted_empty`; `/tmp/poket_v154_mac2_sec` `ABSENT`; 5/5 global configs `ABSENT` |
| **`A3_CLEAN_MAC_PKG`** | **`PASS_VERIFIED`** | All clean-Mac package + E2E + revocation + rollback gates verified |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** | Unchanged (GitHub-hosted PR CI remains separately blocked) |
| Public distribution | **`BLOCKED`** | Requires Developer ID signing, notarization, 24/7 hosting, CI |

## Traceable End-to-End Evidence Chain (Zero Secrets)

1. **Fresh Mac 2 pairing (`POST /agents/pairing-codes` → `/redeem` → `/status` → `GET /agents/identity`):**
   - `pairing_id`: `pair_39aa4c7c3fb6`
   - `agent_id`: `agent_837b3b8fbe1a`
   - `project_id`: `project_0089f2520e91`
   - `workspace_id`: `workspace_d984ce3dc264`
   - Temporary disposable config exception: `legacy_mode: true` in `/tmp/poket_v154_mac2_sec/antigravity.json` (`0600`, inside `0700` dir); **deleted** in cleanup.
2. **Workspace-local hook install:**
   - `/private/tmp/poket_v153_mac2_ws/.agents/hooks.json` (`PRE_HOOK=ABSENT`, `global_configs_modified: false`)
   - Invoked `/usr/local/poket-bridge/runtime/bin/python3 /usr/local/poket-bridge/integrations/antigravity/aixion_pre_tool_hook.py` with `SSL_CERT_FILE=/etc/ssl/cert.pem`.
3. **Prior failed attempts (preserved honestly):**
   - `approval_cf1ec2cdf433` (`run_command`, `2026-12-24T18:35:40.737521Z`) → `notification_00d6592e573f` `FAILED` (`FCM_ERROR_404 | FCM_ERROR_404`) → `EXPIRED` → fail-closed `deny`.
   - `approval_d4a01bcc3d16` (`write_file`, `2026-12-24T18:45:48.345695Z`) → `notification_122779672d8a` `FAILED` (`FCM_ERROR_404 | FCM_ERROR_404`) → `EXPIRED` → fail-closed `deny`.
   - Root cause: Pixel had updated `com.aixion.controltower.debug` at `16:23 IST` (`10:53 UTC`) without re-registering FCM (`AuthRepository.kt:126` registers on login). Android `google-services.json` and staging `firebase-sa.json` both matched `poket-control-tower` (`886186761513`).
   - Fix: Operator logged out, disabled Wi-Fi (`Wi-Fi is disabled`, active default net `MOBILE[LTE]`), and signed back in → fresh `device_4039c92a884a` (`created_at: 2026-12-24T19:06:26.979979Z`, `token_sha256_prefix12: feb4bb58160e`).
4. **Live genuine Mac 2 `write_file` acceptance run:**
   - Mac 2 `agy 1.6.4` log: `/Users/madhu/.gemini/antigravity-cli/log/cli-20261225_004408.log`
   - Originating session (`cascade_id`): `200d8849-6936-4ad0-bee8-3a2258b4091c` (`trajectory_id`: `e566b573-6c2f-4693-8cde-8b4306b54ff0`)
   - `approval_id`: `approval_0baa0f2a0c92` (`Antigravity approval: write_file`)
   - `source_invocation_id`: `antigravity:v1:ff1f6f90cc1606bace71f9929db267cb1f4079483c038af0665e4fec5555b0fe`
   - Created: `2026-12-24T19:14:19.493483Z` (`audit_0d2b3de0e38b`)
   - Lease heartbeat alive at: `2026-12-24T19:16:01.684537+00:00` (expires `2026-12-24T19:17:01.684537+00:00`)
   - `APPROVAL_REQUIRED` push: `notification_3fd057d69035`, `push_status: SENT`, `push_attempts: 1`, `push_error: PARTIAL_DELIVERY` (delivered to fresh `device_4039c92a884a`; 2 stale pre-update tokens returned 404).
   - Human Pixel LTE decision: `audit_b344b68015ad` (`approval.decision`), `actor: owner_email_redacted`, `decision: approve`, `reason: "Approved from mobile detail review."`, `previous_status: PENDING_REVIEW` → `new_status: APPROVED`, `approved_payload_hash == reviewed_payload_hash == "sha256:v2:0c2d42006172b80fd5d8e179b0f8e43bd3dbb7add841562ee963bdf1a151f1dd"`, at `2026-12-24T19:16:09.528429Z`.
   - `DECISION_CONFIRMED` push: `notification_2bc6fcc6f869`, `push_status: SENT`, `push_attempts: 1`, `push_error: PARTIAL_DELIVERY`.
   - One-time consume: `audit_41705bd87c8e` (`approval.delivery_claimed`), `approval_delivery_claims` row count **`1`**, claimed at `2026-12-24T19:16:10.622105+00:00`.
   - Hook terminal decision in Mac 2 log: `correlation_id: e87384aef0a4a2c7`, `approval_id: approval_0baa0f2a0c92`, `decision: "auto_approve"` at `00:46:10.771 IST` (`19:16:10.771Z`); stream exited cleanly at `00:46:13.383 IST`.
   - Marker file `/tmp/poket_v153_mac2_ws/marker.txt`: exact content `V154_MAC2_CLEAN_RESUME_OK` (`25` bytes), SHA-256 `a487fae0997aaee444a1bbd86388c74da8695f195336e78487440999b5fac9c7`.
5. **Negative checks & revocation:**
   - Replay `POST /approvals/approval_0baa0f2a0c92/decision` (`approve`): **`409`**
   - Conflict `POST /approvals/approval_0baa0f2a0c92/decision` (`deny`): **`409`**
   - Double-consume `POST /agents/approvals/approval_0baa0f2a0c92/consume`: **`409`**
   - Pre-revoke `GET /agents/identity`: **`200`**
   - `POST /agents/agent_837b3b8fbe1a/token/revoke`: **`200`**
   - Post-revoke `GET /agents/identity`: **`401`**
6. **Cleanup & production isolation:**
   - `/usr/local/bin/poket-bridge uninstall --workspace /tmp/poket_v153_mac2_ws`: `status: "uninstalled"`, `action: "deleted_empty"`, `removed: true`, `global_configs_modified: false`.
   - `/tmp/poket_v154_mac2_sec`: **`ABSENT`**.
   - `/tmp/poket_v153_mac2_ws/.agents/hooks.json`: **`ABSENT`**.
   - All 5 global configs on Mac 2 (`~/.codex/hooks.json`, `~/.codex/config.toml`, `~/.gemini/config/hooks.json`, `~/.gemini/antigravity/hooks.json`, `~/.agents/hooks.json`): **`ABSENT`**.
   - Mac 1 `~/.cloudflared/config.yml` SHA-256 unchanged: `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`; `PORT_8000_FREE`; staging `/health` `200`.

## Notable Platform Findings
- **macOS SSH Keychain isolation:** Non-interactive SSH (`SSH_TTY=unset`) on Mac 2 cannot access `login.keychain-db` (`User interaction is not allowed.`), so `agy` CLI authentication works in Mac 2's interactive GUI Terminal but not over headless SSH.
- **Android FCM token refresh:** `PushDeviceRegistrationRepository.registerCurrentDevice()` runs on login (`AuthRepository.kt:126`) and in `NotificationPermissionPanel.kt:111`. Reinstalling the debug APK without re-signing in leaves old tokens (`FCM_ERROR_404`). Consider refreshing FCM token on foreground session resume in a future hardening slice.
- **Staging stale device cleanup:** The two old pre-update `device_registration` rows (`device_f8f5907ece46`, `device_2e62f7d9acbb`) remain registered and cause `PARTIAL_DELIVERY` on push until pruned or unregistered.
