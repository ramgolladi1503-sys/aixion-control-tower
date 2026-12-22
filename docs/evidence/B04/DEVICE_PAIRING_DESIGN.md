# Customer-Ready Device Pairing Design (Zero ADB / Zero Manual URL Editing)

**Status:** Architecture design only — ready to implement after B04 remote backend is live.

## Goal
Normal users must pair their Mac and phone in under 60 seconds with **no ADB, no USB cable, no developer mode, no shared Wi-Fi, and no manual API URL editing**.

## Security Flow (Compatible with Existing Auth & `ExternalAgent`)
1. **Mac requests a short-lived single-use pairing code:**
   - Authenticated owner session calls `POST /agents/pairing-codes` with `{provider, project_id, display_name}`.
   - Server generates a cryptographically random code (`>= 128 bits` embedded in a QR payload, or 8-char human-readable code with strict rate limit), stores only `SHA-256(code)`, `expires_at` (`now + 5 min`), `used_at = NULL`, `workspace_id`, `project_id`, and `created_by_user_id`.
2. **Phone scans QR (or enters code):**
   - Phone calls `POST /agents/pairing-codes/redeem` (authenticated reviewer session + device metadata).
   - Server atomically verifies:
     - Code exists, `SHA-256` matches (constant-time compare).
     - `used_at IS NULL` (single-use; replay returns **`HTTP 409`**).
     - `expires_at > now` (expired returns **`HTTP 409`**).
     - Same `workspace_id` / authorized owner (unauthorized device returns **`HTTP 403`**).
   - In one transaction: sets `used_at = now`, creates/binds the `ExternalAgent` credential scoped strictly to `project_id` + 5 approval actions, records audit event `agent.paired`.
3. **Mac retrieves one-time credential & stores in macOS Keychain:**
   - Mac polls authenticated `GET /agents/pairing-codes/{id}/status` once; receives the one-time agent token over TLS, stores directly in Keychain (never logged, never written to repo).
4. **Revocation:**
   - Owner taps **Revoke** in Poket (`POST /agents/{agent_id}/token/revoke`) — immediately invalidates the Mac token (`HTTP 401`) and logs `agent.token_revoked`.

## Required Security Tests Before Release
- Expired pairing code rejected (`409`).
- Replayed pairing code rejected (`409`).
- Cross-workspace / unauthorized device redemption rejected (`403`).
- Revoked agent token rejected (`401`).
- Zero plaintext pairing codes or agent tokens persisted or logged.
