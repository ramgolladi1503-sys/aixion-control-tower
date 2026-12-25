#!/usr/bin/env python3
"""Self-service native desktop Bridge onboarding engine for Poket (v1.57).

Reuses bridge.desktop_operator for read-only discovery, forbidden global-root
protection, and global config SHA-256 hashing. Provides plan-first,
consent-gated, transactional, ownership-aware, idempotent install/uninstall for:
- Antigravity Desktop (workspace .agents/hooks.json, PreToolUse)
- Claude Desktop Code tab local sessions (workspace .claude/settings.json, PreToolUse)
- Codex / ChatGPT Desktop (workspace .codex/hooks.json, PermissionRequest)

Design guarantees:
- Never modifies ~/.codex, ~/.gemini, ~/.claude, or ~/Library/Application Support/Claude.
- Never spoofs or silently writes Codex [hooks.state] per-hook trust.
- Never reports CONNECTED_VERIFIED from local file presence alone.
- Never embeds secrets inside hook definitions or logs.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shlex
import stat
import tempfile
from typing import Any

from bridge import desktop_operator as op

INSTALLED_BRIDGE_ROOT = Path("/usr/local/poket-bridge")
ANTIGRAVITY_HOOK_NAMESPACE = "aixion-mobile-approval-workspace"
POKET_HOOK_MARKERS: dict[str, str] = {
    "antigravity": "aixion_pre_tool_hook.py",
    "claude": "aixion_claude_hook.py",
    "codex": "aixion_permission_request_hook.py",
}
ADAPTER_HOOK_SCRIPTS: dict[str, str] = {
    "antigravity": "integrations/antigravity/aixion_pre_tool_hook.py",
    "claude": "integrations/claude/aixion_claude_hook.py",
    "codex": "integrations/codex/aixion_permission_request_hook.py",
}
POKET_HOOK_SUBCOMMAND_MARKERS: dict[str, str] = {
    "antigravity": "hook antigravity",
    "claude": "hook claude",
    "codex": "hook codex",
}

ONBOARDING_STATES = frozenset({
    "NOT_INSTALLED",
    "NEEDS_CONSENT",
    "NEEDS_VENDOR_TRUST",
    "INSTALLED_UNVERIFIED",
    "CONNECTED_VERIFIED",
    "UNSUPPORTED",
    "CONFLICT",
    "DISCONNECTED",
})

ADAPTER_CAPABILITY_MATRIX: dict[str, dict[str, Any]] = {
    "antigravity": {
        "display_name": "Google Antigravity Desktop",
        "proven_versions": ["2.42.0"],
        "supported_surfaces": ["desktop_gui"],
        "unsupported_surfaces": [],
        "hook_relpath": ".agents/hooks.json",
        "hook_events": ["PreToolUse"],
        "vendor_trust_step": "workspace_scope_consent",
        "requires_separate_vendor_trust": False,
        "evidence_commit": "e7568a9c9ac1da561acd305b46b9be7dbe038d9b",
        "uninstall_semantics": "remove_namespaced_key_only",
    },
    "claude": {
        "display_name": "Claude Desktop (Code tab local sessions)",
        "proven_versions": ["20.3155.1"],
        "supported_surfaces": ["code_tab_local"],
        "unsupported_surfaces": ["classic_chat_mcp"],
        "hook_relpath": ".claude/settings.json",
        "hook_events": ["PreToolUse"],
        "vendor_trust_step": "code_tab_workspace_selection",
        "requires_separate_vendor_trust": False,
        "evidence_commit": "ce86208b9e7ab5d1695a538970bd39828f450bc5",
        "uninstall_semantics": "remove_poket_hook_entries_only",
    },
    "codex": {
        "display_name": "Codex / ChatGPT Desktop",
        "proven_versions": ["26.1218.51550"],
        "bundled_runtime_proven": ["codex-cli 0.180.0-alpha.5.1"],
        "supported_surfaces": ["desktop_gui"],
        "unsupported_surfaces": [],
        "hook_relpath": ".codex/hooks.json",
        "hook_events": ["PermissionRequest"],
        "vendor_trust_step": "codex_per_hook_trust_review_in_hooks_state",
        "requires_separate_vendor_trust": True,
        "evidence_commit": "01a7995c7de33600a930c08417d6f79df9230959",
        "uninstall_semantics": "remove_poket_hook_entries_only_leave_user_config_untouched",
    },
}

DEFAULT_MAX_HOOK_BYTES = 64 * 1024


class OnboardingError(Exception):
    """Fail-closed onboarding error."""

    def __init__(self, state: str, message: str) -> None:
        super().__init__(message)
        self.state = state


@dataclass(frozen=True)
class OnboardingPlan:
    app: str
    surface: str
    state: str
    workspace_path: str
    target_path: str
    target_exists: bool
    pre_sha256: str | None
    vendor_trust_required: bool
    vendor_trust_step: str
    supported_version_hint: list[str]
    rollback_guarantee: str
    hook_command: str | None = None
    runtime_source: str = "unavailable"
    runtime_available: bool = False
    installed_pkg_verified: bool = False
    reasons: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class OnboardingResult:
    app: str
    action: str
    state: str
    target_path: str
    changed: bool
    backup_path: str | None
    pre_sha256: str | None
    post_sha256: str | None
    message: str
    timestamp_utc: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str | None:
    if not os.path.lexists(path):
        return None
    if path.is_symlink() or not path.is_file():
        raise OnboardingError("CONFLICT", f"Refusing non-regular file or symlink: {path}")
    return _sha256_bytes(path.read_bytes())


def _check_safe_workspace(workspace: Path, home: Path) -> Path:
    if workspace.is_symlink():
        raise OnboardingError("CONFLICT", f"Refusing symlink workspace: {workspace}")
    if op._is_forbidden_workspace(workspace, home):
        raise OnboardingError("CONFLICT", f"Refusing forbidden global config path: {workspace}")
    return workspace.resolve()


def _check_target_safety(target: Path) -> None:
    parent = target.parent
    if os.path.lexists(parent) and parent.is_symlink():
        raise OnboardingError("CONFLICT", f"Refusing symlink hook directory: {parent}")
    if os.path.lexists(target):
        if target.is_symlink():
            raise OnboardingError("CONFLICT", f"Refusing symlink hook file: {target}")
        st = target.lstat()
        if not stat.S_ISREG(st.st_mode):
            raise OnboardingError("CONFLICT", f"Refusing non-regular hook target: {target}")
        if st.st_uid != os.getuid():
            raise OnboardingError("CONFLICT", f"Hook file is not owned by current user: {target}")


def _read_json_dict(path: Path) -> tuple[dict[str, Any], str | None]:
    if not os.path.lexists(path):
        return {}, None
    _check_target_safety(path)
    raw = path.read_bytes()
    if len(raw) > DEFAULT_MAX_HOOK_BYTES:
        raise OnboardingError("CONFLICT", f"Hook file exceeds {DEFAULT_MAX_HOOK_BYTES} bytes")
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise OnboardingError("CONFLICT", f"Malformed JSON in {path}: {exc}") from exc
    if not isinstance(parsed, dict):
        raise OnboardingError("CONFLICT", f"Hook file root must be a JSON object: {path}")
    return parsed, _sha256_bytes(raw)


def _atomic_write_json(path: Path, data: dict[str, Any], mode: int = 0o600) -> str:
    payload = (json.dumps(data, indent=2) + "\n").encode("utf-8")
    # Validate round-trip JSON before writing.
    json.loads(payload.decode("utf-8"))
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.parent.is_symlink():
        raise OnboardingError("CONFLICT", f"Refusing symlink hook parent: {path.parent}")
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    tmp_path = Path(tmp_name)
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, "wb") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
    return _sha256_bytes(payload)


def _backup_existing(path: Path) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup = path.with_name(f"{path.name}.poket-backup-{stamp}")
    raw = path.read_bytes()
    fd = os.open(backup, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    os.chmod(backup, 0o600)
    return backup


def _entry_contains_marker(entry: Any, marker: str, subcmd_marker: str | None = None) -> bool:
    if not isinstance(entry, dict):
        return False

    def _matches(cmd: Any) -> bool:
        s = str(cmd or "")
        return marker in s or (bool(subcmd_marker) and subcmd_marker in s and "poket-bridge" in s)

    hooks = entry.get("hooks")
    if isinstance(hooks, list):
        return any(
            isinstance(h, dict) and _matches(h.get("command", ""))
            for h in hooks
        )
    return _matches(entry.get("command", ""))


def _reject_embedded_secret(hook_command: str) -> None:
    lowered = hook_command.lower()
    for bad in ("bearer ", "api_key=", "token=", "secret=", "password=", "-----begin "):
        if bad in lowered:
            raise OnboardingError("CONFLICT", "Refusing to embed secret-like material inside hook command")


def _validate_runtime_root(candidate: Path) -> bool:
    launcher = candidate / "bin" / "poket-bridge"
    py = candidate / "runtime" / "bin" / "python3"
    return (
        launcher.is_file()
        and os.access(launcher, os.X_OK)
        and py.is_file()
        and os.access(py, os.X_OK)
    )


def resolve_packaged_runtime_root(override: Path | None = None) -> tuple[Path | None, str]:
    """Locate a self-contained Poket Bridge runtime without falling back to system Python."""
    if override is not None:
        resolved = override.expanduser().resolve()
        if _validate_runtime_root(resolved):
            return resolved, "override"
        return None, "unavailable"
    env_root = os.environ.get("POKET_BRIDGE_ROOT", "").strip()
    if env_root:
        cand = Path(env_root).expanduser().resolve()
        if _validate_runtime_root(cand):
            return cand, "env_override"
        return None, "unavailable"
    if _validate_runtime_root(INSTALLED_BRIDGE_ROOT):
        return INSTALLED_BRIDGE_ROOT, "installed_pkg"
    # Relocation-safe discovery for extracted-payload runs (never hardcodes /tmp paths).
    here = Path(__file__).resolve()
    for parent in (here.parent, here.parent.parent):
        if _validate_runtime_root(parent):
            return parent, "bundled_relative"
    return None, "unavailable"


def claude_workspace_config_path(workspace: Path) -> Path:
    """Return the deterministic, workspace-scoped, non-secret Claude hook config path."""
    if workspace.is_symlink():
        raise OnboardingError("CONFLICT", f"Refusing symlink workspace: {workspace}")
    resolved_ws = workspace.resolve()
    cfg_dir = resolved_ws / ".claude"
    if os.path.lexists(cfg_dir) and cfg_dir.is_symlink():
        raise OnboardingError("CONFLICT", f"Refusing symlink Claude config directory: {cfg_dir}")
    cfg_path = cfg_dir / "poket_claude_config.json"
    if os.path.lexists(cfg_path) and cfg_path.is_symlink():
        raise OnboardingError("CONFLICT", f"Refusing symlink Claude config file: {cfg_path}")
    # Ensure strict containment inside resolved workspace (no traversal).
    try:
        cfg_path.relative_to(resolved_ws)
    except ValueError as exc:
        raise OnboardingError("CONFLICT", f"Claude config path escapes workspace: {cfg_path}") from exc
    return cfg_path


def build_hook_command(
    app: str,
    *,
    workspace: Path | None = None,
    runtime_root: Path | None = None,
    require_available: bool = True,
) -> tuple[str | None, dict[str, Any]]:
    """Build a safe, vendor-specific packaged launcher command (`poket-bridge hook <app>`).

    For Claude Code-tab local sessions when a workspace is provided, deterministically
    attaches `--config <workspace>/.claude/poket_claude_config.json` (non-secret,
    owner-only 0600, validated against symlinks/traversal). Never embeds secrets.
    """
    if app not in ADAPTER_CAPABILITY_MATRIX:
        raise OnboardingError("UNSUPPORTED", f"Unsupported desktop app: {app!r}")
    root, source = resolve_packaged_runtime_root(override=runtime_root)
    script_rel = ADAPTER_HOOK_SCRIPTS[app]
    if root is None:
        if require_available:
            raise OnboardingError(
                "CONFLICT",
                "Packaged Poket Bridge launcher and bundled Python runtime are unavailable; "
                "refusing to fall back to /usr/bin/python3.",
            )
        return None, {
            "runtime_source": "unavailable",
            "runtime_available": False,
            "installed_pkg_verified": False,
        }
    launcher = root / "bin" / "poket-bridge"
    adapter_script = root / script_rel
    launcher_str = str(launcher)
    if any(ch in launcher_str for ch in ("\x00", "\n", "\r")):
        raise OnboardingError("CONFLICT", "Refusing launcher path containing control characters")
    if not adapter_script.is_file():
        if require_available:
            raise OnboardingError(
                "CONFLICT",
                f"Bundled adapter script missing for {app}: {adapter_script}",
            )
        return None, {
            "runtime_source": source,
            "runtime_available": False,
            "installed_pkg_verified": False,
        }
    cmd = f"{shlex.quote(launcher_str)} hook {app}"
    config_ref: str | None = None
    if app == "claude" and workspace is not None:
        cfg_path = claude_workspace_config_path(workspace)
        cfg_str = str(cfg_path)
        if any(ch in cfg_str for ch in ("\x00", "\n", "\r")):
            raise OnboardingError("CONFLICT", "Refusing Claude config path containing control characters")
        cmd = f"{cmd} --config {shlex.quote(cfg_str)}"
        config_ref = cfg_str
    return cmd, {
        "runtime_source": source,
        "runtime_available": True,
        "installed_pkg_verified": False,
        "config_path": config_ref,
    }


def _build_poket_entry(app: str, hook_command: str) -> dict[str, Any]:
    _reject_embedded_secret(hook_command)
    if app == "antigravity":
        return {
            "PreToolUse": [
                {
                    "matcher": "^(run_command|write_file|write_to_file|replace_file_content|multi_replace_file_content)$",
                    "hooks": [{"type": "command", "command": hook_command, "timeout": 960}],
                }
            ]
        }
    if app == "claude":
        return {
            "matcher": "Write|Edit|Bash|mcp__.*",
            "hooks": [{"type": "command", "command": hook_command, "timeout": 960}],
        }
    if app == "codex":
        return {
            "matcher": "*",
            "hooks": [
                {
                    "type": "command",
                    "command": hook_command,
                    "timeout": 960,
                    "statusMessage": "Waiting for Poket approval",
                }
            ],
        }
    raise OnboardingError("UNSUPPORTED", f"Unsupported app: {app!r}")


def _has_poket_hook(app: str, data: dict[str, Any]) -> bool:
    marker = POKET_HOOK_MARKERS[app]
    subcmd = POKET_HOOK_SUBCOMMAND_MARKERS[app]
    if app == "antigravity":
        return ANTIGRAVITY_HOOK_NAMESPACE in data
    hooks = data.get("hooks")
    if not isinstance(hooks, dict):
        return False
    event = "PreToolUse" if app == "claude" else "PermissionRequest"
    entries = hooks.get(event)
    if not isinstance(entries, list):
        return False
    return any(_entry_contains_marker(e, marker, subcmd) for e in entries)


def discover(home: Path | None = None) -> dict[str, Any]:
    """Read-only discovery combining desktop_operator with capability matrix."""
    raw = op.discover(home=home)
    for app_name, spec in ADAPTER_CAPABILITY_MATRIX.items():
        if app_name in raw["apps"]:
            raw["apps"][app_name]["onboarding"] = {
                "display_name": spec["display_name"],
                "proven_versions": spec["proven_versions"],
                "supported_surfaces": spec["supported_surfaces"],
                "unsupported_surfaces": spec["unsupported_surfaces"],
                "hook_relpath": spec["hook_relpath"],
                "vendor_trust_step": spec["vendor_trust_step"],
                "requires_separate_vendor_trust": spec["requires_separate_vendor_trust"],
            }
    return raw


def plan(
    app: str,
    workspace: Path,
    *,
    surface: str | None = None,
    home: Path | None = None,
) -> OnboardingPlan:
    """Read-only preview of what onboarding would touch for a workspace."""
    if app not in ADAPTER_CAPABILITY_MATRIX:
        raise OnboardingError("UNSUPPORTED", f"Unsupported desktop app: {app!r}")
    spec = ADAPTER_CAPABILITY_MATRIX[app]
    chosen_surface = surface or spec["supported_surfaces"][0]
    base_home = home or Path.home()
    safe_ws = _check_safe_workspace(workspace, base_home)
    target = safe_ws / spec["hook_relpath"]

    if chosen_surface in spec["unsupported_surfaces"] or chosen_surface not in spec["supported_surfaces"]:
        return OnboardingPlan(
            app=app,
            surface=chosen_surface,
            state="UNSUPPORTED",
            workspace_path=str(safe_ws),
            target_path=str(target),
            target_exists=os.path.lexists(target),
            pre_sha256=None,
            vendor_trust_required=spec["requires_separate_vendor_trust"],
            vendor_trust_step=spec["vendor_trust_step"],
            supported_version_hint=spec["proven_versions"],
            rollback_guarantee="No changes permitted for unsupported surface",
            reasons=[f"Surface {chosen_surface!r} is unsupported for {spec['display_name']}"],
        )

    pre_sha = _sha256_file(target)
    hook_cmd, rt_meta = build_hook_command(app, workspace=safe_ws, require_available=False)
    reasons: list[str] = []
    if not rt_meta["runtime_available"]:
        reasons.append(
            "Packaged Poket Bridge launcher/runtime not detected; install will fail closed rather than use /usr/bin/python3."
        )
    return OnboardingPlan(
        app=app,
        surface=chosen_surface,
        state="NEEDS_CONSENT",
        workspace_path=str(safe_ws),
        target_path=str(target),
        target_exists=pre_sha is not None,
        pre_sha256=pre_sha,
        vendor_trust_required=spec["requires_separate_vendor_trust"],
        vendor_trust_step=spec["vendor_trust_step"],
        supported_version_hint=spec["proven_versions"],
        rollback_guarantee="Preserves unrelated hooks; creates 0600 backup; removes only Poket-owned entry on uninstall",
        hook_command=hook_cmd,
        runtime_source=rt_meta["runtime_source"],
        runtime_available=rt_meta["runtime_available"],
        installed_pkg_verified=rt_meta["installed_pkg_verified"],
        reasons=reasons,
    )


def status(
    app: str,
    workspace: Path,
    *,
    surface: str | None = None,
    vendor_trust_confirmed: bool = False,
    live_verified: bool = False,
    home: Path | None = None,
) -> str:
    """Return honest onboarding state; never reports CONNECTED_VERIFIED from file presence alone."""
    if app not in ADAPTER_CAPABILITY_MATRIX:
        return "UNSUPPORTED"
    spec = ADAPTER_CAPABILITY_MATRIX[app]
    chosen_surface = surface or spec["supported_surfaces"][0]
    if chosen_surface in spec["unsupported_surfaces"] or chosen_surface not in spec["supported_surfaces"]:
        return "UNSUPPORTED"
    base_home = home or Path.home()
    try:
        safe_ws = _check_safe_workspace(workspace, base_home)
        target = safe_ws / spec["hook_relpath"]
        data, _ = _read_json_dict(target)
    except OnboardingError:
        return "CONFLICT"
    if not _has_poket_hook(app, data):
        return "NOT_INSTALLED"
    if spec["requires_separate_vendor_trust"] and not vendor_trust_confirmed:
        return "NEEDS_VENDOR_TRUST"
    if live_verified:
        return "CONNECTED_VERIFIED"
    return "INSTALLED_UNVERIFIED"


def install(
    app: str,
    workspace: Path,
    *,
    consent_granted: bool,
    hook_command: str,
    expected_sha256: str | None = None,
    surface: str | None = None,
    home: Path | None = None,
) -> OnboardingResult:
    """Transactionally install a Poket-owned workspace-local hook entry."""
    if not consent_granted:
        raise OnboardingError("NEEDS_CONSENT", "Explicit user consent is required before installing hooks")
    if app not in ADAPTER_CAPABILITY_MATRIX:
        raise OnboardingError("UNSUPPORTED", f"Unsupported desktop app: {app!r}")
    spec = ADAPTER_CAPABILITY_MATRIX[app]
    chosen_surface = surface or spec["supported_surfaces"][0]
    if chosen_surface in spec["unsupported_surfaces"] or chosen_surface not in spec["supported_surfaces"]:
        raise OnboardingError("UNSUPPORTED", f"Surface {chosen_surface!r} is unsupported for {app}")

    base_home = home or Path.home()
    safe_ws = _check_safe_workspace(workspace, base_home)
    target = safe_ws / spec["hook_relpath"]
    data, pre_sha = _read_json_dict(target)

    if expected_sha256 is not None and pre_sha != expected_sha256:
        raise OnboardingError("CONFLICT", "Target file changed concurrently (SHA-256 mismatch)")

    marker = POKET_HOOK_MARKERS[app]
    subcmd = POKET_HOOK_SUBCOMMAND_MARKERS[app]
    entry = _build_poket_entry(app, hook_command)

    # Idempotence check: if exact Poket entry is already installed, do not rewrite.
    if _has_poket_hook(app, data):
        next_state = "NEEDS_VENDOR_TRUST" if spec["requires_separate_vendor_trust"] else "INSTALLED_UNVERIFIED"
        return OnboardingResult(
            app=app,
            action="install",
            state=next_state,
            target_path=str(target),
            changed=False,
            backup_path=None,
            pre_sha256=pre_sha,
            post_sha256=pre_sha,
            message="Poket hook already installed (idempotent no-op)",
        )

    backup_path: Path | None = None
    if os.path.lexists(target):
        backup_path = _backup_existing(target)

    if app == "antigravity":
        data[ANTIGRAVITY_HOOK_NAMESPACE] = entry
    else:
        hooks = data.setdefault("hooks", {})
        if not isinstance(hooks, dict):
            raise OnboardingError("CONFLICT", "Existing 'hooks' key is not a JSON object")
        event = "PreToolUse" if app == "claude" else "PermissionRequest"
        existing_list = hooks.setdefault(event, [])
        if not isinstance(existing_list, list):
            raise OnboardingError("CONFLICT", f"Existing hooks.{event} is not a list")
        if not any(_entry_contains_marker(e, marker, subcmd) for e in existing_list):
            existing_list.append(entry)

    try:
        post_sha = _atomic_write_json(target, data, mode=0o600)
        # Post-write sanity check.
        verify_data, _ = _read_json_dict(target)
        if not _has_poket_hook(app, verify_data):
            raise OnboardingError("CONFLICT", "Post-write verification failed")
    except Exception:
        if backup_path is not None and backup_path.exists():
            os.replace(backup_path, target)
        elif pre_sha is None and target.exists():
            target.unlink(missing_ok=True)
        raise

    next_state = "NEEDS_VENDOR_TRUST" if spec["requires_separate_vendor_trust"] else "INSTALLED_UNVERIFIED"
    return OnboardingResult(
        app=app,
        action="install",
        state=next_state,
        target_path=str(target),
        changed=True,
        backup_path=str(backup_path) if backup_path else None,
        pre_sha256=pre_sha,
        post_sha256=post_sha,
        message=(
            "Installed workspace hook; separate Codex per-hook trust review required"
            if spec["requires_separate_vendor_trust"]
            else "Installed workspace hook (unverified until live GUI approval passes)"
        ),
    )


def uninstall(
    app: str,
    workspace: Path,
    *,
    expected_sha256: str | None = None,
    home: Path | None = None,
) -> OnboardingResult:
    """Remove only Poket-owned hook entries while preserving unrelated user config."""
    if app not in ADAPTER_CAPABILITY_MATRIX:
        raise OnboardingError("UNSUPPORTED", f"Unsupported desktop app: {app!r}")
    spec = ADAPTER_CAPABILITY_MATRIX[app]
    base_home = home or Path.home()
    safe_ws = _check_safe_workspace(workspace, base_home)
    target = safe_ws / spec["hook_relpath"]

    if not os.path.lexists(target):
        return OnboardingResult(
            app=app,
            action="uninstall",
            state="DISCONNECTED",
            target_path=str(target),
            changed=False,
            backup_path=None,
            pre_sha256=None,
            post_sha256=None,
            message="No hook file present (idempotent no-op)",
        )

    data, pre_sha = _read_json_dict(target)
    if expected_sha256 is not None and pre_sha != expected_sha256:
        raise OnboardingError("CONFLICT", "Target file changed concurrently (SHA-256 mismatch)")

    if not _has_poket_hook(app, data):
        return OnboardingResult(
            app=app,
            action="uninstall",
            state="DISCONNECTED",
            target_path=str(target),
            changed=False,
            backup_path=None,
            pre_sha256=pre_sha,
            post_sha256=pre_sha,
            message="No Poket-owned hook entry present (user config untouched)",
        )

    backup_path = _backup_existing(target)
    marker = POKET_HOOK_MARKERS[app]
    subcmd = POKET_HOOK_SUBCOMMAND_MARKERS[app]
    if app == "antigravity":
        data.pop(ANTIGRAVITY_HOOK_NAMESPACE, None)
    else:
        hooks = data.get("hooks")
        event = "PreToolUse" if app == "claude" else "PermissionRequest"
        if isinstance(hooks, dict) and isinstance(hooks.get(event), list):
            remaining = [e for e in hooks[event] if not _entry_contains_marker(e, marker, subcmd)]
            if remaining:
                hooks[event] = remaining
            else:
                hooks.pop(event, None)
            if not hooks:
                data.pop("hooks", None)

    if not data:
        target.unlink()
        post_sha = None
    else:
        post_sha = _atomic_write_json(target, data, mode=0o600)

    return OnboardingResult(
        app=app,
        action="uninstall",
        state="DISCONNECTED",
        target_path=str(target),
        changed=True,
        backup_path=str(backup_path),
        pre_sha256=pre_sha,
        post_sha256=post_sha,
        message="Removed Poket-owned entry only; unrelated user configuration preserved",
    )


def plan_to_dict(p: OnboardingPlan) -> dict[str, Any]:
    return asdict(p)
