# Poket — PK-10E Authorized Codex Session Metadata Association Report

**Date:** 2026-12-23 (IST) / 2026-12-23T16:31Z  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `5e75959328ba803d621b2a780997874d1d96c015` (PK-10D)  
**PK10E_STATUS:** **`PASS_VERIFIED_ASSOCIATION`** *(strictly opt-in, disabled-by-default, line-1-only metadata scan of owner-authorized `~/.codex/sessions` yielded **`1` `ASSOCIATED_VERIFIED`** historical Codex session bound to confirmed project **`poket-agile-sandbox`** via `EXACT_CANONICAL_WORKTREE`; **`553` `UNASSOCIATED`**, **`0` `AMBIGUOUS`**, **`1` `BLOCKED`** (`NO_SESSION_META_HEADER`); zero prompts, transcripts, `base_instructions`, or absolute local paths retained).*  
**Explicitly OPEN deferred safety/CI gates (unchanged):**
- **PK-09D pending-hook TIMEOUT fail-closed proof:** **`OPEN_UNVERIFIED`**
- **PK-08 GitHub-hosted private PR CI:** **`PARTIAL_BLOCKED`** (`$0` spend, all repos private)

---

## 1. Authorized Metadata Format Reconnaissance (`codex-cli 0.167.0`)

- **Directory:** `~/.codex/sessions` (`555` regular `.jsonl` files, `0` symlinks).
- **Line 1 structure (schema only, zero values printed):**
  - Top-level keys: `['ordinal', 'payload', 'timestamp', 'type']`, `type == 'session_meta'`.
  - Sample line-1 size: `19,726` bytes (includes `base_instructions`, which is **immediately discarded**).
  - Strict allowlisted fields extracted ONLY from line 1:
    - `payload.id` (fallback `payload.session_id`) → opaque `provider_session_id`
    - `payload.cwd` → canonicalized in memory ONLY for allowlist + worktree matching (never persisted or returned)
    - `payload.timestamp` (fallback top-level `timestamp`) → ISO-8601 `last_observed_at`
    - `payload.cli_version` → short version string
- **Safety enforcement:** `O_NOFOLLOW`, `lstat`/`fstat` dev/ino match, `st_nlink == 1` (hardlink guard), `256 KiB` line-1 byte cap, strict `type == 'session_meta'` check (never reads line 2+), immediate `obj.clear()` / `payload.clear()`.

---

## 2. Implementation Summary

- **[integrations/session_discovery.py](../../integrations/session_discovery.py)**
  - `codex_metadata_scan_enabled()` (`AIXION_CODEX_METADATA_SCAN_ENABLED`, default `false`).
  - `extract_codex_session_meta_from_file()`: bounded line-1-only streaming parser with `O_NOFOLLOW`, hardlink/symlink/escape/oversized/changed-during-read guards, and tight field allowlist.
  - `match_cwd_to_confirmed_worktree()`: `os.path.realpath` + `os.path.commonpath` directory-boundary containment; unambiguous most-specific worktree matching; returns project-relative `display_rel_path` only (never absolute path).
  - `scan_codex_sessions_metadata()`: bounded walk (`followlinks=False`), idempotent persistence into existing `discovered_sessions` (`session_state='DISCOVERED'`, never `RUNNING`/`CONNECTED`/`RESUMABLE_VERIFIED`). Existing Antigravity `UNASSOCIATED` rows are untouched.
- **[backend/app/discovery_routes.py](../../backend/app/discovery_routes.py)**
  - Added optional `include_codex_metadata: bool = False` on `POST /discovery/sessions/refresh`. Requires **both** `include_codex_metadata=true` AND `AIXION_CODEX_METADATA_SCAN_ENABLED=true`; otherwise Codex remains `UNAVAILABLE` without touching `~/.codex/sessions`.
- **[DiscoveredProjectsPanel.kt](../../mobile/android/app/src/main/java/com/aixion/controltower/feature/projects/DiscoveredProjectsPanel.kt)**
  - Displays verified observed sessions with provider (`CODEX`/`ANTIGRAVITY`), opaque 8-char session ID prefix, observed timestamp, and explicit label **`Historical/discovered — not proven running`**. Shows **`Unknown`** when no association exists. Preserves `ACTIVE` vs `CONFIRMED` counters and confirm/reject behavior.
