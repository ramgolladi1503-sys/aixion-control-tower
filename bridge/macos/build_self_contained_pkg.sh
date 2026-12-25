#!/usr/bin/env bash
set -euo pipefail

# Build a SELF-CONTAINED, UNSIGNED, UNNOTARIZED Apple Silicon (arm64) development
# macOS .pkg for Poket Bridge by bundling a relocatable CPython 3.12+ runtime.
#
# - Zero Homebrew, Xcode, or host Python 3.11+ required on target Mac.
# - Installs ONLY to /usr/local/poket-bridge/ and /usr/local/bin/poket-bridge.
# - NEVER modifies ~/.codex, ~/.gemini, LaunchAgents, or production configs.
# - UNSIGNED DEVELOPMENT BUILD — NOT FOR PRODUCTION.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BRIDGE_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
REPO_ROOT="$(cd "${BRIDGE_DIR}/.." && pwd)"

VERSION="0.3.1-dev-unsigned-arm64"
PKG_VERSION="0.3.1"
IDENTIFIER="com.aixion.poketbridge.dev"
PKG_NAME="PoketBridge-${VERSION}.pkg"
DIST_DIR="${POKET_BRIDGE_DIST_DIR:-/tmp/poket_v1585_bridge_dist}"
EXPECTED_PYTHON_VERSION="${POKET_BRIDGE_EXPECTED_PYTHON_VERSION:-3.12.16}"
EXPECTED_PYTHON_BUILD="20261124"
EXPECTED_PYTHON_BIN_SHA256="5876b6b67134e32522aea8d9a17cd505dd2cbbdce657a508b09344c24c068be9"
BUILD_COMMIT="$(git -C "${REPO_ROOT}" rev-parse HEAD 2>/dev/null || echo "unknown")"

# Locate an existing local relocatable arm64 CPython 3.12 runtime (no silent downloads).
RUNTIME_SRC="${POKET_BRIDGE_RUNTIME_SRC:-}"
if [[ -z "${RUNTIME_SRC}" ]]; then
  for candidate in \
    "${HOME}/.local/share/uv/python/cpython-3.12.16-macos-aarch64-none" \
    "${HOME}/.local/share/uv/python/cpython-3.12-macos-aarch64-none"; do
    if [[ -d "${candidate}" ]]; then
      RUNTIME_SRC="$(cd "${candidate}" && pwd -P)"
      break
    fi
  done
fi

if [[ -z "${RUNTIME_SRC}" || ! -x "${RUNTIME_SRC}/bin/python3" ]]; then
  echo "ERROR: No local relocatable arm64 CPython 3.12 runtime found. Set POKET_BRIDGE_RUNTIME_SRC." >&2
  exit 2
fi

RUNTIME_VERSION="$("${RUNTIME_SRC}/bin/python3" -c 'import platform; print(platform.python_version())')"
RUNTIME_ARCH="$("${RUNTIME_SRC}/bin/python3" -c 'import platform; print(platform.machine())')"
RUNTIME_BUILD="$(cat "${RUNTIME_SRC}/BUILD" 2>/dev/null | tr -d '[:space:]' || echo "unknown")"
RUNTIME_BIN_SHA256="$(/usr/bin/shasum -a 256 "${RUNTIME_SRC}/bin/python3.12" | awk '{print $1}')"

if [[ "${RUNTIME_ARCH}" != "arm64" ]]; then
  echo "ERROR: Expected arm64 runtime, got ${RUNTIME_ARCH}" >&2
  exit 2
fi
if [[ "${RUNTIME_VERSION}" != "${EXPECTED_PYTHON_VERSION}" ]]; then
  echo "ERROR: Expected pinned CPython ${EXPECTED_PYTHON_VERSION}, got ${RUNTIME_VERSION}" >&2
  exit 2
fi
if [[ "${RUNTIME_BUILD}" == "${EXPECTED_PYTHON_BUILD}" && "${RUNTIME_BIN_SHA256}" != "${EXPECTED_PYTHON_BIN_SHA256}" ]]; then
  echo "ERROR: Pinned CPython binary SHA-256 mismatch: ${RUNTIME_BIN_SHA256}" >&2
  exit 2
fi

STAGE_ROOT="$(mktemp -d -t poket_bridge_sc_stage.XXXXXX)"
PAYLOAD_DIR="${STAGE_ROOT}/usr/local/poket-bridge"
BIN_DIR="${STAGE_ROOT}/usr/local/bin"

cleanup() {
  rm -rf "${STAGE_ROOT}"
}
trap cleanup EXIT

