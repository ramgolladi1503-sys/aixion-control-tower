"""Feature-flagged authenticated HTTP surface for read-only project/session discovery (PK-10A).

Disabled by default. Enable only with `AIXION_DISCOVERY_ROUTES_ENABLED=true`.
When disabled, every endpoint returns HTTP 404 without scanning or mutating state.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from .auth import require_roles, require_user
from .models import AuthUser, UserRole
from .settings import get_settings
from .workspace_access import workspace_id_for_user

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from integrations.project_discovery import (  # noqa: E402
    DiscoveryError,
    decide_proposal,
    get_confirmed_project_detail,
    list_confirmed_projects,
    list_proposals,
    scan_allowlisted_roots,
)
from integrations.session_discovery import (  # noqa: E402
    list_workspace_sessions,
    refresh_provider_sessions_readonly,
)

router = APIRouter(prefix="/discovery", tags=["discovery"])


def discovery_routes_enabled() -> bool:
    return os.getenv("AIXION_DISCOVERY_ROUTES_ENABLED", "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _require_enabled() -> None:
    if not discovery_routes_enabled():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Discovery routes are disabled",
        )


def _db_path() -> Path:
    return Path(get_settings().db_path)


def _map_error(exc: DiscoveryError) -> HTTPException:
    if exc.code in {"PROPOSAL_NOT_FOUND", "PROJECT_NOT_FOUND"}:
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{exc.code}: {exc}")
    if exc.code == "CROSS_WORKSPACE_DENIED":
        return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"{exc.code}: {exc}")
    if exc.code == "CONFLICT_UNRESOLVED":
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"{exc.code}: {exc}")
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"{exc.code}: {exc}")


class DiscoveryScanRequest(BaseModel):
    roots: list[str] = Field(min_length=1, max_length=10)
    max_depth: int = Field(default=2, ge=0, le=4)
    max_entries: int = Field(default=200, ge=1, le=500)


@router.post("/scan")
def scan_endpoint(
    payload: DiscoveryScanRequest,
    user: AuthUser = Depends(require_roles(UserRole.OWNER, UserRole.MAINTAINER)),
) -> dict[str, Any]:
    _require_enabled()
    try:
        return scan_allowlisted_roots(
            db_path=_db_path(),
            workspace_id=workspace_id_for_user(user),
            actor=user.id,
            roots=payload.roots,
            max_depth=payload.max_depth,
            max_entries=payload.max_entries,
        )
    except DiscoveryError as exc:
        raise _map_error(exc) from exc


@router.get("/proposals")
def list_proposals_endpoint(
    status_filter: str | None = None,
    user: AuthUser = Depends(require_user),
) -> dict[str, Any]:
    _require_enabled()
    items = list_proposals(_db_path(), workspace_id=workspace_id_for_user(user), status=status_filter)
    return {"proposals": items, "total": len(items)}


@router.post("/proposals/{proposal_id}/confirm")
def confirm_proposal_endpoint(
    proposal_id: str,
    user: AuthUser = Depends(require_roles(UserRole.OWNER, UserRole.MAINTAINER)),
) -> dict[str, Any]:
    _require_enabled()
    try:
        return decide_proposal(
            _db_path(),
            proposal_id,
            workspace_id=workspace_id_for_user(user),
            actor=user.id,
            action="CONFIRM",
        )
    except DiscoveryError as exc:
        raise _map_error(exc) from exc


@router.post("/proposals/{proposal_id}/reject")
def reject_proposal_endpoint(
    proposal_id: str,
    user: AuthUser = Depends(require_roles(UserRole.OWNER, UserRole.MAINTAINER)),
) -> dict[str, Any]:
    _require_enabled()
    try:
        return decide_proposal(
            _db_path(),
            proposal_id,
            workspace_id=workspace_id_for_user(user),
            actor=user.id,
            action="REJECT",
        )
    except DiscoveryError as exc:
        raise _map_error(exc) from exc


@router.get("/projects")
def list_projects_endpoint(
    user: AuthUser = Depends(require_user),
) -> dict[str, Any]:
    _require_enabled()
    items = list_confirmed_projects(_db_path(), workspace_id=workspace_id_for_user(user))
    return {"projects": items, "total": len(items)}


@router.get("/projects/{project_id}")
def get_project_detail_endpoint(
    project_id: str,
    user: AuthUser = Depends(require_user),
) -> dict[str, Any]:
    _require_enabled()
    try:
        return get_confirmed_project_detail(
            _db_path(), project_id, workspace_id=workspace_id_for_user(user)
        )
    except DiscoveryError as exc:
        raise _map_error(exc) from exc


class RefreshSessionsRequest(BaseModel):
    include_codex_metadata: bool = False


@router.post("/sessions/refresh")
def refresh_sessions_endpoint(
    payload: RefreshSessionsRequest | None = None,
    user: AuthUser = Depends(require_roles(UserRole.OWNER, UserRole.MAINTAINER)),
) -> dict[str, Any]:
    _require_enabled()
    return refresh_provider_sessions_readonly(
        db_path=_db_path(),
        workspace_id=workspace_id_for_user(user),
        include_codex_metadata=bool(payload.include_codex_metadata) if payload else False,
    )


@router.get("/sessions")
def list_sessions_endpoint(
    user: AuthUser = Depends(require_user),
) -> dict[str, Any]:
    _require_enabled()
    return list_workspace_sessions(_db_path(), workspace_id=workspace_id_for_user(user))