- **[backend/tests/test_session_discovery.py](../../backend/tests/test_session_discovery.py)**
  - Adversarial fixture tests: sensitive `base_instructions` + line-2 dummy transcript secret never leak into parser/DB/API; malformed JSON; non-`session_meta` line 1; oversized header; missing `cwd`; symlink file; hardlink (`st_nlink > 1`); prefix-collision boundary (`/allowed-evil` vs `/allowed`); subdirectory match vs project tie (`AMBIGUOUS`); idempotent rescan; opt-in flag OFF enforcement; Antigravity row preservation.

---

## 3. Live Authorized Read-Only Scan Evidence (`~/.codex/sessions`)

Scanned against disposable SQLite DB (`/tmp/poket_pk10e_live/pk10e.sqlite3`, cleaned up after verification) across 14 confirmed projects under the 3 allowlisted roots (`/Users/madhuram/AixionLab`, `/Users/madhuram/Documents/ACT`, `/Volumes/TradeBot`):

| Metric | Live Observed Count |
|---|---|
| Metadata candidates (`.jsonl` regular files) | **`555`** |
| Safely parsed (`PARSED`) | **`554`** |
| Blocked (`NO_SESSION_META_HEADER`) | **`1`** |
| Verified project associations (`ASSOCIATED_VERIFIED`) | **`1`** (`poket-agile-sandbox`: `1`, `EXACT_CANONICAL_WORKTREE`) |
| Unassociated (`UNASSOCIATED`) | **`553`** (`UNASSOCIATED_NO_WORKTREE_MATCH`: `472`, `UNASSOCIATED_OUTSIDE_ALLOWLIST`: `81`) |
| Ambiguous (`AMBIGUOUS`) | **`0`** |
| Idempotent 2nd scan total rows / verified | **`554` / `1`** |
| Leak checks (`/Users/`, `/Volumes/`, `base_instructions` in DB) | **`false / false / false`** |
| All rows `session_state == 'DISCOVERED'` | **`true`** |

---

## 4. Automated Tests & Build

- **Backend pytest (SQLite/unit/HTTP):**
  - `pytest -q tests/test_session_discovery.py tests/test_project_discovery.py tests/test_handoff_routes.py tests/test_handoff_envelope.py tests/*pairing* tests/*delivery* tests/*governed* tests/*context* tests/test_agent_auth*.py` → **`62 passed, 3 skipped in 10.07s`**.
  - Note: including `tests/test_postgres_external_agent_auth_repository.py` and `tests/test_postgres_external_agent_auth_snapshot.py` without `AIXION_DATABASE_URL` yielded `75 passed, 3 skipped, 21 errors` (Postgres-only `agent_repository` fixture absent in this shell).
- **Android unit tests (`testDebugUnitTest`):** **`54 suites / 221 tests / 0 failures / 0 errors / 0 skipped`**.
- **Android debug APK (`assembleDebug -PAIXION_API_BASE_URL=http://127.0.0.1:18088/`):**
  - **APK SHA-256:** **`d69be81d924292e045ab8fdcaf770e0e6657bd326d2fd0b67dd5cac35cf9b56d`**
  - Installed on connected **Pixel 10 Pro Fold (`61191FDCG000KZ`)**: `Performing Streamed Install / Success`.
  - Note: Live Pixel interactive screenshot observation was not automated or fabricated (no temp backend left running).

---

## 5. Limitations & Next Smallest Step

- **Historical only:** `EXACT_CANONICAL_WORKTREE` proves a past Codex session recorded that canonical `cwd` at creation time — NOT that it is running, connected, or resumable.
- **553 unassociated sessions:** `472` recorded a `cwd` inside an allowlisted root that does not match a confirmed project worktree (e.g., parent/workspace dirs or unconfirmed folders); `81` recorded a `cwd` outside the 3 allowlisted roots.
- **Next smallest step:** Optionally obtain live founder visual observation on Pixel with an isolated backend serving the `poket-agile-sandbox` `CODEX` historical session card, or address the open **PK-09D timeout fail-closed proof** / **PK-08 private hosted CI** gates.
- **Open gates unchanged:** PK-09D pending-hook timeout = `OPEN_UNVERIFIED`; PK-08 GitHub-hosted private PR CI = `PARTIAL_BLOCKED`.
