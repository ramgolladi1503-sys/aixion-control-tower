# B04 Managed HTTPS Hosting & Spaceship DNS Guide (`api.aixionlab.com`)

**Status:** Blueprint prepared only. **No public deployment or live DNS changes performed.**

## Why Managed Container Hosting + PostgreSQL
- `backend/Dockerfile` is already production-hardened (`python:3.12-slim`, non-root `aixion` user, `HEALTHCHECK /health`, `uvicorn app.main:app --host 0.0.0.0 --port 8000`).
- **PostgreSQL** is recommended over SQLite for managed hosting because redeploys/restarts will not risk single-volume lock contention or data loss. The backend already implements `PostgresApprovalDecisionRepository` and `postgres_notification_dispatcher.py`.
- **Render** (Blueprint in `render.yaml`) is the recommended first choice: direct Dockerfile build, automatic Let's Encrypt TLS for `api.aixionlab.com`, managed Postgres, secret file mount for `/etc/secrets/firebase-service-account.json`, zero inbound ports on your Mac.

## Exact Spaceship DNS Steps (After Hosting Service Is Created)
1. In your hosting dashboard, add custom domain **`api.aixionlab.com`** to `poket-control-tower-api`.
2. Copy the exact `CNAME` target shown by the host (e.g., `poket-control-tower-api.onrender.com`).
3. Log in to **Spaceship → Domain Manager → `aixionlab.com` → Advanced DNS**.
4. Add a **single** new record (do **NOT** modify the existing `@` / `185.199.108.153–111.153` GitHub Pages records):
   - **Type:** `CNAME`
   - **Host:** `api`
   - **Value:** `<hosting-service-target>`
   - **TTL:** `300` (5 min during initial verification)
5. Wait for TLS certificate issuance (`https://api.aixionlab.com/health` → `{"status":"ok","service":"aixion-control-tower"}`).
6. Verify unauthenticated protection:
   - `curl -i https://api.aixionlab.com/approvals` → must return **`HTTP 401`**
   - `curl -i -X POST https://api.aixionlab.com/agents/approvals` → must return **`HTTP 401`**
   - `curl -i -X POST https://api.aixionlab.com/auth/dev-bootstrap` → must return **`HTTP 404`**

## Mac Outbound-Only Operation (Zero Inbound Ports)
- Point `~/.config/aixion/` or workspace hook config `api_base_url` to **`https://api.aixionlab.com`**.
- Both Codex (`PermissionRequest`) and Antigravity (`PreToolUse`) initiate outbound HTTPS requests (`POST /agents/approvals`, `GET .../decision`, `POST .../heartbeat`, `POST .../consume`). No port forwarding, ngrok, USB, or ADB reverse is needed.

## Estimated Cost (Before Any Purchase)
- Render Starter web service (~$7/mo) + Basic Postgres (~$7/mo) ≈ **~$14/mo**, or an equivalent free/trial container tier if available. **No spend authorized yet.**
