# Poket Master Blueprint Status Register — v1.43 (Append-Only)

**Date (UTC):** 2026-12-24
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `2641516cf396b0fb32e7498c570dad10e022667a`)

## CURRENT AUTHORITY (v1.43)

- **`PERSISTENT_PUBLIC_ENDPOINT`:** **`PASS_LIVE`** (`https://staging-poket.aixionlab.com/`, `$0`, single-Mac dev, **NOT 24/7**).
- **`HUMAN_APPROVE_AND_RESUME`:** **`PASS_VERIFIED`** — Real Bridge-installed `agy 1.6.3` hook (`approval_563d05b47246`, session `1f316a36-c418-4744-baba-60dc4d1f22b3`, invocation `antigravity:v1:85595d17...`) → automatic FCM `SENT` (`notification_69f03e2d207f`, `push_attempts=1`) → locked LTE Pixel tap → `APPROVED` → `/agents/approvals/{id}/consume` (`approval.delivery_claimed`, `1` claim row) → same `agy` session resumed → `marker.txt` = `V143_REAL_AGY_HOOK_RESUME_OK` (`AGY_EXIT=0`).
- **Safety Negatives:** `ScopeContract` fail-closed (`UNCLASSIFIED_TASK_DENIED`), `REPLAY=409`, `CONFLICT=409`, `DOUBLE_CONSUME=409`, `REVOKE=200→401`.
- **Open Gates (NOT relabeled as passed):** `A3_UNFOLDED_BRANDED_LOGIN: NOT_RUN`, `A3_CLEAN_MAC_PKG: CLEAN_MAC_NOT_RUN`, `PK08_HOSTED_CI: PARTIAL_BLOCKED`.
