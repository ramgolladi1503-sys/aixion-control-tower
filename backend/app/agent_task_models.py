from __future__ import annotations

import re
from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from .models import AgentProvider, RiskLevel, new_id, now_utc

_SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")


class AgentTaskStatus(StrEnum):
    RECEIVED = "RECEIVED"
    PLANNING = "PLANNING"
    WAITING_FOR_APPROVAL = "WAITING_FOR_APPROVAL"
    APPROVED = "APPROVED"
    DENIED = "DENIED"
    EXECUTING = "EXECUTING"
    TESTING = "TESTING"
    READY_FOR_PR = "READY_FOR_PR"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    DONE = "DONE"


class AgentTaskRequestedAction(StrEnum):
    CREATE_WORK_ORDER = "CREATE_WORK_ORDER"
    CREATE_APPROVAL = "CREATE_APPROVAL"
    REVIEW_ARCHITECTURE = "REVIEW_ARCHITECTURE"
    GENERATE_DOCS = "GENERATE_DOCS"
    OTHER = "OTHER"


class AgentTaskEventType(StrEnum):
    TASK_CREATED = "TASK_CREATED"
    PLAN_RECEIVED = "PLAN_RECEIVED"
    APPROVAL_CREATED = "APPROVAL_CREATED"
    APPROVED = "APPROVED"
    DENIED = "DENIED"
    EXECUTION_STARTED = "EXECUTION_STARTED"
    TESTS_STARTED = "TESTS_STARTED"
    TESTS_PASSED = "TESTS_PASSED"
    TESTS_FAILED = "TESTS_FAILED"
    PR_CREATED = "PR_CREATED"
    RESULT_READY = "RESULT_READY"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    DONE = "DONE"
    NOTE = "NOTE"


class AgentTaskCreate(BaseModel):
    provider: AgentProvider = AgentProvider.MANUAL
    project_id: str | None = None
    title: str
    goal: str
    context: str = ""
    source_url: str | None = None
    source_session_id: str | None = None
    source_task_id: str | None = None
    requested_action: AgentTaskRequestedAction = AgentTaskRequestedAction.CREATE_WORK_ORDER
    repository: str | None = None
    branch_preference: str | None = None
    risk_hint: RiskLevel | None = None
    requires_approval: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentTask(AgentTaskCreate):
    id: str = Field(default_factory=lambda: new_id("agent_task"))
    workspace_id: str | None = None
    status: AgentTaskStatus = AgentTaskStatus.RECEIVED
    external_agent_id: str | None = None
    external_agent_name: str | None = None
    approval_request_id: str | None = None
    worker_lease_owner: str | None = None
    worker_lease_expires_at: datetime | None = None
    worker_lease_token: str | None = None
    created_by_user_id: str | None = None
    # Server-established immutable Scope Contract binding & dispatch provenance.
    # Intentionally NOT on AgentTaskCreate so external clients cannot self-assign
    # or forge a binding via request payloads.
    # Existing persisted tasks without these fields default to legacy (scope_governed=False).
    scope_governed: bool = False
    scope_contract_id: str | None = None
    scope_contract_sha256: str | None = None
    source_dispatch_id: str | None = None
    source_work_order_id: str | None = None
    source_work_order_sha256: str | None = None
    source_idempotency_key: str | None = None
    created_at: datetime = Field(default_factory=now_utc)
    updated_at: datetime = Field(default_factory=now_utc)


def validate_agent_task_scope_binding(task: AgentTask) -> None:
    """Enforce consistent Scope Contract binding and provenance on server-created AgentTasks."""
    contract_id = (task.scope_contract_id or "").strip() if task.scope_contract_id is not None else ""
    contract_sha = (task.scope_contract_sha256 or "").strip().lower() if task.scope_contract_sha256 is not None else ""
    prov_fields = (
        task.source_dispatch_id,
        task.source_work_order_id,
        task.source_work_order_sha256,
        task.source_idempotency_key,
    )
    if task.scope_governed:
        if not contract_id:
            raise ValueError("Governed AgentTask requires a non-empty scope_contract_id.")
        if not _SHA256_HEX_RE.fullmatch(contract_sha):
            raise ValueError("Governed AgentTask requires a valid 64-character lowercase hex scope_contract_sha256.")
        if any(v is not None for v in prov_fields):
            if not (task.source_dispatch_id and task.source_dispatch_id.strip()):
                raise ValueError("Governed AgentTask provenance requires non-empty source_dispatch_id.")
            if not (task.source_work_order_id and task.source_work_order_id.strip()):
                raise ValueError("Governed AgentTask provenance requires non-empty source_work_order_id.")
            if not _SHA256_HEX_RE.fullmatch((task.source_work_order_sha256 or "").strip().lower()):
                raise ValueError("Governed AgentTask provenance requires valid 64-hex source_work_order_sha256.")
            if not _SHA256_HEX_RE.fullmatch((task.source_idempotency_key or "").strip().lower()):
                raise ValueError("Governed AgentTask provenance requires valid 64-hex source_idempotency_key.")
    else:
        if (
            task.scope_contract_id is not None
            or task.scope_contract_sha256 is not None
            or any(v is not None for v in prov_fields)
        ):
            raise ValueError(
                "Legacy (scope_governed=False) AgentTask must not carry scope contract or dispatch provenance fields."
            )


def assert_agent_task_scope_binding_immutable(existing: AgentTask, updated: AgentTask) -> None:
    """Reject any post-creation change to task identity, frozen Scope Contract, or provenance."""
    if (
        updated.id != existing.id
        or updated.project_id != existing.project_id
        or updated.workspace_id != existing.workspace_id
    ):
        raise ValueError("AgentTask identity fields (id, project_id, workspace_id) are immutable.")
    if existing.scope_governed and not updated.scope_governed:
        raise ValueError("Downgrading a governed AgentTask to legacy is prohibited.")
    if not existing.scope_governed and updated.scope_governed:
        raise ValueError("Upgrading a legacy AgentTask to governed after creation is prohibited.")
    if (
        updated.scope_governed != existing.scope_governed
        or updated.scope_contract_id != existing.scope_contract_id
        or updated.scope_contract_sha256 != existing.scope_contract_sha256
        or updated.source_dispatch_id != existing.source_dispatch_id
        or updated.source_work_order_id != existing.source_work_order_id
        or updated.source_work_order_sha256 != existing.source_work_order_sha256
        or updated.source_idempotency_key != existing.source_idempotency_key
    ):
        raise ValueError("AgentTask Scope Contract binding and dispatch provenance are immutable after creation.")


class AgentTaskEventCreate(BaseModel):
    event_type: AgentTaskEventType = AgentTaskEventType.NOTE
    message: str = ""
    status: AgentTaskStatus | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentTaskEvent(AgentTaskEventCreate):
    id: str = Field(default_factory=lambda: new_id("agent_task_event"))
    task_id: str
    actor: str = "system"
    created_at: datetime = Field(default_factory=now_utc)
