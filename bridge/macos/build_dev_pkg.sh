#!/usr/bin/env bash
set -euo pipefail

# Build an UNSIGNED, UNNOTARIZED development macOS .pkg for Poket Bridge.
# This script NEVER modifies ~/.codex, ~/.gemini, or system directories.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BRIDGE_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
REPO_ROOT="$(cd "${BRIDGE_DIR}/.." && pwd)"

VERSION="0.3.0-dev-unsigned"
IDENTIFIER="com.aixion.poketbridge.dev"
PKG_NAME="PoketBridge-${VERSION}.pkg"
DIST_DIR="${POKET_BRIDGE_DIST_DIR:-/tmp/poket_bridge_dist}"
STAGE_ROOT="$(mktemp -d -t poket_bridge_pkg_stage.XXXXXX)"
PAYLOAD_DIR="${STAGE_ROOT}/usr/local/poket-bridge"

cleanup() {
  rm -rf "${STAGE_ROOT}"
}
trap cleanup EXIT

mkdir -p "${DIST_DIR}" \
  "${PAYLOAD_DIR}/bridge" \
  "${PAYLOAD_DIR}/web" \
  "${PAYLOAD_DIR}/integrations/antigravity" \
  "${PAYLOAD_DIR}/integrations/claude" \
  "${PAYLOAD_DIR}/integrations/codex"

cp "${BRIDGE_DIR}/poket_bridge.py" "${PAYLOAD_DIR}/bridge/poket_bridge.py"
cp "${BRIDGE_DIR}/connectivity.py" "${PAYLOAD_DIR}/bridge/connectivity.py"
cp "${BRIDGE_DIR}/desktop_operator.py" "${PAYLOAD_DIR}/bridge/desktop_operator.py"
cp "${BRIDGE_DIR}/desktop_onboarding.py" "${PAYLOAD_DIR}/bridge/desktop_onboarding.py"
cp "${BRIDGE_DIR}/__init__.py" "${PAYLOAD_DIR}/bridge/__init__.py"
cp "${BRIDGE_DIR}/poket_bridge.py" "${PAYLOAD_DIR}/poket_bridge.py"
cp "${BRIDGE_DIR}/connectivity.py" "${PAYLOAD_DIR}/connectivity.py"
cp "${BRIDGE_DIR}/desktop_operator.py" "${PAYLOAD_DIR}/desktop_operator.py"
cp "${BRIDGE_DIR}/desktop_onboarding.py" "${PAYLOAD_DIR}/desktop_onboarding.py"
cp "${BRIDGE_DIR}/__init__.py" "${PAYLOAD_DIR}/__init__.py"
cp "${BRIDGE_DIR}/install.sh" "${PAYLOAD_DIR}/install.sh"
cp "${BRIDGE_DIR}/web/index.html" "${PAYLOAD_DIR}/web/index.html"
chmod 755 "${PAYLOAD_DIR}/poket_bridge.py" "${PAYLOAD_DIR}/bridge/poket_bridge.py" "${PAYLOAD_DIR}/install.sh"

# Bundle stdlib-only governance hook scripts and their required local modules
# so the installed Bridge does not require a source checkout.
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

cat > "${PAYLOAD_DIR}/VERSION" <<EOF
${VERSION}
EOF

cat > "${PAYLOAD_DIR}/README.txt" <<EOF
Poket Bridge ${VERSION}
UNSIGNED DEVELOPMENT BUILD — NOT FOR PRODUCTION

This package is NOT Developer ID signed and NOT Apple notarized.
Payload installs solely to /usr/local/poket-bridge/.
It does NOT modify ~/.codex, ~/.gemini, or global agent configs.
EOF

OUT_PKG="${DIST_DIR}/${PKG_NAME}"
rm -f "${OUT_PKG}"

COPYFILE_DISABLE=1 /usr/bin/pkgbuild \
  --root "${STAGE_ROOT}" \
  --identifier "${IDENTIFIER}" \
  --version "0.3.0" \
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
  "install_location": "/usr/local/poket-bridge",
  "sha256": "${PKG_SHA256}",
  "size_bytes": ${PKG_SIZE_BYTES},
  "built_at": "${BUILT_AT}",
  "signed": false,
  "notarized": false,
  "python_runtime_bundled": false,
  "python_prerequisite": "python3 >= 3.11 required on host",
  "hooks_bundled": true,
  "bundled_files": [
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
    "integrations/aixion_deadline_http.py",
    "integrations/scope_contract_guard.py",
    "integrations/antigravity/aixion_pre_tool_hook.py",
    "integrations/claude/aixion_claude_hook.py",
    "integrations/codex/aixion_permission_request_hook.py",
    "integrations/codex/host_security.py"
  ],
  "channel": "dev-unsigned",
  "production_ready": false,
  "notice": "UNSIGNED DEVELOPMENT BUILD — NOT FOR PRODUCTION"
}
EOF

echo "Built: ${OUT_PKG}"
echo "SHA-256: ${PKG_SHA256}"
echo "Checksums: ${DIST_DIR}/SHA256SUMS.txt"
echo "Manifest: ${DIST_DIR}/release-manifest.json"
