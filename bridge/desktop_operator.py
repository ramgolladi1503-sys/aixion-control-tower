#!/usr/bin/env python3
"""Self-orchestrating native desktop integration operator for Poket.

Provides explicit, fail-closed modes so operators never implicitly escalate
from read-only discovery into live approval requests:

- discover: Read-only inventory of installed desktop apps, CLIs, and global config
            presence/SHA-256 (never reads or prints secret contents).
- prepare:  Local isolated disposable workspace setup with hash-recorded state
            and pinned operator ScopeContract (never touches global configs).
- exercise: Guarded live-test gate. Requires explicit --live-authorized=<app>
            and never auto-approves, synthesizes decisions, or auto-resends after
            an ambiguous timeout.
- verify:   Validates state transitions, recorded evidence, and marker integrity.
- cleanup:  Restores only files created/owned by this run and verifies global
            config SHA-256 parity.
- report:   Emits a sanitized JSON summary of the current run state.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
from typing import Any, Mapping

VALID_MODES = ("discover", "prepare", "exercise", "verify", "cleanup", "report")
VALID_APPS = ("antigravity", "codex", "claude")

GLOBAL_CONFIG_RELPATHS = (
    ".gemini/config/hooks.json",
    ".codex/hooks.json",
    ".claude/settings.json",
    "Library/Application Support/Claude/claude_desktop_config.json",
)

DESKTOP_APP_SPECS: dict[str, dict[str, Any]] = {
    "antigravity": {
        "bundle_paths": ["/Applications/Antigravity.app"],
        "cli_binary": "agy",
        "gui_evidence": "PASS_VERIFIED",
        "mechanism": "workspace_local_pre_tool_use_hook",
    },
    "codex": {
        "bundle_paths": ["/Applications/Codex.app", "/Applications/ChatGPT.app"],
        "cli_binary": "codex",
        "gui_evidence": "RESEARCH_ONLY",
        "mechanism": "app_server_or_permission_request_hook_unverified_in_gui",
    },
    "claude": {
        "bundle_paths": ["/Applications/Claude.app"],
        "cli_binary": "claude",
        "gui_evidence": "RESEARCH_ONLY",
        "mechanism": "claude_code_hooks_only_no_poket_adapter",
    },
}

# Explicit, forward-safe state machine transitions.
ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
    "INIT": frozenset({"DISCOVERED"}),
    "DISCOVERED": frozenset({"PREPARED", "REPORTED"}),
    "PREPARED": frozenset({"EXERCISING", "CLEANED", "ABORTED"}),
    "EXERCISING": frozenset({"VERIFIED", "AMBIGUOUS_TIMEOUT", "ABORTED"}),
    "AMBIGUOUS_TIMEOUT": frozenset({"CLEANED", "REPORTED"}),  # Never auto-retry
    "VERIFIED": frozenset({"CLEANED"}),
    "ABORTED": frozenset({"CLEANED"}),
    "CLEANED": frozenset({"REPORTED"}),
    "REPORTED": frozenset({"REPORTED"}),
}


class OperatorError(Exception):
    """Fail-closed error raised on unauthorized or unsafe transitions."""


@dataclass
class RunState:
    run_id: str
    app: str
    state: str = "INIT"
    attempts: int = 0
    max_attempts: int = 1
    workspace_path: str | None = None
    created_paths: list[str] = field(default_factory=list)
    global_config_hashes: dict[str, str | None] = field(default_factory=dict)
    evidence: dict[str, Any] = field(default_factory=dict)
    updated_utc: str = ""

    def transition(self, target: str) -> None:
        allowed = ALLOWED_TRANSITIONS.get(self.state, frozenset())
        if target not in allowed:
            raise OperatorError(f"Invalid transition {self.state!r} -> {target!r}")
        self.state = target
        self.updated_utc = datetime.now(timezone.utc).isoformat()


def _sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def snapshot_global_config_hashes(home: Path | None = None) -> dict[str, str | None]:
    base = home or Path.home()
    return {rel: _sha256_file(base / rel) for rel in GLOBAL_CONFIG_RELPATHS}


def _read_app_metadata(bundle_path: Path) -> dict[str, Any]:
    info_plist = bundle_path / "Contents" / "Info.plist"
    if not info_plist.is_file():
        return {"path": str(bundle_path), "present": False}
    try:
        with info_plist.open("rb") as f:
            data = plistlib.load(f)
        return {
            "path": str(bundle_path),
            "present": True,
            "bundle_id": data.get("CFBundleIdentifier"),
            "version": data.get("CFBundleShortVersionString"),
            "build": data.get("CFBundleVersion"),
        }
    except Exception as exc:
        return {"path": str(bundle_path), "present": True, "error": type(exc).__name__}


def _probe_cli_version(binary: str) -> dict[str, Any]:
    resolved = shutil.which(binary)
    if not resolved:
        return {"binary": binary, "present": False, "path": None, "version": None}
    version = None
    try:
        proc = subprocess.run(
            [resolved, "--version"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        out = (proc.stdout or proc.stderr or "").strip().splitlines()
        if out:
            version = out[0][:120]
    except Exception:
        version = None
    return {"binary": binary, "present": True, "path": resolved, "version": version}


def discover(home: Path | None = None) -> dict[str, Any]:
    """Read-only inventory of desktop apps, CLIs, and global config hashes."""
    apps: dict[str, Any] = {}
    for app_name, spec in DESKTOP_APP_SPECS.items():
        apps[app_name] = {
            "bundles": [_read_app_metadata(Path(p)) for p in spec["bundle_paths"]],
            "cli": _probe_cli_version(spec["cli_binary"]),
            "gui_evidence": spec["gui_evidence"],
            "mechanism": spec["mechanism"],
        }
    return {
        "mode": "discover",
        "read_only": True,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "global_config_hashes": snapshot_global_config_hashes(home),
        "apps": apps,
    }


def _is_forbidden_workspace(workspace: Path, home: Path) -> bool:
    resolved = workspace.resolve()
    for rel in (".codex", ".gemini", ".claude", "Library/Application Support/Claude"):
        root = (home / rel).resolve()
        if resolved == root or root in resolved.parents:
            return True
    return False


def prepare(
    state: RunState,
    workspace: Path,
    *,
    home: Path | None = None,
) -> RunState:
    """Create an isolated disposable workspace and record rollback metadata."""
    base_home = home or Path.home()
    if _is_forbidden_workspace(workspace, base_home):
        raise OperatorError(f"Refusing to prepare forbidden global config path: {workspace}")
    if workspace.is_symlink():
        raise OperatorError(f"Refusing symlink workspace path: {workspace}")
    if state.state == "INIT":
        state.transition("DISCOVERED")
    state.global_config_hashes = snapshot_global_config_hashes(base_home)
    workspace.mkdir(mode=0o700, parents=True, exist_ok=True)
    fixture = workspace / "README.md"
    if not fixture.exists():
        fixture.write_text("# Poket disposable desktop operator workspace\n", encoding="utf-8")
        state.created_paths.append(str(fixture))
    state.workspace_path = str(workspace.resolve())
    state.transition("PREPARED")
    return state


def exercise(
    state: RunState,
    *,
    live_authorized: str | None,
) -> RunState:
    """Guardrail gate before any live desktop exercise.

    Refuses implicit escalation and refuses retries after an ambiguous timeout.
    """
    if state.state == "AMBIGUOUS_TIMEOUT":
        raise OperatorError("Refusing to auto-retry after AMBIGUOUS_TIMEOUT")
    if live_authorized != state.app:
        raise OperatorError(
            f"Live exercise requires explicit --live-authorized={state.app}"
        )
    if state.attempts >= state.max_attempts:
        raise OperatorError(
            f"Attempt budget exhausted ({state.attempts}/{state.max_attempts})"
        )
    state.attempts += 1
    state.transition("EXERCISING")
    return state


def verify(state: RunState, *, evidence: Mapping[str, Any]) -> RunState:
    """Record sanitized verification evidence for an active exercise."""
    if state.state != "EXERCISING":
        raise OperatorError(f"Cannot verify from state {state.state!r}")
    state.evidence = dict(evidence)
    state.transition("VERIFIED")
    return state


def mark_ambiguous_timeout(state: RunState, *, reason: str) -> RunState:
    """Fail closed without retrying when a live request outcome is uncertain."""
    if state.state != "EXERCISING":
        raise OperatorError(f"Cannot mark timeout from state {state.state!r}")
    state.evidence["timeout_reason"] = reason
    state.transition("AMBIGUOUS_TIMEOUT")
    return state


def cleanup(state: RunState, *, home: Path | None = None) -> dict[str, Any]:
    """Remove only files created by this run and verify global config parity."""
    removed: list[str] = []
    for raw_path in reversed(state.created_paths):
        p = Path(raw_path)
        if p.is_symlink() or p.is_file():
            p.unlink(missing_ok=True)
            removed.append(raw_path)
    post_hashes = snapshot_global_config_hashes(home)
    global_unchanged = (post_hashes == state.global_config_hashes)
    if state.state not in {"CLEANED", "REPORTED"}:
        state.transition("CLEANED")
    return {
        "removed_paths": removed,
        "global_configs_unchanged": global_unchanged,
    }


def report(state: RunState) -> dict[str, Any]:
    if state.state in {"DISCOVERED", "AMBIGUOUS_TIMEOUT", "CLEANED", "REPORTED"}:
        state.transition("REPORTED")
    return asdict(state)


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=VALID_MODES)
    p.add_argument("--app", choices=VALID_APPS, default="antigravity")
    p.add_argument("--live-authorized", choices=VALID_APPS)
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.mode == "discover":
        print(json.dumps(discover(), indent=2))
        return 0
    if args.mode == "exercise":
        if args.live_authorized != args.app:
            print(
                f"Refused: exercise requires explicit --live-authorized={args.app}",
                file=sys.stderr,
            )
            return 2
        print(
            json.dumps(
                {
                    "mode": "exercise",
                    "app": args.app,
                    "status": "AUTHORIZATION_GATE_ONLY_NO_LIVE_ACTION_DISPATCHED",
                },
                indent=2,
            )
        )
        return 0
    print(json.dumps({"mode": args.mode, "app": args.app, "status": "NOOP"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
