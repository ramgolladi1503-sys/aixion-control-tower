# Poket Persistent Staging Connectivity Runbook (Option A — v1.40)

**Public Staging Endpoint:** `https://staging-poket.aixionlab.com/`
**Local Origin:** `http://127.0.0.1:18088`
**Dedicated Tunnel:** `poket-staging` (`36892121-f43a-4047-9f6a-8e3217cb85b8`)
**Production Isolation:** Does NOT touch `aixioncontroltower.aixionlab.com`, port `8000`, or `~/.cloudflared/config.yml`.

> **Availability Note:** Single-Mac development staging endpoint. **NOT 24/7** when the host Mac sleeps or is powered off.

## File Locations (Outside Git, Restricted Permissions)

- Tunnel config: `~/.cloudflared/poket-staging/config.yml` (`0600`)
- Tunnel credentials: `~/.cloudflared/poket-staging/credentials.json` (`0600`)
- Staging backend wrapper: `~/.poket-staging/run-staging-backend.sh` (`0700`)
- Staging SQLite DB: `~/.poket-staging/data/poket_staging.db`
- Logs: `~/.poket-staging/logs/{backend,cloudflared}.{out,err}.log`
- LaunchAgents:
  - `~/Library/LaunchAgents/com.aixion.poket-staging-backend.plist`
  - `~/Library/LaunchAgents/com.aixion.poket-staging-cloudflared.plist`

## Operations Commands

```bash
# Status
launchctl list | grep poket-staging
curl -sS https://staging-poket.aixionlab.com/health

# Restart independently (automatic recovery)
launchctl kickstart -k gui/$(id -u)/com.aixion.poket-staging-backend
launchctl kickstart -k gui/$(id -u)/com.aixion.poket-staging-cloudflared

# Stop
launchctl unload ~/Library/LaunchAgents/com.aixion.poket-staging-cloudflared.plist
launchctl unload ~/Library/LaunchAgents/com.aixion.poket-staging-backend.plist

# Start
launchctl load ~/Library/LaunchAgents/com.aixion.poket-staging-backend.plist
launchctl load ~/Library/LaunchAgents/com.aixion.poket-staging-cloudflared.plist

# Uninstall (clean removal without touching prod)
launchctl unload ~/Library/LaunchAgents/com.aixion.poket-staging-cloudflared.plist
launchctl unload ~/Library/LaunchAgents/com.aixion.poket-staging-backend.plist
rm -f ~/Library/LaunchAgents/com.aixion.poket-staging-*.plist
# Optional: cloudflared tunnel delete poket-staging
```

## Build Development Android APK Against Staging

```bash
cd mobile/android
./gradlew assembleDebug -PAIXION_API_BASE_URL=https://staging-poket.aixionlab.com/ -PAIXION_FIREBASE_CONFIG_ENABLED=true
```
*(Release/production defaults remain unchanged.)*
