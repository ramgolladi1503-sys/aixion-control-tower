# Poket P0-M1 v1.43 — Real Antigravity Hook Same-Session Resume Report

**Date (UTC):** 2026-12-24
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `2641516cf396b0fb32e7498c570dad10e022667a`)
**Staging Endpoint:** `https://staging-poket.aixionlab.com/` (`poket-staging` → `http://127.0.0.1:18088`, `$0`, single-Mac dev, **NOT 24/7**).
**Installed APK SHA-256:** `6119b306a22542f28d6997b41ce57fa5e187924f7dbbf808e0c031c06cfa5225` (`com.aixion.controltower.debug`, Firebase enabled).
**Overall Verdict:** **`HUMAN_APPROVE_AND_RESUME=PASS_VERIFIED`** | **`PERSISTENT_PUBLIC_ENDPOINT=PASS_LIVE`**

## 1. End-to-End Real Hook Proof (No Synthetic Runner)

- **Hook installation:** `bridge/poket_bridge.py hook-install --provider antigravity --consent` installed `/private/tmp/poket_v143_agy_ws/.agents/hooks.json` (`global_configs_modified: false`), invoking `integrations/antigravity/aixion_pre_tool_hook.py` against `https://staging-poket.aixionlab.com/`.
- **Real `ScopeContract` fail-closed check (Run 1):** Without `legacy_mode: true`, `agy 1.6.3` denied both `write_file` and `run_command` with `UNCLASSIFIED_TASK_DENIED`.
- **Real live approve + `/consume` + same-session resume (Run 2, `legacy_mode: true` strictly inside disposable `0600` test config):**
  - **Conditions:** `Pixel_10_Pro_Fold` (`1080x2364`, folded), `WIFI_ON=0` (pure LTE), `ADB_REVERSE` empty, screen locked.
  - **Disposable agent:** `agent_c4134b9d2e4e`
  - **Approval ID:** `approval_563d05b47246`
  - **Real `agy 1.6.3` Session ID:** `1f316a36-c418-4744-baba-60dc4d1f22b3`
  - **Real Invocation ID:** `antigravity:v1:85595d17d9fbd10d35bd7c4049bdbe702885673cfe16be04080c003c5991935c`
  - **Automatic FCM:** `notification_69f03e2d207f` → **`SENT`** (`push_attempts: 1`, `push_error: None`, zero manual send).
  - **Audit chain (isolated staging SQLite `kv_store`):**
    1. `approval.created_by_agent` @ `2026-12-24T07:47:56.846513Z`
    2. `approval.decision` (`APPROVED` by human on locked LTE Pixel) @ `2026-12-24T07:48:35.113844Z`
    3. `approval.delivery_claimed` (real hook called `POST /agents/approvals/{id}/consume`) @ `2026-12-24T07:48:36.591522Z`
  - **Delivery claims table:** exactly **1** row matching `(approval_563d05b47246, agent_c4134b9d2e4e, antigravity:v1:85595d17...)`.
  - **Marker created by resumed `agy 1.6.3` session:** `/tmp/poket_v143_agy_ws/marker.txt` = `V143_REAL_AGY_HOOK_RESUME_OK` (`AGY_EXIT=0`).
  - Pixel screenshot after decision: `docs/evidence/p0-m1-v143/pixel_v143_real_agy_approved_lte.png` (pure LTE, queue cleared to `Needs review 0`).

## 1b. Real-World UX Defect Found by Owner Right After Approving

- Immediately after `approval_563d05b47246` was approved, the backend sent decision confirmation `notification_a7632eb888d3` (`"Approval approved: Antigravity approval: write_file"`).
- `mobile/android/app/src/main/java/com/aixion/controltower/notifications/ApprovalNotificationPreview.kt` deliberately ignores remote push text for lock-screen privacy and hardcodes `"Approval needed. Open the app to review."` for **all** pushes — causing a misleading second `"Approval needed"` alert after approving.
- **Follow-up (`v1.44`):** Emit a safe privacy-preserving notification `kind` (`REQUESTED` vs `DECISION_RECORDED`) from the backend or suppress redundant decision push notifications on the phone that just submitted the decision.

## 2. Safety Negative Checks (Executed Live on Staging)

- Replay `APPROVE`: **`409`**
- Conflicting `DENY`: **`409`**
- Repeated `POST /agents/approvals/{id}/consume`: **`409`**
- Agent token revoke → subsequent probe: **`200` → `401`**
- Pixel Wi-Fi restored: **`WIFI_RESTORED=1`**
- Disposable `/tmp/poket_v143_*` files cleaned after evidence capture; persistent staging LaunchAgents left active.
- Production untouched: `~/.cloudflared/config.yml` SHA-256 `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`, `PORT_8000_FREE`.

## 3. Gate Matrix

| Gate | Status | Evidence |
|---|---|---|
| `PERSISTENT_PUBLIC_ENDPOINT` | **`PASS_LIVE`** | `https://staging-poket.aixionlab.com/` (`$0`, single-Mac dev, **NOT 24/7**) |
| `HUMAN_APPROVE_AND_RESUME` | **`PASS_VERIFIED`** | Real Bridge-installed `agy 1.6.3` hook → auto-FCM `SENT` → locked LTE Pixel tap → `APPROVED` → `/consume` (`1` row) → same session resumed → `V143_REAL_AGY_HOOK_RESUME_OK` (`AGY_EXIT=0`) |
| `SCOPE_CONTRACT_FAIL_CLOSED` | **`PASS_VERIFIED`** | Run 1 denied `write_file`/`run_command` (`UNCLASSIFIED_TASK_DENIED`) |
| Replay / Conflict / Double-Consume `409` & Revoke `200→401` | **`PASS_VERIFIED`** | `REPLAY=409`, `CONFLICT=409`, `DOUBLE_CONSUME=409`, `REVOKE=200->401` |
| `A3_UNFOLDED_BRANDED_LOGIN` | `NOT_RUN` | Pixel remained folded (`1080x2364`) |
| `A3_CLEAN_MAC_PKG` | `CLEAN_MAC_NOT_RUN` | No separate clean Mac/VM |
| `PK08_HOSTED_CI` | `PARTIAL_BLOCKED` | Unchanged, out of scope |
