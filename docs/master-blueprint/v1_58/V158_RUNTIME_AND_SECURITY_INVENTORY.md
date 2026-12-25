# Poket v1.58 — Runtime & Dependency Inventory

- **Third-Party Python Packages:** None (`[]`). All bundled modules (`poket_bridge.py`, `connectivity.py`, `desktop_operator.py`, `desktop_onboarding.py`, and all 3 desktop adapters under `integrations/`) use Python stdlib only.
- **Bundled Runtime:** CPython `3.12.16` (`arm64` / `macos-aarch64-none`, build tag `20261124`)
- **Provenance:** Local uv cache (`astral-sh/python-build-standalone`, `~/.local/share/uv/python/cpython-3.12.16-macos-aarch64-none`)
- **Binary SHA-256 (`bin/python3.12`):** `5876b6b67134e32522aea8d9a17cd505dd2cbbdce657a508b09344c24c068be9`
- **License:** `PSF-2.0` (bundled at `/usr/local/poket-bridge/THIRD_PARTY_NOTICES.txt`)
- **System Libraries Linked:** `/System/Library/Frameworks/CoreFoundation.framework`, `/System/Library/Frameworks/SystemConfiguration.framework`, `/usr/lib/libSystem.B.dylib`, `/usr/lib/libz.1.dylib`, `/usr/lib/libedit.3.dylib`, `/usr/lib/libncurses.5.4.dylib`, `/usr/lib/libpanel.5.4.dylib`
- **Non-System Dylib Links:** `0` (verified by `otool -L` inside `build_self_contained_pkg.sh`)
- **Supported Architecture:** `arm64` (macOS 14.0+); `x86_64` and `universal2` are **unsupported / untested**.
