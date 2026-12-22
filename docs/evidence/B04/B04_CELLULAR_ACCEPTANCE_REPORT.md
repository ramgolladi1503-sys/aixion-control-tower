# B04 Remote-First Live Cellular Acceptance Report

**Date:** 2026-12-23 (IST) / 2026-12-22T21:43Z  
**Branch:** `integ/b04-v4-remote`  
**Verdict:** `PASS_FOREGROUND_CELLULAR` (background/lock-screen FCM push deferred until Firebase credentials are supplied)

## Architecture Verified

```text
Pixel 10 Pro Fold (Cellular only, Wi-Fi off, USB unplugged, 0 adb reverse rules)
  ↓ HTTPS (2402:8100:2a2e:2bdc::/64)
https://aixioncontroltower.aixionlab.com
  ↓ Cloudflare Tunnel `poket-mac` (Free tier, 4/4 QUIC connections, 0 inbound router ports)
Mac Control Tower Backend (`127.0.0.1:8000`, `AIXION_AUTH_ENABLED=true`, `AIXION_TRUST_ENFORCEMENT=true`, `AIXION_DEV_SESSION_BOOTSTRAP=false`)
  ↓
Native Provider Hooks (`Antigravity` PreToolUse, `Codex` PermissionRequest)
```

- **Registrar:** Spaceship (`aixionlab.com`, DNSSEC disabled before nameserver cutover).
- **DNS:** Cloudflare Free (`martha.ns.cloudflare.com`, `tanner.ns.cloudflare.com`), preserving all existing GitHub Pages and email-forwarding records.
- **CGNAT Proof:** Reliance JioFiber (`AS55836`) exhibits multi-layer RFC1918 hops before egress, making outbound Cloudflare Tunnel necessary without paid hosting.
- **Public Security Checks:**
  - `GET /health` → `HTTP 200`
  - `GET /approvals` (unauthenticated) → `HTTP 401`
  - `POST /auth/dev-bootstrap` → `HTTP 404`

## Live Cellular Test Results

| Test | Provider | Approval ID | Pixel Cellular Tap | Backend Decision | Agent Result | Replay Check | Marker Outcome | Verdict |
|---|---|---|---|---|---|---|---|---|
| **Test A** | **Antigravity** | `approval_84b254df2e15` | `APPROVED` (`2402:8100:2a2e:2bdc::/64`) | `HTTP 200` | `consume` → `HTTP 200` | `HTTP 409 Conflict` | `/tmp/b04_cellular_agy_approve.txt` **present** (`26` B) | **PASS** |
| **Test B** | **Codex** (`codex-cli 0.167.0`) | `approval_e871a697b5a9` | `DENIED` (`2402:8100:2a2e:2bdc::/64`) | `HTTP 200` | `decision` poll → `HTTP 200`; PTY: *"denied by the Control Tower. It did not run."* | `HTTP 409 Conflict` | `/tmp/b04_cellular_codex_deny.txt` **absent** | **PASS** |

## Evidence Integrity & Limitations

1. No passwords, bearer tokens, tunnel credentials, `cert.pem`, or full client IPv6 host identifiers are committed.
2. **Background/lock-screen FCM push** is **not** claimed here; it remains a separate follow-up requiring `google-services.json` and Firebase service-account credentials.
3. **UX follow-up:** `AuthViewModel.kt` currently shows `"Session expired"` on `POST /auth/login` HTTP `401` instead of `"Incorrect email or password"`.
4. **Local hook routing:** During DNS propagation, Mac-side hook configs pointed to `http://127.0.0.1:8000` while the Pixel connected purely over cellular to `https://aixioncontroltower.aixionlab.com`.
5. **Codex sandbox note:** In `-s workspace-write`, plain `/tmp` writes execute without emitting `PermissionRequest` unless `sandbox_permissions='require_escalated'` is requested.
6. **Governance:** `docs/build-scope.json` remains at `active: "B04"` (no auto-promotion to B05; no merge to `main`).
