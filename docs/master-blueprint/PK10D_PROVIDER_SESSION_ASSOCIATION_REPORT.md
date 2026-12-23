# Poket — PK-10D Evidence-Backed Read-Only Provider Session Discovery Report

**Date:** 2026-12-23 (IST) / 2026-12-23T16:23Z  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `76e70433c29e4cd45ceceef08b2f9ea15b80ab47`  
**PK10D_STATUS:** **`PASS_READ_ONLY_UNASSOCIATED_DISCOVERY`** *(real `agy 1.6.3` conversations observed read-only via documented `agy conversations list --limit 0 --sort age`: **`26` `UNASSOCIATED`**, **`0` `ASSOCIATED_VERIFIED`** because the CLI emits no canonical workspace path; `TITLE` column strictly dropped; **`codex-cli 0.167.0` = `UNAVAILABLE`** with zero access to `~/.codex` or private stores).*  
**Explicitly OPEN deferred safety/CI gates (unchanged):**
- **PK-09D pending-hook TIMEOUT fail-closed proof:** **`OPEN_UNVERIFIED`**
- **PK-08 GitHub-hosted private PR CI:** **`PARTIAL_BLOCKED`** (`$0` spend, all repos private)

---

## 1. Provider Capability Matrix (Directly Observed)

| Provider | Version | Read-Only Documented CLI | Fields Exposed | Canonical Workspace Path? | PK-10D Classification |
|---|---|---|---|---|---|
| **Antigravity** | `agy 1.6.3` | `agy conversations list --limit 0 --sort age` (`rc=0`, text table) | `ID` (UUID), `SIZE`, `MODIFIED`, `STATUS` (`idle`), `TITLE` (**dropped**) | **NO** | **`UNASSOCIATED`** (26 observed, 0 verified links) |
| **Codex** | `codex-cli 0.167.0` | **NONE** (non-interactive) | Interactive `agents`/`resume` TUIs only | **NO** | **`UNAVAILABLE`** (`~/.codex` not read without owner authorization) |

## 2. Implementation Summary

- **[integrations/session_discovery.py](../../integrations/session_discovery.py)**
  - `parse_agy_conversations_table()`: strict UUID + timestamp parser, **drops `TITLE` column immediately**, skips malformed rows safely, maps `idle` → `DISCOVERED` (never `RUNNING` or `RESUMABLE_VERIFIED`).
  - `classify_session_association()`: returns `ASSOCIATED_VERIFIED` **only** when a provider supplies a canonical workspace path inside allowlisted roots matching exactly 1 confirmed worktree; title-only hints → `AMBIGUOUS`; missing/outside-allowlist → `UNASSOCIATED`.
  - `refresh_provider_sessions_readonly()` & `list_workspace_sessions()`: idempotent SQLite persistence in existing `discovered_sessions` table (`project_id=None` for `UNASSOCIATED`), opaque ID prefixes only.
- **[backend/app/discovery_routes.py](../../backend/app/discovery_routes.py)**
  - Added feature-flagged (`AIXION_DISCOVERY_ROUTES_ENABLED=true`, default `false` → `404`), workspace-scoped `POST /discovery/sessions/refresh` (`OWNER`/`MAINTAINER`) and `GET /discovery/sessions` (`require_user`).
- **[DiscoveredProjectsPanel.kt](../../mobile/android/app/src/main/java/com/aixion/controltower/feature/projects/DiscoveredProjectsPanel.kt)**
  - Updated Provider Sessions copy to explicitly distinguish `0 verified associations`, `ANTIGRAVITY: UNASSOCIATED`, and `CODEX: UNAVAILABLE` without claiming connected/resumable status.
- **[backend/tests/test_session_discovery.py](../../backend/tests/test_session_discovery.py)**
  - Covers title dropping, malformed line skipping, `ASSOCIATED_VERIFIED` / `AMBIGUOUS` / `UNASSOCIATED` / symlink-escape fixtures (explicitly labeled fixtures), flag OFF `404`, unauthenticated `401`, and `CODEX UNAVAILABLE`.

## 3. Automated Tests & Build

- **Backend regressions:** `pytest -q tests/test_session_discovery.py tests/test_project_discovery.py tests/test_handoff_routes.py tests/test_handoff_envelope.py tests/*pairing* tests/*delivery* tests/*governed* tests/*context* tests/*agent_auth*`
  - **`73 passed, 24 skipped, 1 warning in 5.98s`** (`24` skipped = PostgreSQL-only tests without `AIXION_DATABASE_URL`; pre-existing `StarletteDeprecationWarning`).
- **Android unit tests (`testDebugUnitTest`):** **`54 suites / 221 tests / 0 failures / 0 errors / 0 skipped`**.
- **Android debug APK (`assembleDebug -PAIXION_API_BASE_URL=http://127.0.0.1:18088/`):**
  - **APK SHA-256:** **`b33737ac90040d4070c677ecac58983296c50e13c4da4d369ffc6ad27daa1d6c`** (installed on Pixel 10 Pro Fold).

## 4. Per-Project Live Observations (Zero Fabricated Associations)

| Confirmed Project | Repo Identity | Verified Associations | Provider Evidence |
|---|---|---|---|
| `poket` (18 worktrees) | `github.com/ramgolladi1503-sys/aixion-control-tower` | **`0`** | Antigravity: `UNASSOCIATED` (no path); Codex: `UNAVAILABLE` |
| `Mahabharata` | `local:repo_b72eddf1c7ff` | **`0`** | Antigravity: `UNASSOCIATED` (no path); Codex: `UNAVAILABLE` |
| `rbfn-optionmate-research-pr` | `github.com/ramgolladi1503-sys/tradebot` | **`0`** | Antigravity: `UNASSOCIATED` (no path); Codex: `UNAVAILABLE` |
| `KBA-snapshot` | `github.com/ramgolladi1503-sys/kba` | **`0`** | Antigravity: `UNASSOCIATED` (no path); Codex: `UNAVAILABLE` |

- **Live `agy conversations list` refresh:** `exit_code: 0`, **`26` observed**, **`0` malformed**, **`idempotent_total: 26`** across duplicate refresh, **`0` titles stored**.

## 5. Authorization Boundary & Next Smallest Action

- **No private stores read:** `~/.codex`, `~/.agents`, and Antigravity private conversation DBs were **NOT** touched.
- **Single smallest next product action:** Request explicit owner authorization ONLY if desired to read specific metadata fields (e.g. `cwd` / `session_id`, zero prompt text) from `~/.codex/sessions` — otherwise keep Codex `UNAVAILABLE` and focus on the next owner-selected milestone (or revisiting PK-08 hosted PR CI / PK-09D timeout proof).
- **Stopped after PK-10D** as instructed.