mkdir -p "${DIST_DIR}" \
  "${PAYLOAD_DIR}/bin" \
  "${PAYLOAD_DIR}/bridge" \
  "${PAYLOAD_DIR}/web" \
  "${PAYLOAD_DIR}/runtime" \
  "${PAYLOAD_DIR}/integrations/antigravity" \
  "${PAYLOAD_DIR}/integrations/claude" \
  "${PAYLOAD_DIR}/integrations/codex" \
  "${BIN_DIR}"

# 1. Copy relocatable CPython runtime, pruning dev/GUI/test/pip bloat (stdlib only).
/usr/bin/rsync -a \
  --exclude="__pycache__" \
  --exclude="*.pyc" \
  --exclude="test/" \
  --exclude="tests/" \
  --exclude="idlelib/" \
  --exclude="tkinter/" \
  --exclude="turtledemo/" \
  --exclude="pydoc_data/" \
  --exclude="ensurepip/" \
  --exclude="site-packages/" \
  --exclude="lib/python*/config-*/" \
  --exclude="lib/tcl*" \
  --exclude="lib/tk*" \
  --exclude="lib/libtcl*" \
  --exclude="lib/libtk*" \
  --exclude="lib/itcl*" \
  --exclude="lib/thread*" \
  --exclude="lib/tdbc*" \
  --exclude="*_tkinter*" \
  --exclude="include/" \
  --exclude="share/man/" \
  "${RUNTIME_SRC}/" "${PAYLOAD_DIR}/runtime/"

# Verify the copied embedded runtime runs standalone without referencing source path.
"${PAYLOAD_DIR}/runtime/bin/python3" -I -c "import ssl, json, http.server, urllib.request, plistlib, ipaddress; print('RUNTIME_OK')" >/dev/null

# Verify zero non-system dylib links (no Homebrew / /usr/local / external deps).
# Skip the first header line ("<path>:") printed by otool -L.
BAD_DYLIBS="$(/usr/bin/find "${PAYLOAD_DIR}/runtime/lib" \( -name "*.so" -o -name "*.dylib" \) -print0 2>/dev/null \
  | xargs -0 -I{} /usr/bin/otool -L {} 2>/dev/null \
  | grep -v ':$' \
  | grep -E "homebrew|/usr/local|/opt/" || true)"
if [[ -n "${BAD_DYLIBS}" ]]; then
  echo "ERROR: Non-system dylib links detected in bundled runtime:" >&2
  echo "${BAD_DYLIBS}" >&2
  exit 3
fi

# 2. Copy Bridge, v1.57 onboarding engine/operator & stdlib-only governance hook modules.
for mod in poket_bridge.py connectivity.py desktop_operator.py desktop_onboarding.py __init__.py; do
  cp "${BRIDGE_DIR}/${mod}" "${PAYLOAD_DIR}/${mod}"
  cp "${BRIDGE_DIR}/${mod}" "${PAYLOAD_DIR}/bridge/${mod}"
done
cp "${BRIDGE_DIR}/install.sh" "${PAYLOAD_DIR}/install.sh"
cp "${BRIDGE_DIR}/web/index.html" "${PAYLOAD_DIR}/web/index.html"
chmod 755 "${PAYLOAD_DIR}/poket_bridge.py" "${PAYLOAD_DIR}/bridge/poket_bridge.py" "${PAYLOAD_DIR}/install.sh"

touch "${PAYLOAD_DIR}/integrations/__init__.py" \
  "${PAYLOAD_DIR}/integrations/antigravity/__init__.py" \
  "${PAYLOAD_DIR}/integrations/claude/__init__.py" \
  "${PAYLOAD_DIR}/integrations/codex/__init__.py"
cp "${REPO_ROOT}/integrations/aixion_deadline_http.py" "${PAYLOAD_DIR}/integrations/aixion_deadline_http.py"
cp "${REPO_ROOT}/integrations/scope_contract_guard.py" "${PAYLOAD_DIR}/integrations/scope_contract_guard.py"
cp "${REPO_ROOT}/integrations/antigravity/aixion_pre_tool_hook.py" "${PAYLOAD_DIR}/integrations/antigravity/aixion_pre_tool_hook.py"
cp "${REPO_ROOT}/integrations/claude/aixion_claude_hook.py" "${PAYLOAD_DIR}/integrations/claude/aixion_claude_hook.py"
cp "${REPO_ROOT}/integrations/codex/aixion_permission_request_hook.py" "${PAYLOAD_DIR}/integrations/codex/aixion_permission_request_hook.py"
cp "${REPO_ROOT}/integrations/codex/host_security.py" "${PAYLOAD_DIR}/integrations/codex/host_security.py"
chmod 755 \
  "${PAYLOAD_DIR}/integrations/antigravity/aixion_pre_tool_hook.py" \
  "${PAYLOAD_DIR}/integrations/claude/aixion_claude_hook.py" \
  "${PAYLOAD_DIR}/integrations/codex/aixion_permission_request_hook.py"

