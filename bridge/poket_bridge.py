#!/usr/bin/env python3
"""Headless Poket Bridge (stdlib-only).

UNSIGNED DEVELOPMENT BUILD — NOT FOR PRODUCTION.

Commands:
  detect        Inspect installed agent CLIs and print an honest JSON compatibility matrix.
  hook-install  Install workspace-local hooks with explicit --consent and .bak.<timestamp> backup.
  uninstall     Restore latest .bak.* backup byte-for-byte or remove only Poket-managed hooks.
  serve         Run a loopback-only HTTP server with QR pairing UI & status endpoints.
"""

from __future__ import annotations

import argparse
import hmac
import html
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from bridge import desktop_onboarding as onboarding

try:
    from .connectivity import (
        BridgeConnectivitySupervisor,
        ConnectionState,
        validate_endpoint_url,
    )
except ImportError:  # pragma: no cover - direct script execution fallback
    from connectivity import (
        BridgeConnectivitySupervisor,
        ConnectionState,
        validate_endpoint_url,
    )

def _resolve_bridge_version() -> str:
    version_file = Path(__file__).resolve().parent / "VERSION"
    if version_file.is_file():
        value = version_file.read_text(encoding="utf-8").strip()
        if value:
            return value
    return "0.2.0-dev-unsigned-arm64"


BRIDGE_VERSION = _resolve_bridge_version()
BUILD_CHANNEL = "dev-unsigned"
DEV_BUILD_NOTICE = "UNSIGNED DEVELOPMENT BUILD — NOT FOR PRODUCTION"

ANTIGRAVITY_ENTRY_KEY = "poket-bridge-mobile-approval"
CODEX_STATUS_MESSAGE = "Waiting for Poket phone approval"
POKET_MARKER_KEY = "_poket_managed"

DEFAULT_ANTIGRAVITY_MATCHER = (
    "^(ask_permission|define_subagent|invoke_subagent|manage_subagents|"
    "manage_task|multi_replace_file_content|replace_file_content|"
    "run_command|schedule|send_message|write_file|write_to_file)$"
)

PAIRING_CONTRACT = {
    "create": "POST /agents/pairing-codes",
    "redeem": "POST /agents/pairing-codes/redeem",
    "status": "GET /agents/pairing-codes/{pairing_id}/status",
    "revoke": "POST /agents/{agent_id}/token/revoke",
    "ttl_seconds": 300,
    "ephemeral_token_ttl_seconds": 120,
}

SUPPORTED_LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}

PROVIDER_HOOK_RELPATHS = {
    "antigravity": Path(".agents") / "hooks.json",
    "codex": Path(".codex") / "hooks.json",
}

DESKTOP_GUI_NOTE = (
    "unsupported_by_default — do not assume arbitrary desktop GUI sessions can be intercepted"
)


