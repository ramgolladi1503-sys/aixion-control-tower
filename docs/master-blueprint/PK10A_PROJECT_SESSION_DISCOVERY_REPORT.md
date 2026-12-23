# Poket — PK-10A Existing Project & Session Discovery Report

**Date:** 2026-12-23 (IST) / 2026-12-23T13:57Z  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `d08293bab135d4e31df81e54de29d6ae9f1e93d7`  
**PK10A_STATUS:** **`PASS_LIVE_DISCOVERY`** *(bounded read-only discovery across allowlisted roots `/Users/madhuram/AixionLab` and `/Users/madhuram/Documents/ACT`; `/Volumes/TradeBot` reported `MISSING`/unmounted; Mahabharata not present in allowlisted roots).*  
**Deferred safety/CI gates (explicitly OPEN):**
- **PK-09D pending-hook TIMEOUT fail-closed proof:** **OPEN / UNVERIFIED** (55 s probe emitted no hook event; non-interactive `codex exec -s workspace-write` can write `/tmp` without `PermissionRequest`).
- **PK-08 GitHub-hosted PR CI:** **`PARTIAL_BLOCKED`** (all repos private, `$0` spend).

---

## 1. Provider Capability Inventory (Directly Observed)

| Provider | Version | Documented Read-Only Session List | Notes |
|---|---|---|---|
| **Antigravity** | `agy 1.6.3` | **`agy conversations list --limit N --sort age`** (`rc=0`, text table, no `--json`) | Read-only only; discovery never calls `--resume` or `--conversation`. |
| **Codex** | `codex-cli 0.167.0` | **NONE** (non-interactive) | `agents`/`resume` are interactive TUIs. Local `~/.codex` stores are undocumented and were **NOT** read without owner authorization. |

## 2. Implementation

- **[integrations/project_discovery.py](../../integrations/project_discovery.py)**
  - Strictly read-only, bounded allowlisted root scanning (`max_depth`, `max_entries`, `timeout_seconds`, `GIT_OPTIONAL_LOCKS=0`, `GIT_TERMINAL_PROMPT=0`).
  - Rejects symlink escapes (`SYMLINK_ESCAPE_SKIPPED`), handles missing/unreadable roots safely, strips & flags credentials in Git remote URLs (`redacted_credentials=true`).
  - Distinct identity model: `project_id`, `workspace_id`, `repo_identity`, `worktree_identity`, `provider`, `provider_session_id`, `observed_at`, `session_state` (`DISCOVERED | RECENTLY_OBSERVED | CONNECTED | RESUMABLE_VERIFIED | UNKNOWN`).
  - Durable SQLite registry (`discovery_proposals`, `confirmed_projects`, `discovered_worktrees`, `discovered_sessions`, `discovery_audit_events`) with `BEGIN IMMEDIATE` transactional owner confirmation and `CONFLICT_UNLINKED` guard.
- **[backend/app/discovery_routes.py](../../backend/app/discovery_routes.py)** (mounted in [backend/app/main.py](../../backend/app/main.py))
  - Feature-flagged behind **`AIXION_DISCOVERY_ROUTES_ENABLED=true`** (default `false` → `404`).
  - Endpoints: `POST /discovery/scan`, `GET /discovery/proposals`, `POST /discovery/proposals/{id}/confirm`, `POST /discovery/proposals/{id}/reject`, `GET /discovery/projects`, `GET /discovery/projects/{id}`.
  - Strictly workspace-scoped (`403` cross-workspace, `401` unauthenticated).
- **[backend/tests/test_project_discovery.py](../../backend/tests/test_project_discovery.py)**
  - Covers: same repo across 2 worktrees (Sentinel fixture), 2 distinct repos sharing identical folder name `app` (Mahabharata vs Poket fixture), both providers in 1 workspace, symlink escape, missing root, secret-bearing & SSH remote URL normalization, concurrent refreshes, flag OFF `404`, auth `401`, cross-workspace `403`.

## 3. Automated Test Results

- Command: `pytest -q tests/test_project_discovery.py tests/test_handoff_routes.py tests/test_handoff_envelope.py tests/*pairing* tests/*delivery* tests/*governed* tests/*context* tests/*agent_auth*`
- Result: **`70 passed, 24 skipped, 1 warning in 7.49s`**
  - `24` skipped: PostgreSQL-only tests without `AIXION_DATABASE_URL` (explicitly NOT counted as passes).
  - `1` warning: pre-existing `StarletteDeprecationWarning` (`fastapi/testclient.py:1`).

## 4. Live Read-Only Mac Discovery Results (`event_id: dev_7cfa8154b180`)

- **Allowlisted roots requested:** `["/Volumes/TradeBot", "/Users/madhuram/AixionLab", "/Users/madhuram/Documents/ACT"]`
- **Directories scanned:** `28` (zero whole-disk crawl, zero repo/provider files modified)
- **Skipped:** `{"path": "/Volumes/TradeBot", "reason": "MISSING"}` (drive not mounted)

| Proposed `project_id` | Normalized `repo_identity` | Confidence | Worktrees | Status |
|---|---|---|---|---|
| `proj_09d4d48b01ed` | `github.com/ramgolladi1503-sys/aixion-control-tower` | `HIGH_REMOTE_ORIGIN` | **`15`** (across `AixionLab/*` + `Documents/ACT`) | `PROPOSED` |
| `proj_cd4ccbbaf245` | `github.com/ramgolladi1503-sys/aixion-agent-os` | `HIGH_REMOTE_ORIGIN` | `1` | `PROPOSED` |
| `proj_4c323e36c98c` | `github.com/ramgolladi1503-sys/kba` | `HIGH_REMOTE_ORIGIN` | `1` (`pilots/KBA-snapshot`) | `PROPOSED` |
| `proj_8c9ef13ca378` | `local:repo_0e2becf56421` | `MEDIUM_LOCAL_GIT_COMMON_DIR` | `1` (`pilots/poket-agile-sandbox`) | `PROPOSED` |

- **Real vs. Fixture distinction:**
  - **Directly observed live:** 15 Poket worktrees grouped under 1 repo identity, 3 other distinct repos (`aixion-agent-os`, `kba`, `poket-agile-sandbox`), `/Volumes/TradeBot` missing/unmounted, Mahabharata absent from allowlisted roots, `agy conversations list` `rc=0` (`8` lines), Codex non-interactive session list unsupported.
  - **Unit test fixtures only:** Sentinel 2-worktree grouping and Mahabharata-vs-Poket same-folder-name separation (`test_project_discovery.py`).
- **Owner confirmation:** All live proposals left in **`PROPOSED`** (zero silent auto-confirmation).

## 5. Protected Resources & Remaining Limits

- Untouched: `main`, `integ/b04-v4-remote`, live B04 `127.0.0.1:8000`, `docs/build-scope.json`, DNS, GitHub App permissions/billing, global `~/.codex` / `~/.agents`.
- No Android UI changes were needed/applied in this backend-focused slice (minimal read-only Android Projects discovery card is the clean next single bounded task).
- Stopped after PK-10A as instructed.
