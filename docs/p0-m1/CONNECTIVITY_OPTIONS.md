# Poket P0-M1 WS-1A — Persistent Connectivity Options & Architecture Decision

**Date (UTC):** 2026-12-23
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `08cfc9698806a0ac8bb90bd90d5a67c5ab7eb4ae`)
**Status of Public Persistent Endpoint:** `PERSISTENT_PUBLIC_ENDPOINT=BLOCKED_OWNER_INFRA_APPROVAL`

## 1. Observed Infrastructure Reality (Phase 0)

- **Existing Cloudflare Tunnel config (`~/.cloudflared/config.yml`, SHA-256 `da03e539...`):**
  - Maps `aixioncontroltower.aixionlab.com` → `http://127.0.0.1:8000` (production B04 hostname).
  - **Protected:** must NOT be modified or repurposed for staging/P0-M1 without separate isolation proof and explicit owner approval.
- **Active listeners / daemons at Phase 0:** `PORT_8000_FREE`, `PORT_18088_FREE`, `NO_CLOUDFLARED_RUNNING`, `NO_NGROK_RUNNING`.
- **Previous ephemeral staging endpoint (`inductile-saberlike-elfriede.ngrok-free.dev`):**
  - Used only for disposable v1.30–v1.37 proofs; returns `HTTP 404` once the developer-run tunnel stops.
  - Not suitable for daily use and must NOT be hardcoded into new connectivity configuration paths.
- **No isolated nonproduction persistent HTTPS endpoint exists today** without owner approval for DNS/tunnel or hosted infra.

## 2. Option Comparison

| Dimension | (a) Supervised Mac-hosted outbound tunnel (e.g., dedicated Cloudflare Tunnel subdomain + LaunchAgent) | (b) Isolated hosted relay / backend (e.g., Fly.io / Render / Cloud Run / VPS) |
|---|---|---|
| **Cost** | `$0` (existing domain `aixionlab.com` + Cloudflare free tier tunnel) | `$0` only on constrained/sleeping free tiers; typically `$5–$25/mo` for always-on + Postgres |
| **Availability when Mac sleeps** | **Unavailable** while Mac is asleep/off (outbound tunnel drops; Pixel sees `DEGRADED`/`DISCONNECTED` and pending approvals expire fail-closed) | **Available 24/7** for Pixel viewing, login, and expiry reconciliation; Mac Bridge reconnects outbound on wake |
| **Credentials & Secrets** | Tunnel token in macOS Keychain / `0600` config; backend DB stays local on Mac | Requires hosted DB creds, FCM service account, JWT/session secret in cloud secret manager |
| **TLS & DNS** | Managed edge TLS by Cloudflare; requires new dedicated nonprod hostname (e.g., `staging-poket.aixionlab.com`) | Managed edge TLS; dedicated hostname or provider subdomain |
| **Service Ownership & Ops** | Single-developer Mac (`launchd` LaunchAgent supervises `cloudflared` + backend) | Separate cloud ops, backups, patching, billing alert, and secret rotation |
| **Reconnect Behavior** | `cloudflared` auto-reconnects on Wi-Fi/IP changes; Bridge health probe transitions `RECONNECTING → CONNECTED` | Bridge reconnects outbound WebSocket/HTTPS with bounded exponential backoff + jitter |
| **Production Isolation Risk** | Low if using a **separate tunnel ID & hostname** (never editing `~/.cloudflared/config.yml` for prod) | High isolation from local Mac; requires explicit cloud account/billing approval |
| **Viable Today Without New Approval?** | **No** (needs owner approval for a dedicated nonprod DNS record/tunnel) | **No** (needs owner approval for cloud account, secret hosting, and potential cost) |

## 3. Recommendation for This Slice

- **Near-term (`$0`, single-user daily dev):** Option **(a)** — a **separate, dedicated nonprod Cloudflare Tunnel** pointing to an isolated staging port (`127.0.0.1:18088`), supervised via `launchd` with a validated endpoint config file/env var (never hardcoded ngrok).
- **Long-term (multi-user RC / Mac-asleep durability):** Option **(b)** — an isolated hosted control-plane relay/backend with Mac Bridge connecting outbound only.
- **What we implement immediately in WS-1B (no infra/DNS/prod changes):**
  1. Strict endpoint URL validation in `bridge/connectivity.py` (rejects malformed/insecure URLs except explicit loopback dev, rejects embedded credentials, preserves TLS verification unconditionally).
  2. Supervised Bridge connection lifecycle (`DISCONNECTED`, `CONNECTING`, `CONNECTED`, `DEGRADED`, `RECONNECTING`, `AUTH_REQUIRED`) with bounded exponential backoff + jitter, health probes, cancellation, redacted diagnostics, and read-only pending-approval reconciliation on reconnect.
  3. Android `BackendConnectionConfig.validateEndpointUrl(...)` helper to enforce safe URL parsing without breaking existing LAN/debug unit tests or changing installed APK defaults.
  4. Full local controlled-disruption/recovery acceptance suite (`WS-1C`).
