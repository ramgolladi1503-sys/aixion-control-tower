#!/usr/bin/env bash
set -euo pipefail

# Optional one-command developer installer for Poket Bridge (dev-unsigned preview).
# Verifies SHA-256 checksum, requires explicit --consent before touching workspace hooks,
# never modifies global ~/.codex or ~/.gemini, and never prints secrets.

NOTICE="UNSIGNED DEVELOPMENT BUILD — NOT FOR PRODUCTION"
PKG_PATH=""
CHECKSUMS_PATH=""
WORKSPACE=""
PROVIDER=""
CONSENT=0

usage() {
  cat <<EOF
Poket Bridge Developer Installer (${NOTICE})

Usage:
  bash bridge/install.sh [options]

Options:
  --pkg <path>         Path to PoketBridge-0.1.0-dev-unsigned.pkg
  --checksums <path>   Path to SHA256SUMS.txt (required when --pkg is passed)
  --workspace <path>   Optional project workspace to install hooks into
  --provider <name>    antigravity | codex (required when --workspace is passed)
  --consent            Explicitly consent to writing workspace-local hooks.json
  -h, --help           Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --pkg)
      PKG_PATH="${2:-}"; shift 2 ;;
    --checksums)
      CHECKSUMS_PATH="${2:-}"; shift 2 ;;
    --workspace)
      WORKSPACE="${2:-}"; shift 2 ;;
    --provider)
      PROVIDER="${2:-}"; shift 2 ;;
    --consent)
      CONSENT=1; shift ;;
    -h|--help)
      usage; exit 0 ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 2 ;;
  esac
done

echo "${NOTICE}"

if [[ -n "${PKG_PATH}" ]]; then
  if [[ ! -f "${PKG_PATH}" ]]; then
    echo "Error: package file not found: ${PKG_PATH}" >&2
    exit 2
  fi
  if [[ -z "${CHECKSUMS_PATH}" || ! -f "${CHECKSUMS_PATH}" ]]; then
    echo "Error: --checksums <SHA256SUMS.txt> is required to verify --pkg integrity." >&2
    exit 2
  fi
  PKG_DIR="$(cd "$(dirname "${PKG_PATH}")" && pwd)"
  PKG_BASE="$(basename "${PKG_PATH}")"
  CHECKSUMS_ABS="$(cd "$(dirname "${CHECKSUMS_PATH}")" && pwd)/$(basename "${CHECKSUMS_PATH}")"
  EXPECTED_LINE="$(grep "  ${PKG_BASE}$" "${CHECKSUMS_ABS}" || true)"
  if [[ -z "${EXPECTED_LINE}" ]]; then
    echo "Error: checksum entry for ${PKG_BASE} not found in ${CHECKSUMS_ABS}." >&2
    exit 2
  fi
  (
    cd "${PKG_DIR}"
    if command -v shasum >/dev/null 2>&1; then
      printf '%s\n' "${EXPECTED_LINE}" | shasum -a 256 -c -
    elif command -v sha256sum >/dev/null 2>&1; then
      printf '%s\n' "${EXPECTED_LINE}" | sha256sum -c -
    else
      echo "Error: neither shasum nor sha256sum available to verify package checksum." >&2
      exit 2
    fi
  )
  echo "Checksum verified for ${PKG_BASE}."
  echo "To install the unsigned dev package manually on macOS:"
  echo "  sudo installer -pkg \"${PKG_PATH}\" -target /"
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BRIDGE_PY="${SCRIPT_DIR}/poket_bridge.py"

if [[ -n "${WORKSPACE}" || -n "${PROVIDER}" ]]; then
  if [[ -z "${WORKSPACE}" || -z "${PROVIDER}" ]]; then
    echo "Error: both --workspace and --provider are required to install workspace hooks." >&2
    exit 2
  fi
  if [[ "${CONSENT}" -ne 1 ]]; then
    echo "Error: explicit --consent flag is required before modifying workspace hooks.json." >&2
    exit 2
  fi
  python3 "${BRIDGE_PY}" hook-install \
    --provider "${PROVIDER}" \
    --workspace "${WORKSPACE}" \
    --consent
else
  echo "No workspace hooks requested. Run detection matrix with:"
  echo "  python3 \"${BRIDGE_PY}\" detect"
fi
