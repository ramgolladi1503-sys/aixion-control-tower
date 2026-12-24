# Poket New Chat Continuity Handoff — v1.48 (Append-Only)

## CURRENT AUTHORITY (v1.48)

- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private)
- **Active Branch:** `feat/poket-p0-m1-remote-control-tower` (`/Users/madhuram/AixionLab/poket-p0-m1-wt`)
- **Hardened in v1.48:** `_NoRedirectHandler` in `bridge/connectivity.py` prevents credential forwarding on HTTP redirects (`18/18` Bridge tests passed). B2 airplane-mode test on Pixel verified accurate offline error; logged stale Login offline banner auto-clear as next small UX slice.
- **Open Gates:** `ANDROID_NETWORK_RECOVERY: PARTIAL`, `A3_CLEAN_MAC_PKG: CLEAN_MAC_NOT_RUN` (needs separate clean Mac/VM), `PK08_HOSTED_CI: PARTIAL_BLOCKED`.
