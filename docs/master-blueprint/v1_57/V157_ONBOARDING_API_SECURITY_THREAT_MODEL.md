# Poket v1.57 — Onboarding API Security Threat Model

- **Date:** 2026-12-25
- **Endpoint Scope:** `/api/onboarding/{discover,plan,status,install,uninstall}` inside `bridge/poket_bridge.py`

## Mitigations Implemented

| Threat | Mitigation | Verified? |
|---|---|---|
| **Public tunnel exposure** | Checked `https://staging-poket.aixionlab.com/api/onboarding/{discover,install}` → **`404`** (not routed through Cloudflare). | Yes |
| **Non-loopback network access** | `create_server()` rejects non-loopback bind hosts; handler additionally verifies `client_address[0]` in `{127.0.0.1, ::1, ::ffff:127.0.0.1}`. | Yes |
| **DNS rebinding (`Host` spoof)** | Strict `Host` header validation allowing only `127.0.0.1`, `localhost`, `[::1]`. | Yes (`403`) |
| **Cross-site request forgery (CSRF)** | Server-issued CSPRNG token (`secrets.token_urlsafe(32)`) delivered in-memory via `<meta name="poket-csrf">` (never `localStorage`, query string, or logs); constant-time `hmac.compare_digest` check required on **both** `install` and `uninstall`. | Yes (`403`) |
| **Cross-origin browser POST** | Strict `Origin` validation rejecting non-loopback origins; **zero** permissive CORS headers (`Access-Control-Allow-Origin` omitted). | Yes (`403`) |
| **Clickjacking / MIME sniffing** | `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: ... frame-ancestors 'none'`, `Cache-Control: no-store`. | Yes |
| **TOCTOU / concurrent overwrite** | `install` and `uninstall` accept `expected_sha256` and raise `409 CONFLICT` on mismatch; atomic `0600` temp-file write + backup + rollback. | Yes |
| **Global config / symlink escape** | Rejects `~/.codex`, `~/.gemini`, `~/.claude`, `~/Library/Application Support/Claude`, and symlinks (`409 CONFLICT`). | Yes |
