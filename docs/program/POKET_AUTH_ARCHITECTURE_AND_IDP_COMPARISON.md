# Poket Authentication Architecture & IdP Comparison

- **Branch:** `feat/dev-session-bootstrap`
- **Date:** `2026-12-21`
- **Scope:** Research & backlog only — **no** external IdP cloned, installed, or integrated.

## 1. Current Authentication Architecture & Observed Failures

- **Android token storage:** `AuthSession` stores a single opaque bearer token encrypted via Android Keystore (`SecureStringPreferences`, alias `com.aixion.controltower.auth.session.v1`).
- **Backend session model:** Custom email/password login (`POST /auth/login`), email verification (`POST /auth/verify-email`), opaque `secrets.token_urlsafe(48)` hashed session tokens stored in SQLite/PostgreSQL (`SessionToken`, default multi-day TTL), validated via `GET /auth/me` and revoked per-device via `POST /auth/logout`.
- **Navigation gate:** `AuthSessionGate` routes `Route.Auth -> Route.Home` only when `authenticated && sessionChecked`.
- **Observed friction / gaps:**
  1. Repeated manual email/password + verification-code setup on every disposable emulator wipe.
  2. No OAuth2/OIDC refresh token rotation — when an opaque bearer token expires, the user is logged out completely.
  3. No built-in multi-organization SSO, passkey/WebAuthn MFA, or device-bound proof-of-possession (DPoP).
  4. Default debug base URL (`10.0.2.2:8000`) causes immediate login failure if a test backend runs on another port or without `adb reverse`.

## 2. Solution Implemented (Local Development Only)

- **Endpoint:** `POST /auth/dev-bootstrap` (disabled by default — returns `404` unless `AIXION_DEV_SESSION_BOOTSTRAP=true`, non-production environment, non-PostgreSQL SQLite backend, and loopback client IP `127.0.0.1`/`::1`).
- **Security properties:** Issues a real revocable 2-hour bearer session for disposable `dev-emulator@example.com` (random password generated on creation; zero credentials embedded in APK). All normal backend auth checks (`401` unauthenticated, role/workspace checks, `review_fingerprint`) remain 100% enabled.
- **Android gate:** `DevSessionBootstrap.isAllowed(BuildConfig.DEBUG, BuildConfig.AIXION_API_BASE_URL)` returns `false` unconditionally in release builds and for any non-HTTP or non-loopback host.

## 3. IdP Comparison: Keycloak vs. authentik vs. ZITADEL

| Criterion | Keycloak | authentik | ZITADEL |
|---|---|---|---|
| **Android integration** | Mature (`AppAuth-Android`, Chrome Custom Tabs) | Good (`AppAuth-Android` / standard OIDC) | Good (`AppAuth-Android` / standard OIDC + native APIs) |
| **OAuth2 / OIDC + PKCE** | Full RFC 7636 PKCE, DPoP support | Full OAuth2/OIDC + PKCE | Full OAuth2/OIDC + PKCE, native PATs |
| **Token refresh & session restoration** | Rotating refresh tokens, offline sessions | Rotating refresh tokens, configurable policies | Refresh tokens + event-sourced session API |
| **Device authentication** | Device Authorization Grant (RFC 8628), WebAuthn | Device flow, WebAuthn/passkeys | Device flow, passkeys/FIDO2 |
| **Multi-user & org support** | Realms + Organizations (v26+) | Tenants / Groups / Blueprints | First-class Organizations & Projects (B2B-native) |
| **Deployment complexity** | Medium–High (JVM, heavier RAM ~512MB–1GB+) | Medium (Python/Go + Postgres + Redis) | Low–Medium (single Go binary + Postgres) |
| **Migration effort from current Poket auth** | Medium–High (JWKS validation, realm/org mapping) | Medium (OIDC discovery + user ID mapping) | **Low–Medium** (clean Go footprint, orgs map directly to `workspace_id`) |

## 4. Prioritized Authentication Improvement Backlog

1. **P0 (Done in this branch):** Debug-only loopback dev session bootstrap for emulator velocity without disabling auth.
2. **P1:** Add OAuth2/OIDC + PKCE design spike (evaluate ZITADEL vs. Keycloak against self-hosted Postgres RAM budget).
3. **P2:** Add rotating short-lived access tokens + Keystore-backed refresh tokens so mobile sessions survive restarts cleanly.
4. **P3:** Bind mobile approval sessions to device-attestation / hardware-backed passkey re-verification for high-risk approvals.
