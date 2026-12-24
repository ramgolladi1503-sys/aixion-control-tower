# Poket P0-M1 v1.45 — Prioritized Failure-Injection Matrix

| Priority | Scenario | Current Coverage | Expected Fail-Closed Outcome | v1.45 Test Action |
|---|---|---|---|---|
| **P0** | Backend restart during pending approval | `test_p0_m1_restart_recovery_while_pending_and_single_decision` (`PASS`) | `PENDING_REVIEW` and `review_fingerprint` survive reload; single decision succeeds; replay/conflict `409` | Run live `launchctl kickstart -k com.aixion.poket-staging-backend` with pending request |
| **P0** | Heartbeat loss / expired `60s` invocation lease | Observed live in v1.41 (`approval_ce765e859d61` → `409`) | Backend rejects late decision `409` (`Connector invocation is no longer live`); Android shows exact `detail` above footer | Add automated lease-expiry test without touching `60s`/`600s` TTLs |
| **P0** | Token revoked mid-session | Proven live in v1.42/v1.43 (`200→401`) & `test_revoked_token_enters_auth_required_and_halts_retries` | Bridge enters `AUTH_REQUIRED` with zero retry loop; hook denies fail-closed | Verify mid-wait revocation halts heartbeat immediately |
| **P1** | Tunnel restart during pending approval | `v1.40` restart recovered `HTTP 200` | Bridge transitions `DEGRADED → RECONNECTING → CONNECTED`; no duplicate claim | Inject tunnel restart while `PENDING_REVIEW` |
| **P1** | Duplicate FCM delivery | `notification_id` hash deduplication in `ControlTowerMessagingService` | Single visible alert; tapping stale/completed item shows actual status | Send duplicate `DECISION_CONFIRMED` and verify no `"Approval needed"` text |
| **P1** | `401` session expiry on Android | `pixel_v141_folded_login_cellular.png` | Red centered `"Your session expired. Please sign in again."`, zero silent retries | Confirm `ApprovalDetail` redirects cleanly to login on `401` |
| **P2** | Offline/reconnect on Bridge | `test_healthy_offline_restored_and_reconciled_lifecycle` (`PASS`) | Bounded exponential backoff + jitter; read-only reconciliation on restore | Test cancellation during backoff sleep |
