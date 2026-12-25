# Poket v1.57 — Next Live Authorization

- **Date:** 2026-12-25
- **Completed in v1.57:** Self-service onboarding engine (`bridge/desktop_onboarding.py`), adversarial unit tests, design/contract docs. **Zero live installs performed on real user workspaces.**

## Single Recommended Next Authorization

Authorize **one bounded live self-service onboarding proof** in a disposable workspace using `bridge/desktop_onboarding.py` (`plan` → `install` → verify `INSTALLED_UNVERIFIED` → `uninstall` → confirm clean restore), plus one optional **Pixel LTE smoke** to promote `INSTALLED_UNVERIFIED` → `CONNECTED_VERIFIED` — preserving zero edits to global configs.