def _timestamp_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def _probe_binary_version(binary_path: str) -> str | None:
    """Safely probe a CLI binary's --version output with a short timeout."""
    try:
        proc = subprocess.run(
            [binary_path, "--version"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    output = (proc.stdout or proc.stderr or "").strip().splitlines()
    if not output:
        return None
    return output[0][:120]


def detect_tools() -> dict[str, Any]:
    """Inspect installed agent tools and return an honest compatibility matrix."""
    tool_specs = {
        "codex": {
            "display_name": "OpenAI Codex CLI",
            "cli_status": "supported_workspace_hooks",
            "cli_notes": (
                "Supports project-local .codex/hooks.json (PermissionRequest). "
                "Global ~/.codex/config.toml is never modified."
            ),
            "ide_status": "not_verified",
            "ide_notes": (
                "IDE extension hook forwarding is not verified by this bridge; "
                "use workspace-local CLI hooks where supported."
            ),
            "managed_session_status": "planned",
            "managed_session_notes": (
                "Managed PTY/session wrapper is not bundled in this unsigned dev preview."
            ),
        },
        "agy": {
            "display_name": "Antigravity CLI (agy)",
            "cli_status": "supported_workspace_hooks",
            "cli_notes": (
                "Supports workspace-local .agents/hooks.json (PreToolUse). "
                "Global ~/.gemini/config/hooks.json is never modified."
            ),
            "ide_status": "not_verified",
            "ide_notes": (
                "IDE-embedded sessions may require manual hook reload; "
                "do not assume automatic interception."
            ),
            "managed_session_status": "planned",
            "managed_session_notes": (
                "Managed session wrapper is not bundled in this unsigned dev preview."
            ),
        },
        "claude": {
            "display_name": "Claude Code CLI",
            "cli_status": "experimental_unverified",
            "cli_notes": (
                "Detected as CLI tool only; Poket Bridge does not auto-install "
                "Claude hooks in this dev-unsigned preview."
            ),
            "ide_status": "unsupported_by_default",
            "ide_notes": (
                "IDE extension interception is not supported in this dev-unsigned preview."
            ),
            "managed_session_status": "planned",
            "managed_session_notes": (
                "Managed session wrapper is not bundled in this unsigned dev preview."
            ),
        },
    }

    tools: dict[str, Any] = {}
    for binary, spec in tool_specs.items():
        path = shutil.which(binary)
        installed = path is not None
        version = _probe_binary_version(path) if path else None
        cli_status = spec["cli_status"] if installed else "not_installed"
        tools[binary] = {
            "display_name": spec["display_name"],
            "installed": installed,
            "path": path,
            "version": version,
            "cli_integration": {
                "status": cli_status,
                "supported": installed and spec["cli_status"] == "supported_workspace_hooks",
                "notes": spec["cli_notes"],
            },
            "desktop_gui_integration": {
                "status": "unsupported_by_default",
                "supported": False,
                "notes": DESKTOP_GUI_NOTE,
            },
            "ide_extension_integration": {
                "status": spec["ide_status"],
                "supported": False,
                "notes": spec["ide_notes"],
            },
            "managed_session": {
                "status": spec["managed_session_status"],
                "supported": False,
                "notes": spec["managed_session_notes"],
            },
        }

    return {
        "bridge_version": BRIDGE_VERSION,
        "channel": BUILD_CHANNEL,
        "signed": False,
        "notarized": False,
        "production_ready": False,
        "warning": DEV_BUILD_NOTICE,
        "global_configs_modified": False,
        "detected_at": datetime.now(timezone.utc).isoformat(),
        "categories": [
            "cli_integration",
            "desktop_gui_integration",
            "ide_extension_integration",
            "managed_session",
        ],
        "tools": tools,
    }


def _reject_global_config_workspace(workspace: Path) -> None:
    """Fail closed if the workspace path targets global agent config directories."""
    home = Path.home().resolve()
    forbidden_roots = [
        (home / ".codex").resolve(),
        (home / ".gemini").resolve(),
        (home / ".claude").resolve(),
        (home / "Library" / "Application Support" / "Claude").resolve(),
    ]
    resolved = workspace.resolve()
    for root in forbidden_roots:
        if resolved == root or root in resolved.parents:
            raise ValueError(
                f"Refusing to modify global agent config directory: {resolved}. "
                "Specify a project workspace directory instead."
            )


def _hooks_path_for(workspace: Path, provider: str) -> Path:
    if provider not in PROVIDER_HOOK_RELPATHS:
        raise ValueError(f"Unsupported provider: {provider!r}")
    return workspace.resolve() / PROVIDER_HOOK_RELPATHS[provider]


def _default_hook_command(workspace: Path, provider: str) -> str:
    """Resolve hook command from the installed Bridge bundle first, else workspace checkout.

    Includes PYTHONPATH and SSL_CERT_FILE=/etc/ssl/cert.pem (when present on macOS)
    so TLS verification remains enabled without insecure workarounds.
    """
    if provider == "antigravity":
        rel = Path("integrations") / "antigravity" / "aixion_pre_tool_hook.py"
    else:
        rel = Path("integrations") / "codex" / "aixion_permission_request_hook.py"

    bundle_root = Path(__file__).resolve().parent
    bundle_candidate = bundle_root / rel
    if bundle_candidate.is_file():
        script_root = bundle_root
        candidate = bundle_candidate
    else:
        script_root = workspace.resolve()
        candidate = script_root / rel

    env_parts = [f"PYTHONPATH={script_root}"]
    if Path("/etc/ssl/cert.pem").is_file():
        env_parts.append("SSL_CERT_FILE=/etc/ssl/cert.pem")
    python_bin = sys.executable or shutil.which("python3") or "python3"
    return f"env {' '.join(env_parts)} {python_bin} {candidate}"


def _atomic_write_bytes(path: Path, data: bytes, mode: int = 0o644) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp_name, mode)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _backup_file(path: Path) -> Path:
    """Create a byte-for-byte timestamped backup next to the target file (0600)."""
    ts = _timestamp_utc()
    backup_path = path.with_name(f"{path.name}.bak.{ts}")
    counter = 0
    while backup_path.exists():
        counter += 1
        backup_path = path.with_name(f"{path.name}.bak.{ts}.{counter}")
    original_bytes = path.read_bytes()
    _atomic_write_bytes(backup_path, original_bytes, mode=0o600)
    return backup_path


def _find_latest_backup(path: Path) -> Path | None:
    prefix = f"{path.name}.bak."
    if not path.parent.is_dir():
        return None
    candidates = [
        p for p in path.parent.iterdir() if p.is_file() and p.name.startswith(prefix)
    ]
    if not candidates:
        return None
    return sorted(candidates, key=lambda p: p.name)[-1]


def install_hooks(
    provider: str,
    workspace: Path,
    consent: bool,
    hook_command: str | None = None,
) -> dict[str, Any]:
    """Install workspace-local Poket hooks after verifying explicit consent and backing up."""
    if not consent:
        raise PermissionError(
            "Explicit --consent flag is required before writing workspace hooks. "
            "No files were modified."
        )
    if not workspace.exists() or not workspace.is_dir():
        raise FileNotFoundError(f"Workspace directory does not exist: {workspace}")

    _reject_global_config_workspace(workspace)
    hooks_path = _hooks_path_for(workspace, provider)
    cmd = hook_command or _default_hook_command(workspace, provider)

    existing_data: dict[str, Any] = {}
    backup_path: Path | None = None
    if hooks_path.exists():
        raw_text = hooks_path.read_text(encoding="utf-8")
        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Existing hooks file is not valid JSON ({hooks_path}); refusing to overwrite: {exc}"
            ) from exc
        if not isinstance(parsed, dict):
            raise ValueError(
                f"Existing hooks file root must be a JSON object ({hooks_path}); refusing to overwrite."
            )
        existing_data = parsed
        if not _has_poket_entry(parsed, provider):
            backup_path = _backup_file(hooks_path)
        else:
            backup_path = _find_latest_backup(hooks_path)

    if provider == "antigravity":
        existing_data[ANTIGRAVITY_ENTRY_KEY] = {
            "PreToolUse": [
                {
                    "matcher": DEFAULT_ANTIGRAVITY_MATCHER,
                    "hooks": [
                        {
                            "type": "command",
                            "command": cmd,
                            "timeout": 960,
                            POKET_MARKER_KEY: True,
                        }
                    ],
                }
            ]
        }
    elif provider == "codex":
        hooks_obj = existing_data.get("hooks")
        if hooks_obj is None:
            hooks_obj = {}
        if not isinstance(hooks_obj, dict):
            raise ValueError("Existing Codex hooks.json 'hooks' field must be an object.")
        perm_list = hooks_obj.get("PermissionRequest")
        if perm_list is None:
            perm_list = []
        if not isinstance(perm_list, list):
            raise ValueError(
                "Existing Codex hooks.json 'hooks.PermissionRequest' field must be a list."
            )
        # Remove any prior Poket-managed entry before appending the updated one.
        filtered = [entry for entry in perm_list if not _is_poket_codex_entry(entry)]
        filtered.append(
            {
                "hooks": [
                    {
                        "type": "command",
                        "command": cmd,
                        "timeout": 960,
                        "statusMessage": CODEX_STATUS_MESSAGE,
                        POKET_MARKER_KEY: True,
                    }
                ],
            }
        )
        hooks_obj["PermissionRequest"] = filtered
        existing_data["hooks"] = hooks_obj

    encoded = (json.dumps(existing_data, indent=2) + "\n").encode("utf-8")
    _atomic_write_bytes(hooks_path, encoded)

    return {
        "status": "installed",
        "provider": provider,
        "workspace": str(workspace.resolve()),
        "hooks_path": str(hooks_path),
        "backup_path": str(backup_path) if backup_path else None,
        "global_configs_modified": False,
        "warning": DEV_BUILD_NOTICE,
    }


