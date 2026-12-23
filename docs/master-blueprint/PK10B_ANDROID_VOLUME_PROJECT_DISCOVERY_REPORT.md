# Poket — PK-10B Mounted-Volume Discovery + Android Project Proposals Report

**Date:** 2026-12-23 (IST) / 2026-12-23T16:04Z  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `df5e32f0d84238cde0358107cecf420f1c36662b`  
**PK10B_STATUS:** **`PASS_LIVE_PIXEL_DISCOVERY`** *(real mounted `/Volumes/TradeBot` exFAT volume scanned read-only alongside `/Users/madhuram/AixionLab` and `/Users/madhuram/Documents/ACT`; **13** real project proposals displayed on the physical **Pixel 10 Pro Fold**; founder personally **confirmed 9** and **rejected 4** via real UI taps with **13** durable audit events).*  
**Explicitly OPEN deferred safety/CI gates:**
- **PK-09D pending-hook TIMEOUT fail-closed proof:** **`OPEN_UNVERIFIED`**
- **PK-08 GitHub-hosted PR CI:** **`PARTIAL_BLOCKED`** (all repos private, `$0` spend)

---

## 1. Mounted Volume Evidence

- `ls -1 /Volumes` → `Macintosh HD`, `Recovery`, **`TradeBot`**
- `mount | grep /Volumes` → `/dev/disk4s1 on /Volumes/TradeBot (exfat, local, nodev, nosuid, noowners, noatime, fskit)`
- **Allowlisted roots scanned strictly read-only:** `["/Users/madhuram/AixionLab", "/Users/madhuram/Documents/ACT", "/Volumes/TradeBot"]` (`max_depth=2`, `max_entries=500`, `272` dirs scanned, `0` skipped, zero repo/provider files modified).

## 2. Real Bugs Caught & Fixed During Live Acceptance

1. **Relative `--git-common-dir` bug (`integrations/project_discovery.py`):** On local repos without `origin`, `os.path.realpath(".git")` resolved relative to the backend CWD instead of the repository `toplevel`, collapsing `Mahabharata` and `Loreverse-Recovery-Backup-20261219` onto one hash. Fixed with `if not os.path.isabs(common_dir): common_dir = os.path.join(toplevel, common_dir)`.
2. **Dialog trap on Pixel (`DiscoveredProjectsPanel.kt`):** Confirm/Cancel stayed disabled during the post-confirm refresh. Fixed by closing `pendingConfirm = null` immediately on confirm, keeping **Cancel** always enabled, and keying `LaunchedEffect(Unit)` with stable `remember { ApiClient.create(...) }`.

## 3. Automated Tests & Build

- **Backend regressions:** `pytest -q tests/test_project_discovery.py tests/test_handoff_routes.py tests/test_handoff_envelope.py tests/*pairing* tests/*delivery* tests/*governed* tests/*context* tests/*agent_auth*` → **`70 passed, 24 skipped, 1 warning in 5.94s`** (`24` skipped = PostgreSQL-only tests without `AIXION_DATABASE_URL`).
- **Android unit tests (`testDebugUnitTest`, OpenJDK 17, isolated `GRADLE_USER_HOME`):** **`54 suites / 220 tests / 0 failures / 0 errors / 0 skipped`**.
- **Final APK SHA-256:** **`3728b85f9b0502e5df78e840c559b48c803e34653252768944202924c1c44a9d`**.

## 4. Real Physical Pixel Owner Decisions (`127.0.0.1:18088`, zero ADB tap on Confirm/Reject)

**Confirmed (9):**
- `poket` (`github.com/ramgolladi1503-sys/aixion-control-tower`, **`18` worktrees** across Mac + `/Volumes/TradeBot`) — `dev_940f747d7887`
- `Mahabharata` (`local:repo_b72eddf1c7ff`, `/Volumes/TradeBot/Mahabharatam/Mahabharata`, branch `research`) — `dev_be18c5b09b39`
- `Loriverse` (`github.com/ramgolladi1503-sys/loreverse`) — `dev_78864a17502e`
- `Loreverse-Recovery-Backup-20261219` (`local:repo_b1e51b5490b3`) — `dev_e35c08881369`
- `rbfn-optionmate-research-pr` (`github.com/ramgolladi1503-sys/tradebot`) — `dev_f26ed0c6fce0`
- `aixion-agent-os` (`github.com/ramgolladi1503-sys/aixion-agent-os`) — `dev_9e2a1b3cd9c8`
- `KBA-snapshot` (`github.com/ramgolladi1503-sys/kba`) — `dev_74333931f328`
- `marvel` (`github.com/ramgolladi1503-sys/marvel`) — `dev_ee13eaf3d7c2`
- `poket-agile-sandbox` (`local:repo_da1c3bcab606`) — `dev_ea818c9920c2`

**Rejected (4):**
- `aixion-codex-current-head-20261030` (`local:repo_d09d20332cd0`) — `dev_30ff86735556`
- `aixion-engineering-observatory` (`github.com/ramgolladi1503-sys/aixion-engineering-observatory`) — `dev_ff772e54459b`
- `aixion-job-agent-pr1` (`github.com/ramgolladi1503-sys/job-application-agent`) — `dev_b258281c1ba0`
- `aixionlab-demo-showcase-20261031` (`github.com/ramgolladi1503-sys/aixion-lab-website`) — `dev_5060838c3ddc`

**Note on top hero counter (`1 PROJECTS`):** The top counter reflects `GET /projects` (active agent-controlled projects), intentionally separate from `GET /discovery/projects` (confirmed read-only identities). Confirming a discovered project does **not** grant agent control or approve commands.

## 5. Auth, Cleanup & Protected Resources

- Unauthenticated `GET /discovery/projects` → **`401`**. Cross-workspace `403`, feature-flag-off `404` verified in `test_project_discovery.py`.
- Removed `adb reverse tcp:18088` (`adb reverse --list` empty); stopped isolated `uvicorn` (`task-5117`).
- Protected untouched: `main`, `integ/b04-v4-remote`, `docs/build-scope.json`, live B04 `127.0.0.1:8000`, global `~/.codex`/`~/.agents`, DNS, GitHub billing/App permissions.
- **Single smallest next product action:** Add a separate read-only summary chip (e.g. `CONFIRMED: 9`) or an explicit owner-gated **Promote confirmed project to Control Tower** flow so the top `Projects` hero reflects confirmed discovery identities clearly without auto-granting agent access.
