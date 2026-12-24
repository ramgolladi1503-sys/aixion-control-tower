# Poket v1.55 Option B — Diagnostic Push Endpoint Security & Compatibility Note

## Endpoint
- **`POST /notifications/test-push`** (`backend/app/notifications.py`)
- **Default state:** **Disabled** (`POKET_STAGING_DIAGNOSTIC_PUSH_ENABLED` absent/false/malformed → HTTP `403`).
- **Production guard:** Rejects HTTP `403` when `settings.is_production` or `settings.profile == "production"`, even if `POKET_STAGING_DIAGNOSTIC_PUSH_ENABLED=true`. Does not infer staging from `Host`.

## Authentication, Scope & Rate Limits
- **Auth:** Reuses `require_owner` (`401` unauthenticated, `403` non-owner).
- **Strict request schema (`extra="forbid"`):** Only `device_id` (opaque ID `^[A-Za-z0-9_-]+$`, `1..128` chars). Rejects raw tokens, arbitrary title/body, approval IDs, URLs, or extra fields (`422`).
- **Owner/workspace scoping:** Single registered device owned by caller (`404` for unknown/foreign device ID; no fan-out).
- **Durable rate limits (`auth_rate_limit_buckets`, `BEGIN IMMEDIATE`, keyed HMAC digest):**
  - `1` attempt per owner+device per `600s` (10 min)
  - `5` attempts per owner per `86400s` (24 hr)
  - Returns safe `HTTP 429` with `Retry-After`.

## Fixed Non-Actionable Payload & Android Compatibility
- `title`: `"Poket staging diagnostic"`
- `body`: `"Test notification — no action required"`
- `data`: `notification_id`, `entity_type: "diagnostic_test"`, `entity_id`, `notification_kind: "DIAGNOSTIC_TEST"`
- **Side effects:** Zero approval, agent task, lease, or notification DB rows created.
- **Android compatibility note:** Release-one `ControlTowerMessagingService.kt` routes only `entity_type == "approval_request"`, so it safely ignores `entity_type == "diagnostic_test"` (no approval deep link or action buttons). Handset-visible banner display for `DIAGNOSTIC_TEST` would require a separate Android opt-in change; **even without a banner, deploying this route lets staging safely exercise FCM v1 `UNREGISTERED` auto-purge.**

## Token Invalidation Safety
- Reuses `_send_fcm_to_token()` and `_classify_fcm_error_response()`.
- Purges via compare-and-delete (`current.token == attempted_token`) **only** on structured `FCM_TOKEN_UNREGISTERED`. Audits `notification.device_token_invalidated` with `source: "diagnostic_test_push"`.
- Bare HTTP `404`, `SENDER_ID_MISMATCH`, `FCM_AUTH_ERROR`, transient errors, and in-flight rotated tokens never purge a healthy device.
