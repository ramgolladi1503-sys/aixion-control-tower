# Founder Step-by-Step Setup Guide — Render, Spaceship DNS & Firebase (B04)

**No credentials should ever be pasted into chat.** Configure every secret directly in Render and your local gitignored file.

## Step 1 — Render Managed HTTPS Hosting (`api.aixionlab.com`)
1. Sign in to [dashboard.render.com](https://dashboard.render.com) → **New** → **Blueprint**.
2. Select repository **`ramgolladi1503-sys/aixion-control-tower`**.
3. Select branch **`integ/b04-v4-remote`**.
4. Render detects `render.yaml` and proposes:
   - PostgreSQL database: **`poket-control-tower-db`** (`basic-256mb`)
   - Web service: **`poket-control-tower-api`** (`starter`, `backend/Dockerfile`, health check `/health`)
5. **Before clicking Apply**, review the estimated monthly cost (~\$7/mo web + ~\$7/mo Postgres = ~\$14/mo) and confirm authorization.
6. In **Environment** / **Secret Files** on `poket-control-tower-api`:
   - Upload Firebase service-account JSON as secret file **`/etc/secrets/firebase-service-account.json`**.
   - Set **`AIXION_FCM_PROJECT_ID`** to your Firebase project ID.
   - Set **`GOOGLE_APPLICATION_CREDENTIALS`** to `/etc/secrets/firebase-service-account.json`.
   - Confirm **`AIXION_DEV_SESSION_BOOTSTRAP=false`**, **`AIXION_AUTH_ENABLED=true`**, **`AIXION_TRUST_ENFORCEMENT=true`**.
7. **Verify Step 1:** `curl -sS https://<render-default-url>/health` returns `{"status":"ok","service":"aixion-control-tower"}` and `curl -i https://<render-default-url>/approvals` returns **`HTTP 401`**.

## Step 2 — Spaceship DNS (`api.aixionlab.com`)
1. In Render → `poket-control-tower-api` → **Settings** → **Custom Domains** → add **`api.aixionlab.com`**.
2. Copy the `CNAME` target shown by Render (e.g., `poket-control-tower-api.onrender.com`).
3. Log in to **Spaceship → Domain Manager → `aixionlab.com` → Advanced DNS**.
4. Add **one** record (do **NOT** touch existing `@` GitHub Pages `185.199.108.153–111.153` records):
   - **Type:** `CNAME`
   - **Host:** `api`
   - **Value:** `<render-cname-target>`
   - **TTL:** `300`
5. **Verify Step 2:**
   - `curl -sS https://api.aixionlab.com/health` → `{"status":"ok","service":"aixion-control-tower"}`
   - `curl -i https://api.aixionlab.com/approvals` → **`HTTP 401`**
   - `curl -i -X POST https://api.aixionlab.com/auth/dev-bootstrap` → **`HTTP 404`**

## Step 3 — Firebase Cloud Messaging (FCM HTTP v1)
1. Go to [console.firebase.google.com](https://console.firebase.google.com) → **Create/select project** (free Spark tier is sufficient for FCM).
2. Add Android app **`com.aixion.controltower.debug`** (and **`com.aixion.controltower`** for release).
3. Download **`google-services.json`** and place it locally (gitignored) at:
   `mobile/android/app/google-services.json`
4. In Firebase **Project Settings → Service accounts → Generate new private key**, upload that JSON to Render as **`/etc/secrets/firebase-service-account.json`** (do not commit it or paste it in chat).
5. Verify IAM role on that service account is limited to **`roles/firebasecloudmessaging.admin`** (or `cloudmessaging.messages.create`).

## Step 4 — Build Remote-Enabled Android APK (No ADB Reverse!)
```sh
cd /Users/madhuram/AixionLab/poket-b04-integ-wt/mobile/android
./gradlew assembleDebug \
  -PAIXION_FIREBASE_CONFIG_ENABLED=true \
  -PAIXION_API_BASE_URL=https://api.aixionlab.com/
```
Install on your Pixel, **unplug USB**, **disable Wi-Fi** (use cellular data only), sign in, confirm FCM permission granted, and run the live Antigravity (**Approve → resumes**) and Codex (**Deny → blocks**) remote tests.
