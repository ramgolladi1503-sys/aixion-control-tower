# B04 CGNAT Evidence & Spaceship DNS Rollback Record

**Captured:** 2026-12-23  
**Domain:** `aixionlab.com` (Registrar: Spaceship)  
**Permanent hostname:** `aixioncontroltower.aixionlab.com`

## 1. Confirmed CGNAT Evidence
- **ISP:** `AS55836 Reliance Jio Infocomm Limited` (JioFiber)
- **Mac LAN IP:** `192.168.29.235`
- **Home router gateway:** `192.168.29.1`
- **Traceroute hops to `1.1.1.1`:**
  - Hop 1: `192.168.29.1` (`3.867 ms` — home router, RFC1918)
  - Hop 2: `10.203.64.1` (`9.574 ms` — ISP CGNAT, RFC1918)
  - Hop 3: `172.31.2.118` (`18.665 ms` — ISP CGNAT, RFC1918)
  - Hop 4: `192.168.153.238` (`16.233 ms` — ISP CGNAT, RFC1918)
- **Observed public IPv4:** `49.37.134.83` (shared CGNAT IPv4; inbound IPv4 port forwarding blocked)
- **Observed public IPv6:** `2405:201:c032:f09d:d9d9:94dd:e6f7:52e5` (dynamic consumer prefix)
- **Conclusion:** Multi-hop RFC1918 CGNAT confirmed by traceroute (router WAN IP lies inside `10.203.x.x` carrier NAT). Outbound-initiated Cloudflare Tunnel is the minimum zero-cost (\$0/mo) connectivity layer.

## 2. Exact Spaceship DNS Snapshot (Before Any Change)
- **CRITICAL — DNSSEC IS CURRENTLY ENABLED:**
  - `DS` record: `26271 13 2 A187838DFD807F4138EADC0F35F83611E7C16E348455EEDA7F5CC3A E69B0B7E`
  - **MUST disable DNSSEC in Spaceship BEFORE switching nameservers to Cloudflare** (otherwise `aixionlab.com` will fail globally with `SERVFAIL`). Re-enable DNSSEC in Cloudflare after activation.
- **Authoritative Nameservers:** `launch1.spaceship.net.`, `launch2.spaceship.net.`
- **Apex `A` (`@`):** `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153` (GitHub Pages — keep gray-cloud / DNS-only on Cloudflare)
- **`CNAME` (`www`):** `ramgolladi1503-sys.github.io.` (keep gray-cloud / DNS-only on Cloudflare)
- **`MX` (`@`):** `0 mx1.efwd.spaceship.net.`, `0 mx2.efwd.spaceship.net.` (Spaceship email forwarding)
- **`TXT` (`@`):** `"v=spf1 include:spf.efwd.spaceship.net ~all"` and `"google-site-verification=ajSir-mGNt0eXpFI57feh6GvLY2E7qM16MCm7wDVUKk"`
- **`A` (`aixioncontroltower`):** `192.168.29.235` (LAN-only — replaced by proxied Cloudflare Tunnel CNAME)
- **`TXT` (`_acme-challenge.aixioncontroltower`):** `"nh1th-pLQUmk5_EgNclT5PTZaADxpNqOL2KS32SS1bo"` (historical ACME DNS-01 challenge)

## 3. Rollback Procedure
If any issue occurs after switching nameservers at Spaceship:
1. Log in to **Spaceship → Domain Manager → `aixionlab.com` → Nameservers**.
2. Switch back from Cloudflare nameservers to **Spaceship Basic DNS** (`launch1.spaceship.net` / `launch2.spaceship.net`).
3. Verify all original records (`@`, `www`, `MX`, `TXT`, `aixioncontroltower`) restore intact.
4. Unload the LaunchAgent on the Mac: `launchctl unload -w ~/Library/LaunchAgents/com.aixion.cloudflared.plist`.