def _has_poket_entry(parsed: dict[str, Any], provider: str) -> bool:
    if provider == "antigravity":
        return ANTIGRAVITY_ENTRY_KEY in parsed
    if provider == "codex":
        hooks_obj = parsed.get("hooks")
        if isinstance(hooks_obj, dict) and isinstance(hooks_obj.get("PermissionRequest"), list):
            return any(_is_poket_codex_entry(entry) for entry in hooks_obj["PermissionRequest"])
    return False


def _is_poket_codex_entry(entry: Any) -> bool:
    if not isinstance(entry, dict):
        return False
    inner = entry.get("hooks")
    if not isinstance(inner, list):
        return False
    for hook in inner:
        if not isinstance(hook, dict):
            continue
        if hook.get(POKET_MARKER_KEY) is True:
            return True
        if hook.get("statusMessage") == CODEX_STATUS_MESSAGE:
            return True
    return False


def _remove_poket_entries_from_hooks(hooks_path: Path, provider: str) -> dict[str, Any]:
    if not hooks_path.exists():
        return {"action": "noop", "hooks_path": str(hooks_path), "removed": False}

    raw_text = hooks_path.read_text(encoding="utf-8")
    parsed = json.loads(raw_text)
    if not isinstance(parsed, dict):
        return {"action": "skipped_invalid_root", "hooks_path": str(hooks_path), "removed": False}

    removed = False
    if provider == "antigravity":
        if ANTIGRAVITY_ENTRY_KEY in parsed:
            del parsed[ANTIGRAVITY_ENTRY_KEY]
            removed = True
        if removed and not parsed:
            hooks_path.unlink()
            return {"action": "deleted_empty", "hooks_path": str(hooks_path), "removed": True}
    elif provider == "codex":
        hooks_obj = parsed.get("hooks")
        if isinstance(hooks_obj, dict) and isinstance(hooks_obj.get("PermissionRequest"), list):
            original = hooks_obj["PermissionRequest"]
            remaining = [entry for entry in original if not _is_poket_codex_entry(entry)]
            if len(remaining) != len(original):
                removed = True
                if remaining:
                    hooks_obj["PermissionRequest"] = remaining
                else:
                    del hooks_obj["PermissionRequest"]
                if not hooks_obj:
                    del parsed["hooks"]
        if removed and not parsed:
            hooks_path.unlink()
            return {"action": "deleted_empty", "hooks_path": str(hooks_path), "removed": True}

    if removed:
        _atomic_write_bytes(hooks_path, (json.dumps(parsed, indent=2) + "\n").encode("utf-8"))
        return {"action": "removed_poket_only", "hooks_path": str(hooks_path), "removed": True}
    return {"action": "noop", "hooks_path": str(hooks_path), "removed": False}


def uninstall_hooks(workspace: Path, provider: str | None = None) -> dict[str, Any]:
    """Restore latest .bak.* config byte-for-byte or remove only Poket-managed hooks."""
    if not workspace.exists() or not workspace.is_dir():
        raise FileNotFoundError(f"Workspace directory does not exist: {workspace}")

    _reject_global_config_workspace(workspace)
    providers = [provider] if provider else list(PROVIDER_HOOK_RELPATHS.keys())
    results: list[dict[str, Any]] = []

    for prov in providers:
        hooks_path = _hooks_path_for(workspace, prov)
        latest_bak = _find_latest_backup(hooks_path)
        if latest_bak is not None:
            backup_bytes = latest_bak.read_bytes()
            _atomic_write_bytes(hooks_path, backup_bytes)
            results.append(
                {
                    "provider": prov,
                    "action": "restored_backup",
                    "hooks_path": str(hooks_path),
                    "backup_path": str(latest_bak),
                    "bytes": len(backup_bytes),
                }
            )
        else:
            outcome = _remove_poket_entries_from_hooks(hooks_path, prov)
            outcome["provider"] = prov
            results.append(outcome)

    return {
        "status": "uninstalled",
        "workspace": str(workspace.resolve()),
        "results": results,
        "global_configs_modified": False,
    }


