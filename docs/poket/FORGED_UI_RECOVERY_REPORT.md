# Poket Forged Dark UI Recovery Report

**Date:** 2026-12-21  
**Branch:** `feat/poket-forged-ui-recovery-v1`  
**Base Commit:** `6fdb402855415fea209280fdf85c52be5fa94a84` (`feat/poket-multi-agent-agile-v1`)  
**Historical Design Source:** `963017e4e4cfca2ef061f89d08a66de8311df097` (`feature/pr122-audit-ops-account-redesign`, cumulative PR119–PR122)  
**Replacing Commit Identified:** `72c8f36c50867c0387522a5a01fa4883b3beba95` (`feat(android): snapshot current approval app on main baseline`, 2026-11-01)

## 1. Recovery Strategy

Instead of reverting `72c8f36` wholesale (which would have removed `PG-12/13/14`, `review_fingerprint`, `GovernanceVerificationPanel`, `DevSessionBootstrap`, `AgentAccessScreen`, `AgentRunsScreen`, and ~20+ approval-safety unit tests), we surgically restored the exact **Forged Dark** obsidian design system from `963017e`:

- `mobile/android/app/src/main/java/com/aixion/controltower/core/ui/theme/Color.kt`
  - `canvas = #050608`, `surface = #111317`, `surfaceRaised = #16181D`, `surfaceSubtle = #1F2229`
  - `line = #3B3F4A`, `TowerBorderSoft = #252932`
  - `ink = #F5F7FA`, `inkMuted = #969DA9`
  - `inkDisabled = #8A92A0` *(lightened from historical `#626977` solely to satisfy existing WCAG AA 4.5:1 contrast test on `#111317`)*
  - `brand = #F5F7FA`, `onBrand = #050608`
  - `positive = #84D5B4`, `caution = #E3B258`, `danger = #E87A7A`, `info = #C58AF9`
  - `RiskHigh = #E89A68`, `RiskBlocked = #C58AF9`
  - `LocalTowerPalette = staticCompositionLocalOf { DarkTowerPalette }`
- `mobile/android/app/src/main/java/com/aixion/controltower/core/ui/theme/Theme.kt`
  - `ControlTowerTheme(darkTheme: Boolean = true, ...)` — Forged Dark default; `LightTowerPalette` retained for optional future toggle.
- `mobile/android/app/src/main/java/com/aixion/controltower/core/ui/components/TowerSurface.kt`
  - Restored `TowerRadius.lg` (`24dp`) on `TowerPanel`, `TowerRadius.xl` (`28dp`) on `TowerHeroPanel`, `#252932` soft panel border, and vertical obsidian gradient (`#16181D → #111317`) on `TowerHeroPanel`. Preserved accessibility `heading()` semantics.
- `mobile/android/app/src/main/java/com/aixion/controltower/core/ui/components/RiskBadge.kt`
  - Restored distinct `RiskLevel.HIGH` (`#E89A68`) and `RiskLevel.BLOCKED` (`#C58AF9`) accents while keeping modern `readable`, `fontSize`, and `uppercase` API compatibility.
- `mobile/android/app/src/test/java/com/aixion/controltower/core/ui/theme/TowerPaletteContrastTest.kt`
  - Updated palette token assertions to match recovered Forged Dark tokens; kept all WCAG AA contrast checks active.

## 2. Screen-by-Screen Visual Comparison

| Screen | Before (`6fdb4028` Warm-Paper Light) | After (`feat/poket-forged-ui-recovery-v1` Forged Dark) | Remaining Differences |
|---|---|---|---|
| **Auth (`Welcome back`)** | Cream canvas, olive button | `/tmp/poket_forged_verify/forged_home.png` — obsidian `#050608` canvas, raised `#16181D` card, hairline `#3B3F4A` borders, crisp white `#F5F7FA` typography | Modern `AuthUxCopy` & `DevSessionBootstrap` preserved |
| **Home / Command Center** | `/tmp/poket_agile_run/wo_agile_001_pending.png` (cream/olive) | `/tmp/poket_forged_verify/forged_pending.png` — obsidian canvas, mint `#84D5B4` `Synced` & `Verified` pills, gold `#E3B258` `Approval queue` & `Medium` pills, crisp white active nav pill | Modern 4-tab nav (`Home / Approvals / Connect / Account`) & safety copy preserved |
| **Approval Detail** | `/tmp/poket_agile_run/wo_agile_001_detail.png` (cream/olive) | `/tmp/poket_forged_verify/forged_detail.png` — obsidian `Review required` card, `Decision context`, pinned `Decision Gate` with coral `#E87A7A` `Reject` outline | Modern `PG-14` `review_fingerprint` gate & `GovernanceVerificationPanel` preserved |
| **Approval Ready (Checked)** | `/tmp/poket_agile_run/wo_agile_001_ready_approve.png` | `/tmp/poket_forged_verify/forged_ready_approve.png` — monospace `codex://tool/write_file` JSON payload box, white checked box, crisp white `#F5F7FA` `Approve request` CTA | `inkDisabled` lightened from `#626977` → `#8A92A0` for WCAG AA |

## 3. Build & Verification Results

- **APK Build:** `BUILD SUCCESSFUL in 1m 3s` (`44 actionable tasks: 9 executed, 35 up-to-date`)
  - Path: `mobile/android/app/build/outputs/apk/debug/app-debug.apk`
  - SHA-256: `5313be7bbddc6879f9a11f2771b009c1ae9dfea363e78b8f5b07c2ad8bdc17d4`
- **Unit Tests (`testDebugUnitTest`):** **204 / 204 PASSED** (including `TowerPaletteContrastTest` WCAG AA checks).
- **Live Emulator-Tap Regression (`aixion_arm64_api35`, governed Codex hook):**
  - **Case A (Approve):** `PASS` — `approval_id=approval_1b9211739ded`, `correlation_id=c55a4ca674af0a52`, hook decision **`allow`**, `docs/approve.md` SHA-256 `8ce05df1...` → **`3a6f19bc...`** (`file_changed: true`).
  - **Case B (Deny):** `PASS` — `approval_id=approval_777bb9155253`, `correlation_id=0a2418d3b6280df9`, hook decision **`deny`** (`Control Tower decision: DENIED`), `docs/deny.md` SHA-256 unchanged (`50080b92...`, `file_changed: false`).
- **Instrumentation Tests:** Not run in this pass (`connectedDebugAndroidTest` deferred; live emulator-tap Approve & Deny executed instead).

## 4. Physical Phone Readiness

- **Connected handsets (`adb devices -l`):** None (`PHYSICAL_DEVICE_PENDING`).
- **Local USB test path:** `adb reverse tcp:8000 tcp:8000` with loopback-bound backend (`127.0.0.1:8000`). Do **not** expose the dev backend publicly.
- **Off-LAN access prerequisite:** HTTPS/TLS reverse proxy or private mesh VPN (Tailscale / WireGuard) + production IdP (see `docs/program/POKET_AUTH_ARCHITECTURE_AND_IDP_COMPARISON.md`).
