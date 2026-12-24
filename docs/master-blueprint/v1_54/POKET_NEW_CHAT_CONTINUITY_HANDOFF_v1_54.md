# Poket New Chat Continuity Handoff — v1.54

## CURRENT AUTHORITY
- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private, `$0` spend)
- **Active Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Worktree (Mac 1):** `/Users/madhuram/AixionLab/poket-p0-m1-wt`
- **Staging:** `https://staging-poket.aixionlab.com/` → Mac 1 `127.0.0.1:18088` (single-Mac availability, **NOT 24/7**)
- **Protected Production (untouched):** `aixioncontroltower.aixionlab.com`, port `8000` (`PORT_8000_FREE`), `~/.cloudflared/config.yml` SHA-256 `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`, `main`, `integ/b04-v4-remote`, `feat/poket-delivery-slice-v1`.

## v1.54 Completed Summary
- **`A3_CLEAN_MAC_PKG=PASS_VERIFIED`** on physical second Mac (`Madhuris-MacBook-Air.local`, `arm64`, `macOS 27.0.1`).
- Diagnosed and resolved stale FCM token failure (`FCM_ERROR_404` on pre-update registrations) via cellular LTE re-login → `device_4039c92a884a` (`token_sha256_prefix12: feb4bb58160e`).
- Executed genuine Mac 2 `agy 1.6.4` `write_file` approval (`approval_0baa0f2a0c92`, session `200d8849-6936-4ad0-bee8-3a2258b4091c`, FCM `SENT`, Pixel LTE human Approve, `1` consume claim, `marker.txt` SHA-256 `a487fae0997aaee444a1bbd86388c74da8695f195336e78487440999b5fac9c7`).
- Verified replay `409`, conflict `409`, double-consume `409`, agent revocation `200`→`401` (`agent_837b3b8fbe1a`), `poket-bridge uninstall` `deleted_empty`, `/tmp/poket_v154_mac2_sec` `ABSENT`, 5/5 global configs on Mac 2 `ABSENT`.

## Open Items / Recommended Next Steps
1. **Track B (second-Mac private beta):** Now unblocked from `A3_CLEAN_MAC_PKG` perspective; consider refreshing Android FCM registration on foreground session resume (not only login) and pruning stale `device_registration` rows that return `FCM_ERROR_404` (`UNREGISTERED`).
2. **Track C (public distribution):** Still **`BLOCKED`** — requires Apple Developer ID signing + notarization, 24/7 hosted backend/relay, and resolving `PK08_HOSTED_CI=PARTIAL_BLOCKED`.
3. **Optional Mac 2 housekeeping:** Note that Mac 2's installed `/usr/local/poket-bridge` (`0.2.0`) predates the v1.53 `_resolve_bridge_version()` display fix, and non-interactive SSH on Mac 2 cannot unlock `login.keychain-db` (`agy` runs in interactive GUI Terminal).