def _render_pairing_page(api_base: str | None, csrf_token: str = "") -> str:
    safe_api_base = html.escape(api_base or "Not configured — set --api-base when launching serve")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="poket-csrf" content="{html.escape(csrf_token, quote=True)}" />
  <title>Poket Bridge — Local Pairing &amp; Status</title>
  <style>
    :root {{
      --navy: #0B1020;
      --surface: rgba(18, 25, 48, 0.82);
      --border: rgba(164, 184, 255, 0.18);
      --text: #F2F5FF;
      --muted: #A9B4D0;
      --iris: #7C6BFF;
      --violet: #9F67FF;
      --cyan: #22D3EE;
      --mint: #34D399;
      --apricot: #FDBA74;
      --orange: #FB923C;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      min-height: 100vh;
      background: var(--navy);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      overflow-x: hidden;
    }}
    .waves {{
      position: fixed;
      inset: 0;
      z-index: 0;
      pointer-events: none;
      opacity: 0.45;
    }}
    main {{
      position: relative;
      z-index: 1;
      max-width: 920px;
      margin: 0 auto;
      padding: 40px 20px 64px;
    }}
    .banner {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 6px 12px;
      border-radius: 999px;
      background: rgba(251, 146, 60, 0.14);
      border: 1px solid rgba(251, 146, 60, 0.42);
      color: var(--apricot);
      font-size: 12px;
      font-weight: 600;
      letter-spacing: 0.04em;
    }}
    h1 {{
      margin: 14px 0 8px;
      font-size: clamp(28px, 4vw, 40px);
      letter-spacing: -0.02em;
    }}
    p.lead {{
      margin: 0 0 28px;
      color: var(--muted);
      line-height: 1.55;
      max-width: 68ch;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 18px;
    }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 18px;
      padding: 20px;
      backdrop-filter: blur(12px);
    }}
    .card h2 {{
      margin: 0 0 10px;
      font-size: 17px;
    }}
    label.check {{
      display: flex;
      gap: 10px;
      align-items: flex-start;
      color: var(--muted);
      font-size: 13px;
      margin: 10px 0;
      line-height: 1.4;
    }}
    input[type="text"], input[type="password"], select {{
      width: 100%;
      padding: 9px 12px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: rgba(11, 16, 32, 0.85);
      color: var(--text);
      margin-top: 6px;
      margin-bottom: 12px;
    }}
    button {{
      appearance: none;
      border: 0;
      border-radius: 12px;
      padding: 10px 16px;
      font-weight: 600;
      cursor: pointer;
      color: #0B1020;
      background: linear-gradient(120deg, var(--cyan), var(--mint));
    }}
    button:disabled {{
      opacity: 0.45;
      cursor: not-allowed;
    }}
    .qr-box {{
      margin-top: 14px;
      padding: 14px;
      border-radius: 12px;
      border: 1px dashed rgba(34, 211, 238, 0.4);
      background: rgba(11, 16, 32, 0.72);
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 12px;
      color: var(--cyan);
      word-break: break-all;
      white-space: pre-wrap;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
      margin-top: 8px;
    }}
    th, td {{
      text-align: left;
      padding: 8px 6px;
      border-bottom: 1px solid rgba(164, 184, 255, 0.12);
      color: var(--muted);
    }}
    th {{ color: var(--text); font-weight: 600; }}
    .pill {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 600;
      background: rgba(124, 107, 255, 0.2);
      color: #D7D0FF;
    }}
    .pill.warn {{ background: rgba(251, 146, 60, 0.18); color: var(--apricot); }}
    .pill.ok {{ background: rgba(52, 211, 153, 0.18); color: var(--mint); }}
  </style>
