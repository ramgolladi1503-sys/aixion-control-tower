# Poket P0-M1 v1.50 — Release Candidate Assessment Report

**Date (UTC):** 2026-12-24
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `2be1a5b0ea4c12cd766f538f92edf8181bcdd3d2`)
**Staging Endpoint:** `https://staging-poket.aixionlab.com/` (`HTTP 200`, `SSL=0`, unauth `/approvals` `401`, **NOT 24/7** when Mac sleeps/off).
**Production Isolation:** `~/.cloudflared/config.yml` SHA-256 unchanged (`da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`), `PORT_8000_FREE`, `ZERO_SECRET_FILES_TRACKED`.

## Decisions Summary

- **Track A (Founder Daily Use):** **`CONDITIONAL_GO`**
- **Track B (Second-Mac Private Beta):** **`NO_GO`** (`A3_CLEAN_MAC_PKG=CLEAN_MAC_NOT_RUN`, unsigned `.pkg`)
- **Track C (Public Distribution):** **`BLOCKED`** (no Developer ID signing/notarization, no 24/7 hosted backend, `PK08_HOSTED_CI=PARTIAL_BLOCKED`)

## Verification Executed in v1.50

- **Bridge regression (`pytest bridge/tests/`):** `18/18` passed (live check in `task-7465`).
- **Backend regression (`test_notification_kind_semantics.py` + `test_p0_m1_reliability_security.py`):** `5/5` passed.
- **Android unit tests (cited from v1.49 — zero Android code changed since):** `229/229` passed (`55` suites, APK `0862859e2344becb5751e07a2253d802bf1232c511a190c502beacf36d2e6fa5`).
- **Dev `.pkg` checksum verified on disk:** `bd361a7c24de0909bb78985ac330142f1ba386cce23c2f33749e77d21d042cc8`.

## Key Risks

- **High:** Mac sleep/power-off makes single-Mac staging unreachable (Track A operational limit; Track C blocker).
- **High:** Unsigned `.pkg` triggers Gatekeeper warnings and blocks public distribution (Track B/C).
- **Medium:** `A3_CLEAN_MAC_PKG` untested on a separate clean Mac/VM (Track B blocker).
- **Medium:** `PK08_HOSTED_CI=PARTIAL_BLOCKED` prevents automated PR CI gating (Track C blocker).
