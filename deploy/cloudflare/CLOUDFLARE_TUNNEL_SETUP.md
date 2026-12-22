# Cloudflare Tunnel Setup — `https://aixioncontroltower.aixionlab.com`

**Architecture:** Mac at home (outbound-only `cloudflared` tunnel, zero inbound router ports) → Cloudflare Edge (Free tier \$0/mo, automatic TLS) → `https://aixioncontroltower.aixionlab.com` → Poket Android on cellular data.

**No live DNS edits or purchases have been performed.**

## 1. Preserved Live DNS Inventory (`aixionlab.com` — 2026-12-23)

Current nameservers: `launch1.spaceship.net`, `launch2.spaceship.net`

| Type | Host | Value | Action if Moving DNS to Cloudflare |
|---|---|---|---|
| `A` | `@` | `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153` | **Preserve** (GitHub Pages — set Proxy **DNS only / gray cloud**) |
| `CNAME` | `www` | `ramgolladi1503-sys.github.io.` | **Preserve** (Proxy **DNS only / gray cloud**) |
| `MX` | `@` | `0 mx1.efwd.spaceship.net.`, `0 mx2.efwd.spaceship.net.` | **Preserve** (Spaceship email forwarding) |
| `TXT` | `@` | `v=spf1 include:spf.efwd.spaceship.net ~all` | **Preserve** (SPF) |
| `TXT` | `@` | `google-site-verification=ajSir-mGNt0eXpFI57feh6GvLY2E7qM16MCm7wDVUKk` | **Preserve** |
| `A` | `aixioncontroltower` | `192.168.29.235` *(private LAN only)* | **Replace** via `cloudflared tunnel route dns` (proxied CNAME) |

> **Required Cloudflare Free-tier note:** Cloudflare Tunnel requires `aixionlab.com` authoritative DNS to point to Cloudflare's free nameservers. Your **domain registration stays at Spaceship** (cost: **\$0/mo**).

## 2. Install & Authenticate `cloudflared` (Founder Actions)

```sh
brew install cloudflared
cloudflared tunnel login
cloudflared tunnel create poket-mac
```

Copy `deploy/cloudflare/config.yml.example` → `~/.cloudflared/config.yml`, fill in your tunnel UUID and username, then route the permanent hostname:

```sh
cloudflared tunnel route dns poket-mac aixioncontroltower.aixionlab.com
```

Install the LaunchAgent for automatic startup and reconnect recovery:
- Copy `deploy/cloudflare/com.aixion.cloudflared.plist.example` → `~/Library/LaunchAgents/com.aixion.cloudflared.plist`
- Replace `YOUR_USERNAME` and run:
```sh
launchctl load -w ~/Library/LaunchAgents/com.aixion.cloudflared.plist
```

## 3. Start the AUTH-ENABLED Local Backend (NEVER Dev Bootstrap!)

Before pointing the tunnel at port `8000`, ensure the local backend runs with:
- `AIXION_AUTH_ENABLED=true`
- `AIXION_TRUST_ENFORCEMENT=true`
- `AIXION_DEV_SESSION_BOOTSTRAP=false`
- Bound strictly to `127.0.0.1:8000` (never `0.0.0.0`).

## 4. Verify Remote Security (Off Wi-Fi / Cellular)

```sh
curl -sS https://aixioncontroltower.aixionlab.com/health        # -> {"status":"ok","service":"aixion-control-tower"}
curl -i  https://aixioncontroltower.aixionlab.com/approvals     # -> HTTP 401
curl -i -X POST https://aixioncontroltower.aixionlab.com/auth/dev-bootstrap  # -> HTTP 404
```

## 5. Build Foreground-Only Remote APK (No Firebase Required Yet)

```sh
cd /Users/madhuram/AixionLab/poket-b04-integ-wt/mobile/android
./gradlew assembleDebug \
  -PAIXION_API_BASE_URL=https://aixioncontroltower.aixionlab.com/
```
Install on the Pixel, **unplug USB**, **disable Wi-Fi**, sign in over cellular, and run the live Antigravity (**Approve → resumes**) and Codex (**Deny → blocks**) acceptance tests.