</head>
<body>
  <svg class="waves" viewBox="0 0 1440 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
    <defs>
      <linearGradient id="g1" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#7C6BFF" />
        <stop offset="50%" stop-color="#22D3EE" />
        <stop offset="100%" stop-color="#34D399" />
      </linearGradient>
      <linearGradient id="g2" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#9F67FF" />
        <stop offset="55%" stop-color="#FDBA74" />
        <stop offset="100%" stop-color="#FB923C" />
      </linearGradient>
    </defs>
    <path d="M0,190 C280,100 540,290 860,180 C1120,90 1300,220 1440,160 L1440,0 L0,0 Z" fill="url(#g1)" opacity="0.22"></path>
    <path d="M0,740 C300,640 620,860 980,710 C1200,620 1340,700 1440,650 L1440,900 L0,900 Z" fill="url(#g2)" opacity="0.20"></path>
  </svg>
  <main>
    <span class="banner">{html.escape(DEV_BUILD_NOTICE)}</span>
    <h1>Poket Bridge · Local Loopback</h1>
    <p class="lead">
      Short-lived, single-use device pairing via <code>/agents/pairing-codes</code> (300 s TTL,
      SHA-256 hashed server-side, one-time claim). Bound strictly to loopback; global
      <code>~/.codex</code> and <code>~/.gemini</code> configs are never modified.
    </p>
    <div class="grid">
      <section class="card">
        <h2>Pair Device (Consent Required)</h2>
        <div style="font-size:12px;color:var(--muted);margin-bottom:10px;">
          Backend API: <code>{safe_api_base}</code>
        </div>
        <label>Provider
          <select id="provider">
            <option value="ANTIGRAVITY">ANTIGRAVITY (workspace .agents/hooks.json)</option>
            <option value="CODEX">CODEX (workspace .codex/hooks.json)</option>
          </select>
        </label>
        <label>Project ID
          <input id="projectId" type="text" placeholder="proj_..." />
        </label>
        <label>Display Name
          <input id="displayName" type="text" value="My Mac CLI" />
        </label>
        <label>Owner Session Bearer Token (memory-only, never stored)
          <input id="ownerToken" type="password" placeholder="Paste short-lived owner JWT" />
        </label>
        <label class="check">
          <input id="consentScope" type="checkbox" />
          <span>I understand pairing creates a single-project agent credential scoped to approval actions only.</span>
        </label>
        <label class="check">
          <input id="consentUnsigned" type="checkbox" />
          <span>I acknowledge this is an unsigned, unnotarized local development preview.</span>
        </label>
        <button id="pairBtn" disabled>Request Pairing Code</button>
        <div id="pairOutput" class="qr-box">Awaiting explicit consent and pairing request.</div>
      </section>
      <section class="card">
        <h2>Detected Agent Compatibility</h2>
        <div id="matrix">Loading local detection matrix...</div>
      </section>
    </div>
    <section class="card" style="margin-top:16px" aria-labelledby="connectDesktopHeading">
      <h2 id="connectDesktopHeading">Connect Desktop Apps</h2>
      <p style="font-size:12px;color:var(--muted);margin-top:0">
        Connect workspace-local hooks safely without editing config files manually.
        Claude supports <strong>Code tab local sessions only</strong> (not classic chat/MCP dialogs).
        Codex requires separate per-hook trust review in <code>~/.codex/config.toml</code>.
      </p>
      <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:end;margin-bottom:12px">
        <label style="flex:1;min-width:200px;display:block;font-size:12px">
          Desktop App
          <select id="obApp" aria-label="Select Desktop App" style="width:100%;margin-top:4px">
            <option value="antigravity">Google Antigravity Desktop</option>
            <option value="claude">Claude Desktop (Code tab local sessions)</option>
            <option value="codex">Codex / ChatGPT Desktop</option>
          </select>
        </label>
        <label style="flex:2;min-width:260px;display:block;font-size:12px">
          Target Workspace Folder (absolute path)
          <input id="obWorkspace" type="text" placeholder="/path/to/your/project" aria-label="Target Workspace Folder" style="width:100%;margin-top:4px">
        </label>
        <button id="obPlanBtn" type="button">Preview Changes</button>
        <button id="obStatusBtn" type="button">Check Status</button>
      </div>
      <div id="obAppsList" style="font-size:12px;margin-bottom:10px" aria-live="polite">Loading detected desktop apps...</div>
      <pre id="obPreview" style="font-size:11px;background:rgba(0,0,0,0.2);padding:10px;border-radius:8px;overflow:auto;display:none" aria-live="polite"></pre>
      <div id="obConsentRow" style="display:none;margin-top:10px">
        <label style="display:flex;gap:8px;align-items:flex-start;font-size:12px;margin-bottom:8px">
          <input id="obConsentCheck" type="checkbox">
          <span>I reviewed the target workspace file above and consent to installing Poket's workspace-local hook (unrelated hooks are preserved; no global config is edited).</span>
        </label>
        <div style="display:flex;flex-wrap:wrap;gap:8px">
          <button id="obInstallBtn" type="button" disabled>Connect &amp; Install Hook</button>
          <button id="obUninstallBtn" type="button">Disconnect (Remove Workspace Hook)</button>
        </div>
        <p style="font-size:11px;color:var(--muted);margin-top:6px">
          Note: Disconnecting removes workspace-local hooks only; it does not revoke an already paired agent credential.
        </p>
      </div>
      <div id="obOutput" style="font-size:12px;margin-top:8px" role="status" aria-live="polite"></div>
    </section>
  </main>
  <script>
    const poketCsrf = (document.querySelector('meta[name="poket-csrf"]') || {{}}).content || '';
    const obApp = document.getElementById('obApp');
    const obWorkspace = document.getElementById('obWorkspace');
    const obPlanBtn = document.getElementById('obPlanBtn');
    const obStatusBtn = document.getElementById('obStatusBtn');
    const obPreview = document.getElementById('obPreview');
    const obConsentRow = document.getElementById('obConsentRow');
    const obConsentCheck = document.getElementById('obConsentCheck');
    const obInstallBtn = document.getElementById('obInstallBtn');
    const obUninstallBtn = document.getElementById('obUninstallBtn');
    const obOutput = document.getElementById('obOutput');
    let lastPlan = null;

    function obHeaders(includeCsrf) {{
      const h = {{ 'Content-Type': 'application/json' }};
      if (includeCsrf) h['X-Poket-CSRF'] = poketCsrf;
      return h;
    }}

    function syncObConsent() {{
      obInstallBtn.disabled = !(lastPlan && lastPlan.state === 'NEEDS_CONSENT' && obConsentCheck.checked);
    }}
    obConsentCheck.addEventListener('change', syncObConsent);

    async function loadObDiscover() {{
      try {{
        const r = await fetch('/api/onboarding/discover');
        const data = await r.json();
        const rows = Object.entries(data.apps || {{}}).map(([k, info]) => {{
          const ob = info.onboarding || {{}};
          const present = (info.bundles || []).find((b) => b.present);
          const ver = present ? (present.version || 'installed') : 'not installed';
          const trust = ob.requires_separate_vendor_trust ? 'Vendor hook trust required' : 'Workspace scope consent';
          return '<tr><td><strong>' + (ob.display_name || k) + '</strong></td><td>' + ver + '</td><td>' +
            (ob.hook_relpath || '-') + '</td><td>' + trust + '</td></tr>';
        }}).join('');
        document.getElementById('obAppsList').innerHTML =
          '<table><thead><tr><th>App</th><th>Detected</th><th>Target File</th><th>Consent / Trust</th></tr></thead><tbody>' +
          rows + '</tbody></table>';
      }} catch (err) {{
        document.getElementById('obAppsList').textContent = 'Failed to discover desktop apps: ' + String(err);
      }}
    }}
    loadObDiscover();

    obPlanBtn.addEventListener('click', async () => {{
      const ws = obWorkspace.value.trim();
      if (!ws) {{ obOutput.textContent = 'Enter an explicit workspace folder path first.'; return; }}
      obPlanBtn.disabled = true;
      obOutput.textContent = 'Previewing workspace changes...';
      try {{
        const r = await fetch('/api/onboarding/plan', {{
          method: 'POST',
          headers: obHeaders(false),
          body: JSON.stringify({{ app: obApp.value, workspace_path: ws }}),
        }});
        const data = await r.json();
        if (!r.ok) {{
          lastPlan = null;
          obConsentRow.style.display = 'none';
          obPreview.style.display = 'none';
          obOutput.textContent = 'Plan failed (' + r.status + '): ' + (data.detail || data.error || 'error');
          return;
        }}
        lastPlan = data;
        obConsentCheck.checked = false;
        obPreview.style.display = 'block';
        obPreview.textContent = JSON.stringify(data, null, 2);
        obConsentRow.style.display = 'block';
        syncObConsent();
        obOutput.textContent = data.state === 'NEEDS_CONSENT'
          ? 'Review complete. Confirm consent to install.'
          : 'State: ' + data.state;
      }} catch (err) {{
        obOutput.textContent = 'Plan request failed: ' + String(err);
      }} finally {{
        obPlanBtn.disabled = false;
      }}
    }});

    obStatusBtn.addEventListener('click', async () => {{
      const ws = obWorkspace.value.trim();
      if (!ws) {{ obOutput.textContent = 'Enter a workspace folder path first.'; return; }}
      obStatusBtn.disabled = true;
      try {{
        const r = await fetch('/api/onboarding/status', {{
          method: 'POST',
          headers: obHeaders(false),
          body: JSON.stringify({{ app: obApp.value, workspace_path: ws }}),
        }});
        const data = await r.json();
        obOutput.textContent = r.ok ? ('Status: ' + data.state) : ('Status error (' + r.status + '): ' + (data.detail || data.error));
      }} catch (err) {{
        obOutput.textContent = 'Status check failed: ' + String(err);
      }} finally {{
        obStatusBtn.disabled = false;
      }}
    }});

    obInstallBtn.addEventListener('click', async () => {{
      if (!lastPlan || !obConsentCheck.checked) return;
      obInstallBtn.disabled = true;
      obOutput.textContent = 'Installing workspace-local hook...';
      try {{
        const r = await fetch('/api/onboarding/install', {{
          method: 'POST',
          headers: obHeaders(true),
          body: JSON.stringify({{
            app: lastPlan.app,
            workspace_path: lastPlan.workspace_path,
            consent: true,
            expected_sha256: lastPlan.pre_sha256,
          }}),
        }});
        const data = await r.json();
        obOutput.textContent = r.ok
          ? ('Installed — State: ' + data.state + '. Command: ' + (data.hook_command || '(derived)') + '. ' + (data.message || ''))
          : ('Install refused (' + r.status + '): ' + (data.detail || data.error));
      }} catch (err) {{
        obOutput.textContent = 'Install failed: ' + String(err);
      }} finally {{
        syncObConsent();
      }}
    }});

    obUninstallBtn.addEventListener('click', async () => {{
      const ws = obWorkspace.value.trim();
      if (!ws) {{ obOutput.textContent = 'Enter a workspace folder path first.'; return; }}
      if (!window.confirm('Remove Poket workspace-local hook from ' + ws + '? Unrelated hooks will be preserved. Paired agent credentials are NOT revoked by this action.')) return;
      obUninstallBtn.disabled = true;
      try {{
        const r = await fetch('/api/onboarding/uninstall', {{
          method: 'POST',
          headers: obHeaders(true),
          body: JSON.stringify({{ app: obApp.value, workspace_path: ws }}),
        }});
        const data = await r.json();
        obOutput.textContent = r.ok
          ? ('Disconnected — State: ' + data.state + '. ' + (data.message || ''))
          : ('Disconnect refused (' + r.status + '): ' + (data.detail || data.error));
      }} catch (err) {{
        obOutput.textContent = 'Disconnect failed: ' + String(err);
      }} finally {{
        obUninstallBtn.disabled = false;
      }}
    }});
    const consentScope = document.getElementById('consentScope');
    const consentUnsigned = document.getElementById('consentUnsigned');
    const pairBtn = document.getElementById('pairBtn');
    const pairOutput = document.getElementById('pairOutput');
    function syncConsent() {{
      pairBtn.disabled = !(consentScope.checked && consentUnsigned.checked);
    }}
    consentScope.addEventListener('change', syncConsent);
    consentUnsigned.addEventListener('change', syncConsent);

    pairBtn.addEventListener('click', async () => {{
      pairOutput.textContent = 'Requesting short-lived pairing code...';
      try {{
        const resp = await fetch('/api/pairing-codes/request', {{
          method: 'POST',
          headers: {{
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + document.getElementById('ownerToken').value.trim(),
          }},
          body: JSON.stringify({{
            consent: true,
            provider: document.getElementById('provider').value,
            project_id: document.getElementById('projectId').value.trim(),
            display_name: document.getElementById('displayName').value.trim(),
          }}),
        }});
        const data = await resp.json();
        pairOutput.textContent = JSON.stringify(data, null, 2);
      }} catch (err) {{
        pairOutput.textContent = 'Request failed: ' + String(err);
      }}
    }});

    fetch('/api/detect')
      .then((r) => r.json())
      .then((data) => {{
        const rows = Object.entries(data.tools).map(([name, info]) => {{
          const cliBadge = info.cli_integration.supported
            ? '<span class="pill ok">' + info.cli_integration.status + '</span>'
            : '<span class="pill">' + info.cli_integration.status + '</span>';
          return '<tr><td><strong>' + name + '</strong><br><span style="font-size:11px">' +
            (info.installed ? (info.version || 'installed') : 'not found') +
            '</span></td><td>' + cliBadge + '</td><td><span class="pill warn">unsupported_by_default</span></td></tr>';
        }}).join('');
        document.getElementById('matrix').innerHTML =
          '<table><thead><tr><th>Tool</th><th>CLI</th><th>Desktop GUI</th></tr></thead><tbody>' +
          rows + '</tbody></table>' +
          '<p style="font-size:12px;color:var(--muted);margin-top:10px;">' +
          'Desktop GUI interception is <strong>unsupported_by_default</strong>. IDE extension &amp; managed sessions are listed in <code>/api/detect</code>.</p>';
      }})
      .catch((err) => {{
        document.getElementById('matrix').textContent = 'Failed to load matrix: ' + String(err);
      }});
  </script>
