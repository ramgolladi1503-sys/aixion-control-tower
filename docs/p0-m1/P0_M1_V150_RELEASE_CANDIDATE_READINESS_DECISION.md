# Poket P0-M1 v1.50 — Release Candidate Readiness Decision

**Date (UTC):** 2026-12-24
**Branch:** `feat/poket-p0-m1-remote-control-tower` @ `2be1a5b0ea4c12cd766f538f92edf8181bcdd3d2`
**Additional Infrastructure Spend:** `$0`

## Executive Decision Table (3 Separate Tracks)

| Track | Decision | Rationale | Primary Remaining Blocker(s) |
|---|---|---|---|
| **A — Founder Daily Use** (this Mac + Pixel 10 Pro Fold) | **`CONDITIONAL_GO`** | All core product flows verified live over `https://staging-poket.aixionlab.com/`: LaunchAgents, TLS, Bridge `CONNECTED`, real `agy 1.6.3` hook → auto-FCM → LTE tap → `/consume` → resume (`V143_REAL_AGY_HOOK_RESUME_OK`), `6/6` failure injection, live `notification_kind`, unfolded `2076 x 2152` UI, B2-A auto-clear & B2-C `401` preservation, `_NoRedirectHandler`. | Single-Mac availability (**NOT 24/7** when Mac sleeps/off); use `docs/p0-m1/PERSISTENT_STAGING_CONNECTIVITY_RUNBOOK.md` for recovery. |
| **B — Second-Mac Private Beta** | **`NO_GO` (until tested)** | Reproducible dev `.pkg` (`bd361a7c...`) now bundles `connectivity.py` and passed standalone payload smoke test (`empty PYTHONPATH`, `CONNECTED 200`), but has never been installed on a separate clean Mac/VM. | `A3_CLEAN_MAC_PKG=CLEAN_MAC_NOT_RUN`; `.pkg` is unsigned/unnotarized (`NO_DEVELOPER_ID_IDENTITY`). |
| **C — Public Distribution** | **`BLOCKED`** | Production release prerequisites are unmet. | No Developer ID signing or Apple notarization; no 24/7 hosted relay/backend; `PK08_HOSTED_CI=PARTIAL_BLOCKED`; no formal external security audit, SLA, or support process. |

## Evidence-to-Claim Matrix

| Milestone | Scope | Evidence Type | Result | Key Artifact / Commit |
|---|---|---|---|---|
| **v1.42** | Staging HTTPS, auto-FCM, active `15s` heartbeat, human LTE Approve, footer `409` UX fix | Live Pixel LTE + unit | `PASS_LIVE` / `PASS_VERIFIED` | `2641516` (`approval_8452f177678e`) |
| **v1.43** | Real Bridge-installed `agy 1.6.3` hook → auto-FCM → LTE tap → `/consume` → same-session resume | Live Pixel LTE + real `agy` | **`PASS_VERIFIED`** | `c70bdc1` (`approval_563d05b47246`, `V143_REAL_AGY_HOOK_RESUME_OK`) |
| **v1.44** | Unfolded `2076 x 2152` UI + `notification_kind` backend/Android fix | Live Pixel unfolded + unit | **`PASS_VERIFIED`** / `PASS_TESTED` | `738fba7` (`pixel_v144_unfolded_branded_login.png`) |
| **v1.45** | Failure injection (`S1`–`S6`: backend restart, tunnel restart, expired lease, revoke, replay, post-terminal HB) | Live staging FI | **`PASS_VERIFIED`** (`6/6`) | `2099126` (`p0_m1_v145_evidence_manifest.json`) |
| **v1.46** | Live `APPROVAL_REQUIRED` / `DECISION_CONFIRMED` copy on Pixel + B1 LTE ↔ Wi-Fi | Live Pixel `dumpsys` | **`PASS_VERIFIED`** | `5add0c6` (`approval_dc62ce7353c3`) |
| **v1.47** | Fixed missing `connectivity.py` in `.pkg`; standalone payload smoke test (`CONNECTED 200`) | Packaging + isolated payload | **`PASS`** (`CLEAN_MAC_NOT_RUN`) | `68a3f3b` (`bd361a7c...`) |
| **v1.48** | `_NoRedirectHandler` redirect-credential guard, `0700`/`0600` modes, `401` checks | Security test + audit | **`PASS_BOUNDED`** | `67ea893` (`18/18` Bridge tests) |
| **v1.49** | `ACCESS_NETWORK_STATE` + lifecycle-safe `NetworkCallback` auto-clear; live B2-A & B2-C | Live Pixel + unit | **`PASS_VERIFIED`** (B2-A/B2-C scope) | `2be1a5b` (`229/229` Android tests) |

## Next Single Recommended Execution Milestone

**Run `docs/p0-m1/P0_M1_V150_SECOND_MAC_OPERATOR_CHECKLIST.md` on a separate clean Mac/macOS VM** to unblock Track B (`A3_CLEAN_MAC_PKG`).
