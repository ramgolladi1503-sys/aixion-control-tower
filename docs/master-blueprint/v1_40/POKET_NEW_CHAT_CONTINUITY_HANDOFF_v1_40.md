# Poket New Chat Continuity Handoff — v1.40 (Append-Only)

## CURRENT AUTHORITY (v1.40)

- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private)
- **Active Branch:** `feat/poket-p0-m1-remote-control-tower` (`/Users/madhuram/AixionLab/poket-p0-m1-wt`)
- **Live Staging Endpoint (Option A, `$0`, single-Mac dev, NOT 24/7):**
  - `https://staging-poket.aixionlab.com/` → `poket-staging` (`36892121-f43a-4047-9f6a-8e3217cb85b8`) → `http://127.0.0.1:18088`
  - Managed by `com.aixion.poket-staging-backend` and `com.aixion.poket-staging-cloudflared` LaunchAgents.
- **Completed in v1.40:**
  - Dedicated tunnel, validated ingress config (`0600`), DNS CNAME routed to staging tunnel ID, two linted LaunchAgents loaded.
  - Wired `bridge/connectivity.py` into `bridge/poket_bridge.py` (`create_server` + `/api/status?probe=1`).
  - Fixed macOS Python CA loading (`/etc/ssl/cert.pem`) and added `User-Agent: PoketBridge/0.1` for Cloudflare edge compatibility.
  - Verified live HTTPS health (`200`), unauth `401`, independent backend/tunnel restarts (`200`), and live Bridge `CONNECTED`.
- **Next Step:** Build & install debug APK with `-PAIXION_API_BASE_URL=https://staging-poket.aixionlab.com/ -PAIXION_FIREBASE_CONFIG_ENABLED=true`, then run cellular Pixel login + owner-ready approval test to promote `PERSISTENT_PUBLIC_ENDPOINT` to `PASS_LIVE`.
- **Open Gates:** `A3_UNFOLDED_BRANDED_LOGIN=NOT_RUN`, `A3_CLEAN_MAC_PKG=CLEAN_MAC_NOT_RUN`, `PK08_HOSTED_CI=PARTIAL_BLOCKED`.