# 3. Create deterministic self-contained CLI wrapper (zero host Python/Homebrew dependency).
# Resolves BRIDGE_ROOT from the wrapper's own location (works both installed and extracted).
# Supports:
#   poket-bridge <bridge subcommand...>
#   poket-bridge hook <antigravity|claude|codex> [adapter args...]
cat > "${PAYLOAD_DIR}/bin/poket-bridge" <<'WRAPPER'
#!/bin/sh
set -eu
SCRIPT_PATH="$0"
while [ -L "${SCRIPT_PATH}" ]; do
  LINK_TARGET="$(readlink "${SCRIPT_PATH}")"
  case "${LINK_TARGET}" in
    /*) SCRIPT_PATH="${LINK_TARGET}" ;;
    *) SCRIPT_PATH="$(dirname "${SCRIPT_PATH}")/${LINK_TARGET}" ;;
  esac
done
BIN_DIR="$(cd "$(dirname "${SCRIPT_PATH}")" && pwd -P)"
BRIDGE_ROOT="$(cd "${BIN_DIR}/.." && pwd -P)"
PY="${BRIDGE_ROOT}/runtime/bin/python3"
if [ ! -x "${PY}" ]; then
  echo "ERROR: Embedded runtime missing at ${PY}" >&2
  exit 127
fi
export PYTHONNOUSERSITE=1
export PYTHONDONTWRITEBYTECODE=1
if [ -f "/etc/ssl/cert.pem" ]; then
  export SSL_CERT_FILE="/etc/ssl/cert.pem"
fi
export POKET_BRIDGE_ROOT="${BRIDGE_ROOT}"
if [ "${1:-}" = "hook" ]; then
  ADAPTER="${2:-}"
  case "${ADAPTER}" in
    antigravity) SCRIPT_REL="integrations/antigravity/aixion_pre_tool_hook.py" ;;
    claude) SCRIPT_REL="integrations/claude/aixion_claude_hook.py" ;;
    codex) SCRIPT_REL="integrations/codex/aixion_permission_request_hook.py" ;;
    *)
      echo "ERROR: Unsupported hook adapter '${ADAPTER}'. Expected: antigravity, claude, or codex." >&2
      exit 2
      ;;
  esac
  shift 2
  TARGET_SCRIPT="${BRIDGE_ROOT}/${SCRIPT_REL}"
  if [ ! -f "${TARGET_SCRIPT}" ]; then
    echo "ERROR: Bundled hook script missing at ${TARGET_SCRIPT}" >&2
    exit 127
  fi
  export POKET_HOOK_SCRIPT="${TARGET_SCRIPT}"
  exec "${PY}" -I -s -c '
import os, runpy, sys
root = os.environ["POKET_BRIDGE_ROOT"]
script = os.environ["POKET_HOOK_SCRIPT"]
sys.path.insert(0, root)
sys.argv = [script] + sys.argv[1:]
runpy.run_path(script, run_name="__main__")
' "$@"
fi
exec "${PY}" -I -s -c '
import os, runpy, sys
root = os.environ["POKET_BRIDGE_ROOT"]
sys.path.insert(0, root)
sys.argv = [os.path.join(root, "poket_bridge.py")] + sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
' "$@"
WRAPPER
chmod 755 "${PAYLOAD_DIR}/bin/poket-bridge"

# Expose stable /usr/local/bin/poket-bridge symlink.
ln -s "/usr/local/poket-bridge/bin/poket-bridge" "${BIN_DIR}/poket-bridge"

cat > "${PAYLOAD_DIR}/THIRD_PARTY_NOTICES.txt" <<EOF
Poket Bridge ${VERSION} — Third-Party Notices

1. CPython ${RUNTIME_VERSION} (arm64 / macos-aarch64-none, build ${RUNTIME_BUILD})
   Source: local uv python-build-standalone cache (astral-sh/python-build-standalone)
   Binary SHA-256 (python3.12): ${RUNTIME_BIN_SHA256}
   License: Python Software Foundation License Version 2 (PSF-2.0)
   https://docs.python.org/3/license.html

2. OpenSSL / system libraries
   Links solely to macOS system frameworks (/System/Library/Frameworks/*) and /usr/lib/*.

3. Additional third-party Python packages
   None. Poket Bridge and all bundled desktop adapters use Python stdlib only.
EOF

cat > "${PAYLOAD_DIR}/VERSION" <<EOF
${VERSION}
EOF

cat > "${PAYLOAD_DIR}/README.txt" <<EOF
Poket Bridge ${VERSION}
UNSIGNED DEVELOPMENT BUILD — NOT FOR PRODUCTION

- Self-contained Apple Silicon (arm64) package with embedded CPython ${RUNTIME_VERSION} (build ${RUNTIME_BUILD}).
- Zero Homebrew, Xcode, third-party pip packages, or host Python 3.11+ required.
- Includes v1.57 Connect Desktop Apps onboarding engine, HTTP API, UI, and Antigravity / Claude Code-tab / Codex adapters.
- Installs solely to /usr/local/poket-bridge/ and /usr/local/bin/poket-bridge.
- Does NOT modify ~/.codex, ~/.claude, ~/.gemini, LaunchAgents, or global agent configs.
- NOT Developer ID signed, NOT Apple notarized, and arm64 ONLY (no x86_64 / universal2).
EOF

OUT_PKG="${DIST_DIR}/${PKG_NAME}"
rm -f "${OUT_PKG}"

COPYFILE_DISABLE=1 /usr/bin/pkgbuild \
  --root "${STAGE_ROOT}" \
  --identifier "${IDENTIFIER}" \
  --version "${PKG_VERSION}" \
  --install-location "/" \
  "${OUT_PKG}"

(
  cd "${DIST_DIR}"
  /usr/bin/shasum -a 256 "${PKG_NAME}" > "SHA256SUMS.txt"
)

PKG_SHA256="$(awk '{print $1}' "${DIST_DIR}/SHA256SUMS.txt")"
PKG_SIZE_BYTES="$(stat -f%z "${OUT_PKG}")"
BUILT_AT="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"

cat > "${DIST_DIR}/release-manifest.json" <<EOF
{
  "name": "PoketBridge",
  "version": "${VERSION}",
  "identifier": "${IDENTIFIER}",
  "artifact": "${PKG_NAME}",
  "build_commit": "${BUILD_COMMIT}",
  "architecture": "arm64",
  "unsupported_architectures": ["x86_64", "universal2"],
  "minimum_macos": "14.0",
  "install_location": "/usr/local/poket-bridge",
  "cli_wrapper": "/usr/local/bin/poket-bridge",
  "sha256": "${PKG_SHA256}",
  "size_bytes": ${PKG_SIZE_BYTES},
  "built_at": "${BUILT_AT}",
  "signed": false,
  "notarized": false,
  "python_runtime_bundled": true,
  "bundled_python_version": "${RUNTIME_VERSION}",
  "bundled_python_build_tag": "${RUNTIME_BUILD}",
  "bundled_python_binary_sha256": "${RUNTIME_BIN_SHA256}",
  "bundled_python_source": "local uv cache (astral-sh/python-build-standalone cpython-${RUNTIME_VERSION}-macos-aarch64-none)",
  "third_party_dependencies": [],
  "hooks_bundled": true,
  "bundled_files": [
    "bin/poket-bridge",
    "poket_bridge.py",
    "connectivity.py",
    "desktop_operator.py",
    "desktop_onboarding.py",
    "__init__.py",
    "bridge/poket_bridge.py",
    "bridge/connectivity.py",
    "bridge/desktop_operator.py",
    "bridge/desktop_onboarding.py",
    "bridge/__init__.py",
    "install.sh",
    "web/index.html",
    "THIRD_PARTY_NOTICES.txt",
    "runtime/",
    "integrations/aixion_deadline_http.py",
    "integrations/scope_contract_guard.py",
    "integrations/antigravity/aixion_pre_tool_hook.py",
    "integrations/claude/aixion_claude_hook.py",
    "integrations/codex/aixion_permission_request_hook.py",
    "integrations/codex/host_security.py"
  ],
  "limitations": [
    "Unsigned and unnotarized development build (Gatekeeper blocks default double-click install)",
    "Apple Silicon (arm64) only; Intel x86_64 and universal2 not built or tested",
    "Not tested via sudo installer in v1.58 (payload extraction verified only)"
  ],
  "channel": "dev-unsigned",
  "production_ready": false,
  "notice": "UNSIGNED DEVELOPMENT BUILD — NOT FOR PRODUCTION"
}
EOF

echo "Built: ${OUT_PKG}"
echo "Size: ${PKG_SIZE_BYTES} bytes"
echo "SHA-256: ${PKG_SHA256}"
echo "Embedded Python: ${RUNTIME_VERSION}"
echo "Checksums: ${DIST_DIR}/SHA256SUMS.txt"
echo "Manifest: ${DIST_DIR}/release-manifest.json"
