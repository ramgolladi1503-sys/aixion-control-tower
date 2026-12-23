# Poket — PK-10C Unified Projects Overview & Read-Only Project Detail Report

**Date:** 2026-12-23 (IST) / 2026-12-23T16:17Z  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `24348832419b8e37d794502584201bfcf25d02f4`  
**PK10C_STATUS:** **`PASS_LIVE_PIXEL_PROJECT_OVERVIEW`** *(physical **Pixel 10 Pro Fold** verified independent **`ACTIVE: 1`** and **`CONFIRMED: 9`** counters, **18 grouped worktrees** under `poket`, local-only **`Mahabharata`**, and read-only project detail cards with zero execution/promotion controls).*  
**Explicitly OPEN deferred safety/CI gates:**
- **PK-09D pending-hook TIMEOUT fail-closed proof:** **`OPEN_UNVERIFIED`**
- **PK-08 GitHub-hosted PR CI:** **`PARTIAL_BLOCKED`** (all repos private, `$0` spend)

---

## 1. Implementation Summary (Zero Backend Changes Needed)

- **[ProjectsScreen.kt](../../mobile/android/app/src/main/java/com/aixion/controltower/feature/projects/ProjectsScreen.kt)**
  - Displays two independent authoritative badges: **`ACTIVE: <n>`** (legacy `GET /projects`) and **`CONFIRMED: <n>`** (`GET /discovery/projects`), showing **`—`** when loading/unavailable/flag-OFF (`404`) rather than falsely showing `0`.
  - Clear explanatory copy: *"ACTIVE counts agent-controlled projects (/projects). CONFIRMED counts read-only discovered identities (/discovery/projects). Confirming never grants agent control."*
  - Top **Refresh** button refreshes both sources independently.
- **[DiscoveredProjectsPanel.kt](../../mobile/android/app/src/main/java/com/aixion/controltower/feature/projects/DiscoveredProjectsPanel.kt)**
  - Distinct **`CONFIRMED IDENTITIES`** list with `View read-only details` toggle backed by `GET /discovery/projects/{project_id}`.
  - Detail card shows `project_id`, `repo_identity` (explicitly distinguishing `Local Git repository (no remote)` vs `Git remote identity`), confirmation actor/timestamp, `evidence_source`, `"Agent control: Not granted (read-only identity)"`, full worktree list (`canonical_path`, `branch`, short `head_sha`), and honest provider session disclosure (*"Not verified / Unavailable — Codex CLI 0.167.0 has no non-interactive session list; Antigravity 1.6.3 lists text metadata only without cross-project binding"*).
  - **No** Promote / Run / Resume / Approve actions added.
  - Preserves fixed PK-10B **Confirm / Reject** proposals workflow (Cancel always enabled, duplicate taps blocked).
- **[DiscoveredProjectsControllerTest.kt](../../mobile/android/app/src/test/java/com/aixion/controltower/feature/projects/DiscoveredProjectsControllerTest.kt)**
  - Added tests for `formatProjectCountBadge()`, `repoIdentityKindLabel()`, local-only repo detail with empty sessions, and toggle open/close behavior.

## 2. Automated Tests & Build

- **Android unit tests (`testDebugUnitTest`, OpenJDK 17, isolated `GRADLE_USER_HOME`):**
  - **`54 suites / 221 tests / 0 failures / 0 errors / 0 skipped`**
- **Android debug build (`assembleDebug -PAIXION_API_BASE_URL=http://127.0.0.1:18088/`):**
  - **`BUILD SUCCESSFUL in 1m 6s`**
  - **APK SHA-256:** **`d91db1cf5f12b62ad4f7d80974032273a7004eda326c50b4c81e14ebb3c22ce4`**
- **Backend changes:** **None** (existing `GET /projects`, `GET /discovery/projects`, and `GET /discovery/projects/{project_id}` reused verbatim).

## 3. Live Physical Pixel Evidence (`127.0.0.1:18088`, PK-10B confirmed DB clone)

- **Authoritative live API counts:**
  - `GET /projects` → **`ACTIVE: 1`**
  - `GET /discovery/projects` → **`CONFIRMED: 9`**
- **Grounded live examples verified:**
  - **`poket`:** `github.com/ramgolladi1503-sys/aixion-control-tower`, **`18` worktrees** under 1 project, `0` verified sessions.
  - **`Mahabharata`:** `local:repo_b72eddf1c7ff` (**Local Git repository (no remote)**), `/Volumes/TradeBot/Mahabharatam/Mahabharata`, branch `research`, `0` verified sessions.
  - **`rbfn-optionmate-research-pr`:** `github.com/ramgolladi1503-sys/tradebot`, `1` worktree, `0` verified sessions.
  - **`KBA-snapshot`:** `github.com/ramgolladi1503-sys/kba`, `1` worktree, `0` verified sessions.
- **Founder live Pixel verification:** Founder confirmed **`ACTIVE: 1`**, **`CONFIRMED: 9`**, **`poket`** (18 worktrees, read-only), and **`Mahabharata`** (local-only repo, *"Not verified / Unavailable"* sessions) on the physical **Pixel 10 Pro Fold** (*"looks good"*).

## 4. Cleanup & Protected Resources

- Removed `adb reverse tcp:18088` (`adb reverse --list` empty); stopped isolated `uvicorn` (`task-5173`).
- Protected untouched: `main`, `integ/b04-v4-remote`, `docs/build-scope.json`, live B04 `127.0.0.1:8000`, global `~/.codex`/`~/.agents`, DNS, GitHub billing/App permissions.
- **Stopped after PK-10C** as instructed (no promotion, automatic agent binding, dashboard expansion, or release).
