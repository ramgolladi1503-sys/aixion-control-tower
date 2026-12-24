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

VERSION="0.2.0-dev-unsigned-arm64"
PKG_VERSION="0.2.0"
IDENTIFIER="com.aixion.poketbridge.dev"
PKG_NAME="PoketBridge-${VERSION}.pkg"
DIST_DIR="${POKET_BRIDGE_DIST_DIR:-/tmp/poket_v152_bridge_dist}"

# Locate an existing local relocatable arm64 CPython runtime (no silent downloads).
RUNTIME_SRC="${POKET_BRIDGE_RUNTIME_SRC:-}"
if [[ -z "${RUNTIME_SRC}" ]]; then
  for candidate in \
    "${HOME}/.local/share/uv/python/cpython-3.12.16-macos-aarch64-none" \
    "${HOME}/.local/share/uv/python/cpython-3.12-macos-aarch64-none" \
    "${HOME}/.local/share/uv/python/cpython-3.11.15-macos-aarch64-none"; do
    if [[ -d "${candidate}" ]]; then
      RUNTIME_SRC="$(cd "${candidate}" && pwd -P)"
      break
    fi
  done
fi

if [[ -z "${RUNTIME_SRC}" || ! -x "${RUNTIME_SRC}/bin/python3" ]]; then
  echo "ERROR: No local relocatable arm64 CPython runtime found. Set POKET_BRIDGE_RUNTIME_SRC." >&2
  exit 2
fi

RUNTIME_VERSION="$("${RUNTIME_SRC}/bin/python3" -c 'import platform; print(platform.python_version())')"
STAGE_ROOT="$(mktemp -d -t poket_bridge_sc_stage.XXXXXX)"
PAYLOAD_DIR="${STAGE_ROOT}/usr/local/poket-bridge"
BIN_DIR="${STAGE_ROOT}/usr/local/bin"

cleanup() {
  rm -rf "${STAGE_ROOT}"
}
trap cleanup EXIT

mkdir -p "${DIST_DIR}" \
  "${PAYLOAD_DIR}/bin" \
  "${PAYLOAD_DIR}/web" \
  "${PAYLOAD_DIR}/runtime" \
  "${PAYLOAD_DIR}/integrations/antigravity" \
  "${PAYLOAD_DIR}/integrations/codex" \
  "${BIN_DIR}"

# 1. Copy relocatable CPython runtime, pruning dev/GUI/test bloat (stdlib only).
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
  --exclude="lib/python*/config-*/" \
  --exclude="lib/tcl*" \
  --exclude="lib/tk*" \
  --exclude="include/" \
  --exclude="share/man/" \
  "${RUNTIME_SRC}/" "${PAYLOAD_DIR}/runtime/"

# Verify the copied embedded runtime runs standalone without referencing source path.
"${PAYLOAD_DIR}/runtime/bin/python3" -I -c "import ssl, json, http.server, urllib.request; print('RUNTIME_OK')" >/dev/null

# 2. Copy Bridge & stdlib-only governance hook modules.
cp "${BRIDGE_DIR}/poket_bridge.py" "${PAYLOAD_DIR}/poket_bridge.py"
cp "${BRIDGE_DIR}/connectivity.py" "${PAYLOAD_DIR}/connectivity.py"
cp "${BRIDGE_DIR}/__init__.py" "${PAYLOAD_DIR}/__init__.py"
cp "${BRIDGE_DIR}/install.sh" "${PAYLOAD_DIR}/install.sh"
cp "${BRIDGE_DIR}/web/index.html" "${PAYLOAD_DIR}/web/index.html"
chmod 755 "${PAYLOAD_DIR}/poket_bridge.py" "${PAYLOAD_DIR}/install.sh"

touch "${PAYLOAD_DIR}/integrations/__init__.py" \
  "${PAYLOAD_DIR}/integrations/antigravity/__init__.py" \
  "${PAYLOAD_DIR}/integrations/codex/__init__.py"
cp "${REPO_ROOT}/integrations/aixion_deadline_http.py" "${PAYLOAD_DIR}/integrations/aixion_deadline_http.py"
cp "${REPO_ROOT}/integrations/scope_contract_guard.py" "${PAYLOAD_DIR}/integrations/scope_contract_guard.py"
cp "${REPO_ROOT}/integrations/antigravity/aixion_pre_tool_hook.py" "${PAYLOAD_DIR}/integrations/antigravity/aixion_pre_tool_hook.py"
cp "${REPO_ROOT}/integrations/codex/aixion_permission_request_hook.py" "${PAYLOAD_DIR}/integrations/codex/aixion_permission_request_hook.py"
cp "${REPO_ROOT}/integrations/codex/host_security.py" "${PAYLOAD_DIR}/integrations/codex/host_security.py"
chmod 755 \
  "${PAYLOAD_DIR}/integrations/antigravity/aixion_pre_tool_hook.py" \
  "${PAYLOAD_DIR}/integrations/codex/aixion_permission_request_hook.py"

# 3. Create deterministic self-contained CLI wrapper (zero host Python/Homebrew dependency).
cat > "${PAYLOAD_DIR}/bin/poket-bridge" <<'WRAPPER'
#!/bin/sh
set -eu
BRIDGE_ROOT="/usr/local/poket-bridge"
PY="${BRIDGE_ROOT}/runtime/bin/python3"
if [ ! -x "${PY}" ]; then
  echo "ERROR: Embedded runtime missing at ${PY}" >&2
  exit 127
fi
export PYTHONNOUSERSITE=1
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="${BRIDGE_ROOT}"
if [ -f "/etc/ssl/cert.pem" ]; then
  export SSL_CERT_FILE="/etc/ssl/cert.pem"
fi
exec "${PY}" -E -s "${BRIDGE_ROOT}/poket_bridge.py" "$@"
WRAPPER
chmod 755 "${PAYLOAD_DIR}/bin/poket-bridge"

# Expose stable /usr/local/bin/poket-bridge symlink.
ln -s "/usr/local/poket-bridge/bin/poket-bridge" "${BIN_DIR}/poket-bridge"

cat > "${PAYLOAD_DIR}/VERSION" <<EOF
${VERSION}
EOF

cat > "${PAYLOAD_DIR}/README.txt" <<EOF
Poket Bridge ${VERSION}
UNSIGNED DEVELOPMENT BUILD — NOT FOR PRODUCTION

- Self-contained Apple Silicon (arm64) package with embedded CPython ${RUNTIME_VERSION}.
- Does NOT require Homebrew, Xcode, or host Python 3.11+.
- Installs solely to /usr/local/poket-bridge/ and /usr/local/bin/poket-bridge.
- Does NOT modify ~/.codex, ~/.gemini, LaunchAgents, or global agent configs.
- NOT Developer ID signed and NOT Apple notarized.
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
  "architecture": "arm64",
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
  "bundled_python_source": "local uv cache (python-build-standalone macos-aarch64-none)",
  "hooks_bundled": true,
  "bundled_files": [
    "bin/poket-bridge",
    "poket_bridge.py",
    "connectivity.py",
    "__init__.py",
    "install.sh",
    "web/index.html",
    "runtime/",
    "integrations/aixion_deadline_http.py",
    "integrations/scope_contract_guard.py",
    "integrations/antigravity/aixion_pre_tool_hook.py",
    "integrations/codex/aixion_permission_request_hook.py",
    "integrations/codex/host_security.py"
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