</body>
</html>
"""


def _make_handler(
    api_base: str | None,
    supervisor: BridgeConnectivitySupervisor | None = None,
    csrf_token: str | None = None,
) -> type[BaseHTTPRequestHandler]:
    server_csrf = csrf_token or secrets.token_urlsafe(32)
    loopback_ips = {"127.0.0.1", "::1", "::ffff:127.0.0.1"}

    class BridgeHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            # Never emit request headers or potential bearer tokens.
            return

        def _is_loopback_client(self) -> bool:
            client_ip = str(self.client_address[0] if self.client_address else "")
            return client_ip in loopback_ips

        def _is_valid_host_header(self) -> bool:
            host = (self.headers.get("Host") or "").strip().lower()
            if not host:
                return False
            if host.startswith("["):
                hostname = host.split("]")[0] + "]"
            else:
                hostname = host.split(":")[0]
            return hostname in {"127.0.0.1", "localhost", "[::1]"}

        def _is_valid_origin_header(self) -> bool:
            origin = (self.headers.get("Origin") or "").strip().lower()
            if not origin:
                return True
            parsed_o = urlparse(origin)
            return (
                parsed_o.scheme == "http"
                and parsed_o.hostname in {"127.0.0.1", "localhost", "::1"}
            )

        def _has_valid_csrf(self) -> bool:
            provided = (self.headers.get("X-Poket-CSRF") or "").strip()
            return bool(provided) and hmac.compare_digest(provided, server_csrf)

        def _send_json(self, status_code: int, payload: dict[str, Any]) -> None:
            raw = json.dumps(payload, indent=2).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/":
                body = _render_pairing_page(api_base, csrf_token=server_csrf).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header(
                    "Content-Security-Policy",
                    "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'",
                )
                self.end_headers()
                self.wfile.write(body)
                return
            if parsed.path == "/api/detect":
                self._send_json(HTTPStatus.OK, detect_tools())
                return
            if parsed.path == "/api/status":
                if supervisor is not None and "probe=1" in (parsed.query or ""):
                    supervisor.probe_once()
                if supervisor is not None:
                    snap = supervisor.snapshot()
                    connectivity_info: dict[str, Any] = {
                        "state": snap.state.value,
                        "endpoint_url": snap.endpoint_url,
                        "attempt": snap.attempt,
                        "last_status_code": snap.last_status_code,
                        "last_error": snap.last_error,
                        "pending_reconciled_ids": snap.pending_reconciled_ids,
                    }
                else:
                    connectivity_info = {
                        "state": ConnectionState.DISCONNECTED.value,
                        "endpoint_url": None,
                        "attempt": 0,
                        "last_status_code": None,
                        "last_error": None,
                        "pending_reconciled_ids": [],
                    }
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "bridge_version": BRIDGE_VERSION,
                        "channel": BUILD_CHANNEL,
                        "signed": False,
                        "notarized": False,
                        "production_ready": False,
                        "warning": DEV_BUILD_NOTICE,
                        "api_base_configured": bool(api_base),
                        "connectivity": connectivity_info,
                        "pairing_contract": PAIRING_CONTRACT,
                        "global_configs_modified": False,
                    },
                )
                return
            if parsed.path == "/api/onboarding/discover":
                if not self._is_loopback_client() or not self._is_valid_host_header():
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "forbidden_host_or_client"})
                    return
                self._send_json(HTTPStatus.OK, onboarding.discover())
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path in {
                "/api/onboarding/plan",
                "/api/onboarding/status",
                "/api/onboarding/install",
                "/api/onboarding/uninstall",
            }:
                if (
                    not self._is_loopback_client()
                    or not self._is_valid_host_header()
                    or not self._is_valid_origin_header()
                ):
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "forbidden_origin_host_or_client"})
                    return
                if parsed.path in {"/api/onboarding/install", "/api/onboarding/uninstall"}:
                    if not self._has_valid_csrf():
                        self._send_json(HTTPStatus.FORBIDDEN, {"error": "invalid_or_missing_csrf"})
                        return
                length = int(self.headers.get("Content-Length", "0") or "0")
                if length <= 0 or length > 16_384:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid_request_size"})
                    return
                try:
                    body = json.loads(self.rfile.read(length).decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid_json"})
                    return
                if not isinstance(body, dict):
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid_json"})
                    return
                app_name = str(body.get("app", "")).strip().lower()
                raw_ws = str(body.get("workspace_path", "")).strip()
                surface = body.get("surface")
                if not app_name or not raw_ws:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "app_and_workspace_path_required"})
                    return
                ws_path = Path(raw_ws)
                try:
                    if parsed.path == "/api/onboarding/plan":
                        p = onboarding.plan(app_name, ws_path, surface=surface)
                        self._send_json(HTTPStatus.OK, onboarding.plan_to_dict(p))
                        return
                    if parsed.path == "/api/onboarding/status":
                        st = onboarding.status(
                            app_name,
                            ws_path,
                            surface=surface,
                            vendor_trust_confirmed=bool(body.get("vendor_trust_confirmed", False)),
                            live_verified=bool(body.get("live_verified", False)),
                        )
                        self._send_json(HTTPStatus.OK, {"app": app_name, "state": st})
                        return
                    if parsed.path == "/api/onboarding/install":
                        if body.get("consent") is not True:
                            raise onboarding.OnboardingError(
                                "NEEDS_CONSENT",
                                "Explicit user consent is required before installing hooks",
                            )
                        raw_cmd = body.get("hook_command")
                        hook_cmd = str(raw_cmd).strip() if raw_cmd is not None else ""
                        if not hook_cmd:
                            derived_cmd, _ = onboarding.build_hook_command(
                                app_name,
                                workspace=ws_path,
                                require_available=True,
                            )
                            assert derived_cmd is not None
                            hook_cmd = derived_cmd
                        res = onboarding.install(
                            app_name,
                            ws_path,
                            consent_granted=(body.get("consent") is True),
                            hook_command=hook_cmd,
                            expected_sha256=body.get("expected_sha256"),
                            surface=surface,
                        )
                        self._send_json(
                            HTTPStatus.OK,
                            {
                                "app": res.app,
                                "action": res.action,
                                "state": res.state,
                                "target_path": res.target_path,
                                "hook_command": hook_cmd,
                                "changed": res.changed,
                                "backup_path": res.backup_path,
                                "pre_sha256": res.pre_sha256,
                                "post_sha256": res.post_sha256,
                                "message": res.message,
                                "timestamp_utc": res.timestamp_utc,
                            },
                        )
                        return
                    res = onboarding.uninstall(
                        app_name,
                        ws_path,
                        expected_sha256=body.get("expected_sha256"),
                    )
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "app": res.app,
                            "action": res.action,
                            "state": res.state,
                            "target_path": res.target_path,
                            "changed": res.changed,
                            "backup_path": res.backup_path,
                            "pre_sha256": res.pre_sha256,
                            "post_sha256": res.post_sha256,
                            "message": res.message,
                            "timestamp_utc": res.timestamp_utc,
                        },
                    )
                    return
                except onboarding.OnboardingError as exc:
                    code = (
                        HTTPStatus.PRECONDITION_REQUIRED
                        if exc.state == "NEEDS_CONSENT"
                        else HTTPStatus.CONFLICT
                        if exc.state == "CONFLICT"
                        else HTTPStatus.BAD_REQUEST
                    )
                    self._send_json(code, {"error": exc.state, "detail": str(exc)})
                    return

            if parsed.path != "/api/pairing-codes/request":
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
                return

            length = int(self.headers.get("Content-Length", "0") or "0")
            if length <= 0 or length > 16_384:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid_request_size"})
                return
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid_json"})
                return
            if not isinstance(body, dict) or body.get("consent") is not True:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "explicit_consent_required"},
                )
                return
            if not api_base:
                self._send_json(
                    HTTPStatus.PRECONDITION_REQUIRED,
                    {
                        "error": "api_base_not_configured",
                        "detail": "Start 'poket_bridge.py serve --api-base https://your-backend' to issue live pairing codes.",
                    },
                )
                return

            auth_header = (self.headers.get("Authorization") or "").strip()
            if not auth_header.startswith("Bearer ") or len(auth_header) < 12:
                self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "owner_bearer_token_required"})
                return

            provider = str(body.get("provider", "")).strip().upper()
            project_id = str(body.get("project_id", "")).strip()
            display_name = str(body.get("display_name", "")).strip()
            if provider not in {"ANTIGRAVITY", "CODEX"} or not project_id or not display_name:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "provider_project_id_and_display_name_required"},
                )
                return

            target_url = api_base.rstrip("/") + "/agents/pairing-codes"
            upstream_payload = json.dumps(
                {
                    "provider": provider,
                    "project_id": project_id,
                    "display_name": display_name,
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                target_url,
                data=upstream_payload,
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": auth_header,
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    resp_body = json.loads(resp.read().decode("utf-8"))
                    self._send_json(resp.status, resp_body)
            except urllib.error.HTTPError as exc:
                self._send_json(
                    exc.code,
                    {"error": "upstream_rejected", "status": exc.code},
                )
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                self._send_json(
                    HTTPStatus.BAD_GATEWAY,
                    {"error": "upstream_unreachable", "detail": str(exc)[:200]},
                )

    return BridgeHandler


def create_server(
    host: str = "127.0.0.1",
    port: int = 0,
    api_base: str | None = None,
) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server for local pairing & status."""
    if host not in SUPPORTED_LOOPBACK_HOSTS:
        raise ValueError(
            f"Refusing non-loopback bind host {host!r}. Only loopback hosts "
            f"{sorted(SUPPORTED_LOOPBACK_HOSTS)} are permitted."
        )
    validated_base: str | None = None
    supervisor: BridgeConnectivitySupervisor | None = None
    if api_base:
        validated_base = validate_endpoint_url(api_base)
        supervisor = BridgeConnectivitySupervisor(validated_base)
    return ThreadingHTTPServer((host, port), _make_handler(validated_base, supervisor))


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="poket_bridge",
        description=f"Headless Poket Bridge ({DEV_BUILD_NOTICE})",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("detect", help="Print honest JSON compatibility matrix for installed agents.")

    install_p = sub.add_parser(
        "hook-install",
        help="Install workspace-local hooks with explicit --consent and .bak.<timestamp> backup.",
    )
    install_p.add_argument("--provider", choices=sorted(PROVIDER_HOOK_RELPATHS), required=True)
    install_p.add_argument("--workspace", required=True)
    install_p.add_argument("--hook-command", default=None)
    install_p.add_argument(
        "--consent",
        action="store_true",
        help="Required explicit confirmation before modifying workspace hooks.json.",
    )

    uninstall_p = sub.add_parser(
        "uninstall",
        help="Restore latest .bak.* backup byte-for-byte or remove only Poket-managed hooks.",
    )
    uninstall_p.add_argument("--workspace", required=True)
    uninstall_p.add_argument("--provider", choices=sorted(PROVIDER_HOOK_RELPATHS), default=None)

    serve_p = sub.add_parser(
        "serve",
        help="Run loopback-only QR pairing and status HTTP server.",
    )
    serve_p.add_argument("--host", default="127.0.0.1")
    serve_p.add_argument("--port", type=int, default=0)
    serve_p.add_argument("--api-base", default=None)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "detect":
            print(json.dumps(detect_tools(), indent=2))
            return 0
        if args.command == "hook-install":
            result = install_hooks(
                provider=args.provider,
                workspace=Path(args.workspace),
                consent=bool(args.consent),
                hook_command=args.hook_command,
            )
            print(json.dumps(result, indent=2))
            return 0
        if args.command == "uninstall":
            result = uninstall_hooks(
                workspace=Path(args.workspace),
                provider=args.provider,
            )
            print(json.dumps(result, indent=2))
            return 0
        if args.command == "serve":
            server = create_server(host=args.host, port=args.port, api_base=args.api_base)
            bound_host, bound_port = server.server_address[:2]
            print(f"{DEV_BUILD_NOTICE}")
            print(f"Poket Bridge listening on http://{bound_host}:{bound_port}/", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                server.server_close()
            return 0
    except (PermissionError, ValueError, FileNotFoundError) as exc:
        print(json.dumps({"error": str(exc), "status": "failed"}), file=sys.stderr)
        return 2
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
