# Poket A3 — Stage 2 Integration Plan & Owner Gates

**Date (UTC):** 2026-12-23
**Baseline:** `feat/poket-delivery-slice-v1` @ `d090dc073302706f093e592944fa97a5aa7daf5d`
**Status:** **PROPOSAL ONLY — DO NOT EXECUTE WITHOUT AUTHORIZATION**

---

## Boundary 1 — Stage 2A: Android UI Integration *(Already Permitted Under `docs/build-scope.json`)*

`mobile/android/` is already inside `allowed_roots`. Stage 2A can proceed **independently** of Bridge scope approval.

### Exact Steps
1. Create a fresh integration branch/worktree from `feat/poket-delivery-slice-v1` (`d090dc073302706f093e592944fa97a5aa7daf5d`) — never edit `main` or `integ/b04-v4-remote`.
2. Cherry-pick `3f8d677` and `8361910` (or apply file-level changes) from `feat/poket-colorful-minimalism-ui`:
   - `ColorfulWaveBackdrop.kt` (new)
   - `TowerSurface.kt`, `Color.kt`, `Theme.kt`, `styles.xml`, `TowerPaletteContrastTest.kt`
   - `HomeScreen.kt`, `ApprovalDetailScreen.kt`, `AuthScreen.kt`
   - `docs/evidence/colorful-minimalism/pixel_cm_{account,approvals,connect,home}.png`
3. Manually reconcile the **single overlapping file**, `ConnectorsScreen.kt`:
   - Keep **100%** of `feat/poket-delivery-slice-v1`'s +172 lines (native QR scanner, pairing redemption, revocation).
   - Do **not** apply `f4dda59`'s stale `"(pairing pending)"` badge strings; update badges accurately (`"Verified live · A1 cellular + FCM + QR pairing"`) and current CLI labels (`agy 1.6.3`, `codex-cli 0.180.0`).
4. Run Android unit tests (`./gradlew :app:testDebugUnitTest`, incl. `TowerPaletteContrastTest`) and assemble FCM-enabled debug APK (`-PAIXION_FIREBASE_CONFIG_ENABLED=true`).
5. Install on physical Pixel 10 Pro Fold and capture **both folded and unfolded** screenshots of Home, Approvals, Approval Detail, Projects/Discovery, Handoff Review, Connect/QR, and Account.
6. Run one cellular smoke regression verifying login, Projects counters, QR pairing, and automatic FCM lock-screen deep-link.

---

## Boundary 2 — Stage 2B: Headless Mac Bridge Integration *(Requires Explicit Founder Approval)*

### Required Unapplied `docs/build-scope.json` Amendment

```diff
   "allowed_roots": [
     "backend/",
     "integrations/",
     "mobile/android/",
-    "desktop/companion/"
+    "desktop/companion/",
+    "bridge/"
   ],
```

**DO NOT apply this diff until the founder explicitly approves adding `"bridge/"`.**

### Exact Steps (After Approval)
1. Push local-only `feat/poket-bridge-installer-v1` (`bfaf5a0123583762bc1b8ee8aaf35446c4054916`) to `origin` for durable backup.
2. Bring the 6 new files under `bridge/` into the Stage 2 integration branch (zero overlap with delivery or UI).
3. Close the standalone packaging gaps before clean-Mac acceptance:
   - Bundle `integrations/antigravity/aixion_pre_tool_hook.py` and `integrations/codex/aixion_permission_request_hook.py` into `/usr/local/poket-bridge/integrations/`.
   - Update `_default_hook_command()` to point to the installed bundle path (with `SSL_CERT_FILE=/etc/ssl/cert.pem`) instead of assuming `<workspace>/integrations/`.
   - Re-run `pytest bridge/tests/test_poket_bridge.py` plus new tests for bundled hook paths.
4. Build **unsigned dev-only** `.pkg` (`bridge/macos/build_dev_pkg.sh`) with `SHA256SUMS.txt` (never label as production-ready).
5. Test clean-Mac install → `detect` → `--consent` hook install (with `.bak.<timestamp>`) → uninstall byte-for-byte restore.
6. Future signing constraint: Apple Developer ID signing/notarization (and Windows `.exe` signing) remain Track B (`B4`) and require paid certificates + separate release approval.

---

## Single End-to-End Unified Product Acceptance Path (After 2A + 2B)

1. Clean Mac installs unsigned dev Bridge `.pkg` (SHA-256 verified), detects `agy` & `codex`.
2. Bridge creates short-lived pairing code (`POST /agents/pairing-codes`).
3. Pixel (Wi-Fi OFF, cellular ON, zero `adb reverse`, unified Colorful Minimalism + FCM APK) scans native QR code → `200`.
4. Genuine `agy` native approval fires → inline dispatcher sends FCM (`SENT`, `push_attempts=1`) → Pixel receives lock-screen banner → founder taps notification → deep-links to exact approval → taps Approve → **same `agy` session resumes**.
5. Interactive PTY `codex-cli 0.180.0` (`--enable hooks --dangerously-bypass-hook-trust`) times out after `8s` → `EXPIRED`/`deny`, marker absent.
6. Replay/conflicting `APPROVE`/`DENY` → `409`; revoke paired agent token → `200` → post-revoke `401`.
7. Projects (`ACTIVE` vs `CONFIRMED`) and Handoffs remain consistent.
8. Restart Bridge/backend → confirm clean recovery.
9. Run `bridge uninstall` → confirm original workspace config restored byte-for-byte; delete temp files and restore Pixel Wi-Fi.
