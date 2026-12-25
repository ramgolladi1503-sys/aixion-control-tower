# Poket v1.57 — Onboarding Next Live Authorization

- **Date:** 2026-12-25
- **Completed:** Hardened `/api/onboarding/*` local API + `Connect Desktop Apps` UI panel + security attack tests + full offline regression suite.

## Single Narrow Next Authorization

Authorize **one bounded real-user onboarding smoke** in a fresh disposable workspace using the local Poket Bridge web UI (`poket_bridge.py serve --port 0`), verifying clicking **Preview Changes → Consent → Connect & Install → Check Status → Disconnect** in a real browser, with zero global config mutations and zero real user workspace edits.
