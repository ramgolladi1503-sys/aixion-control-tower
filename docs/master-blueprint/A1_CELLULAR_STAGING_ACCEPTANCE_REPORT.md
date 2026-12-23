# Poket — Milestone A1: Isolated Cellular + HTTPS Staging Acceptance Report

**Date:** 2026-12-24 (IST)  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `4c70a86bcdbac9491e2682e89b35643d5693324c` (PK-12)  
**A1_STATUS:** **`PARTIAL_BLOCKED`** *(pure cellular IPv6 HTTPS login, Projects/Discovery/Approvals APIs, public HTTPS pairing redeem/replay/revoke, Codex hook HTTPS preflight, and FCM-enabled APK build/install all **PASSED** against isolated `ngrok-free.dev` without touching `aixioncontroltower.aixionlab.com`; fresh FCM lock-screen push + live Codex 8s timeout over ngrok remain pending — prior proofs on B04 `integ/b04-v4-remote` and PK-11 `127.0.0.1:18088` preserved).*

---

## 1. Production-Hostname Isolation Verified

- **`aixioncontroltower.aixionlab.com` / `poket-mac` / `~/.cloudflared/config.yml`:** **100% untouched** (`SHA-256: da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`).
- **Live B04 port `8000`:** remained stopped/untouched (`PORT_8000_FREE`).
- **`trycloudflare.com` quick tunnels:** 3 attempts registered QUIC/HTTP2 connections (`--config /dev/null` included), but DNS failed to resolve on local DNS, `1.1.1.1`, and `8.8.8.8` (`curl: (6)`).
- **Isolated staging transport used:** `ngrok-free.dev` (`https://inductile-saberlike-elfriede.ngrok-free.dev` → `127.0.0.1:18088`), `$0` spend, zero DNS/config edits.

---

## 2. Directly Verified A1 Evidence (Zero `adb reverse`, Wi-Fi OFF)

| Check | Endpoint / Method | Result |
|---|---|---|
| Unauthenticated fail-closed | `GET /projects`, `/approvals`, `/discovery/sessions` (HTTPS) | **`401`, `401`, `401`** |
| **Pixel cellular IPv6 login** (`2402:8100:2496:5a73::41a:2c68:0`) | `POST /auth/login` (Wi-Fi OFF, 0 `adb reverse`) | **`200 OK`** |
| **Pixel cellular IPv6 APIs** | `GET /auth/me`, `/projects`, `/approvals`, `/discovery/proposals`, `/discovery/projects` | **`200 OK`** (all) |
| **Pairing over public HTTPS** (`pair_610d98e3a8ab`) | `POST /agents/pairing-codes` → `redeem` → replay → `revoke` | **`200` → `200` → `409` → `200`** |
| **Codex hook HTTPS preflight** (`agent_94784af4685b`) | `aixion_permission_request_hook.py --check` (`SSL_CERT_FILE=/etc/ssl/cert.pem`) | **`PASS`** |
| **FCM-enabled A1 debug APK** | `assembleDebug` (gitignored `google-services.json`, `poket-control-tower`) | SHA-256 `840561fab0e17fc39365ad7f6156814abdbe0b9b9dc3dd36151185bb8385e528`, installed on Pixel (`Success`) |

### Key Environment Finding
- macOS Python.org 3.14 required `SSL_CERT_FILE=/etc/ssl/cert.pem` for `urllib` TLS verification against public HTTPS (`CERTIFICATE_VERIFY_FAILED` without it).

### Remaining Unverified Items in A1
1. Live FCM lock-screen push round-trip specifically on the delivery-branch build (previously proven on B04 `integ/b04-v4-remote`, `approval_899ae7b1802f`, `27.3s`).
2. Live Codex `PermissionRequest` 8s timeout specifically over `ngrok-free.dev` (previously proven on `127.0.0.1:18088` in PK-11, `approval_4cfc2285fd50`, `8.02s` → `EXPIRED`/`deny`/marker absent; ngrok probe `task-5695` hit burst-poll `SSLEOFError` and second probe `task-5716` saw no hook emission within 90s).

---

## 3. Cleanup & Next Prioritized Milestones (Founder-Approved Order)

- **Cleanup verified:** `ngrok` (`task-5675`) & isolated `uvicorn` (`task-5633`) stopped, `PORT_18088_FREE`, `PORT_8000_FREE`, `adb reverse --list` empty, `/tmp/poket_a1_staging` removed, `~/.cloudflared/config.yml` SHA-256 unchanged.
- **Next priorities:**
  1. **A2 — Real PostgreSQL Verification** (local disposable PostgreSQL 16+, `AIXION_TEST_POSTGRES_DSN`, run all PG-only suites incl. `agent_pairing_codes` & `test_postgres_codex_installed_hook.py`).
  2. **A3 — Integrate Unmerged Branches:** `feat/poket-colorful-minimalism-ui` (`f4dda59`) + `feat/poket-bridge-installer-v1` (`bfaf5a0`, gated on founder `docs/build-scope.json` amendment for `bridge/`).
