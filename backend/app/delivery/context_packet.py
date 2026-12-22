from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any


class AgentRole(StrEnum):
    ANALYST = "ANALYST"
    ARCHITECT = "ARCHITECT"
    IMPLEMENTER = "IMPLEMENTER"
    REVIEWER = "REVIEWER"
    QA = "QA"
    RELEASE_MANAGER = "RELEASE_MANAGER"


_SECRET_PATTERNS = [
    re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-+/=]{12,}"),
    re.compile(r"\b(ghp|ghs|gho|ghu|github_pat)_[A-Za-z0-9_]{12,}\b"),
    re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_\-]{12,}\b"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"),
]


def redact_secrets(text: str) -> str:
    result = text
    for pattern in _SECRET_PATTERNS:
        if "PRIVATE KEY" in pattern.pattern:
            result = pattern.sub("[REDACTED_PRIVATE_KEY]", result)
        elif pattern.groups >= 1 and "bearer" in pattern.pattern.lower():
            result = pattern.sub(r"\1[REDACTED]", result)
        else:
            result = pattern.sub("[REDACTED_SECRET]", result)
    return result


@dataclass(frozen=True)
class ObjectiveVersion:
    objective_id: str
    version: int
    statement: str
    approved: bool = True


@dataclass(frozen=True)
class RequirementVersion:
    requirement_id: str
    version: int
    text: str
    objective_id: str


@dataclass(frozen=True)
class ArchitectureDecision:
    adr_id: str
    version: int
    title: str
    constraint: str
    status: str = "ACCEPTED"  # PROPOSED | ACCEPTED | SUPERSEDED


@dataclass(frozen=True)
class ArtifactRef:
    artifact_id: str
    kind: str  # BRANCH | PR | COMMIT | DIFF | REPORT
    uri: str
    commit_sha: str | None = None


@dataclass(frozen=True)
class EvidenceRef:
    evidence_id: str
    kind: str  # CI_CHECK | QA_REPORT | UNIT_TEST | UAT_SIGN_OFF
    commit_sha: str
    passed: bool
    summary: str
    self_verification: bool = False
    recorded_by: str = ""
    recorded_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class Defect:
    defect_id: str
    story_id: str
    category: str  # CODE | ARCHITECTURE | REQUIREMENT
    summary: str
    commit_sha: str | None
    evidence_id: str
    resolved: bool = False


@dataclass
class DeliveryAuditEvent:
    event_type: str
    project_id: str
    story_id: str | None
    actor: str
    details: dict[str, Any]
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class Story:
    story_id: str
    project_id: str
    title: str
    objective_id: str
    objective_version: int
    requirement_ids: list[str]
    adr_ids: list[str]
    acceptance_criteria: list[str]
    status: str = "BACKLOG"
    owner_user_id: str | None = None
    assigned_provider: str | None = None
    assigned_role: AgentRole | None = None
    packet_hash: str | None = None
    repository_full_name: str | None = None
    branch_name: str | None = None
    pr_number: int | None = None
    commit_sha: str | None = None
    approved_commit_sha: str | None = None
    approved_by: str | None = None
    released: bool = False
    revalidation_required: bool = False
    evidence_refs: list[EvidenceRef] = field(default_factory=list)
    artifacts: list[ArtifactRef] = field(default_factory=list)
    defects: list[Defect] = field(default_factory=list)


@dataclass
class ProjectAuthorityRecord:
    project_id: str
    workspace_id: str
    repository_full_name: str
    objectives: dict[str, ObjectiveVersion] = field(default_factory=dict)
    requirements: dict[str, RequirementVersion] = field(default_factory=dict)
    adrs: dict[str, ArchitectureDecision] = field(default_factory=dict)
    stories: dict[str, Story] = field(default_factory=dict)


@dataclass(frozen=True)
class TaskContextPacket:
    project_id: str
    story_id: str
    role: AgentRole
    provider: str
    objective_id: str
    objective_version: int
    objective_statement: str
    requirement_refs: list[dict[str, Any]]
    architecture_constraints: list[dict[str, Any]]
    repository_full_name: str
    commit_sha: str | None
    acceptance_criteria: list[str]
    allowed_tools: list[str]
    deliverables: list[str]
    evidence_expectations: list[str]
    source_revisions: dict[str, Any]
    packet_hash: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_id": self.project_id,
            "story_id": self.story_id,
            "role": self.role.value,
            "provider": self.provider,
            "objective_id": self.objective_id,
            "objective_version": self.objective_version,
            "objective_statement": self.objective_statement,
            "requirement_refs": self.requirement_refs,
            "architecture_constraints": self.architecture_constraints,
            "repository_full_name": self.repository_full_name,
            "commit_sha": self.commit_sha,
            "acceptance_criteria": self.acceptance_criteria,
            "allowed_tools": self.allowed_tools,
            "deliverables": self.deliverables,
            "evidence_expectations": self.evidence_expectations,
            "source_revisions": self.source_revisions,
            "packet_hash": self.packet_hash,
        }


def build_context_packet(
    *,
    project: ProjectAuthorityRecord,
    story: Story,
    role: AgentRole,
    provider: str,
    allowed_tools: list[str],
    deliverables: list[str],
    evidence_expectations: list[str],
) -> TaskContextPacket:
    """Build a deterministic, secret-redacted, SHA-256-hashed task context packet."""
    if story.project_id != project.project_id:
        raise ValueError("Cross-project context packet denied")
    objective = project.objectives.get(story.objective_id)
    if objective is None:
        raise ValueError(f"Unknown objective {story.objective_id}")

    req_refs = [
        {
            "requirement_id": req.requirement_id,
            "version": req.version,
            "text": redact_secrets(req.text),
        }
        for rid in sorted(story.requirement_ids)
        if (req := project.requirements.get(rid)) is not None
    ]
    adr_refs = [
        {
            "adr_id": adr.adr_id,
            "version": adr.version,
            "title": redact_secrets(adr.title),
            "constraint": redact_secrets(adr.constraint),
        }
        for aid in sorted(story.adr_ids)
        if (adr := project.adrs.get(aid)) is not None
    ]
    source_revisions = {
        "objective_version": objective.version,
        "requirements": {r["requirement_id"]: r["version"] for r in req_refs},
        "adrs": {a["adr_id"]: a["version"] for a in adr_refs},
        "commit_sha": story.commit_sha,
    }
    material = {
        "project_id": project.project_id,
        "story_id": story.story_id,
        "role": role.value,
        "provider": provider,
        "objective_id": objective.objective_id,
        "objective_version": objective.version,
        "objective_statement": redact_secrets(objective.statement),
        "requirement_refs": req_refs,
        "architecture_constraints": adr_refs,
        "repository_full_name": project.repository_full_name,
        "commit_sha": story.commit_sha,
        "acceptance_criteria": [redact_secrets(c) for c in story.acceptance_criteria],
        "allowed_tools": sorted(allowed_tools),
        "deliverables": [redact_secrets(d) for d in deliverables],
        "evidence_expectations": [redact_secrets(e) for e in evidence_expectations],
        "source_revisions": source_revisions,
    }
    canonical = json.dumps(material, sort_keys=True, separators=(",", ":")).encode("utf-8")
    packet_hash = "sha256:" + hashlib.sha256(canonical).hexdigest()

    return TaskContextPacket(
        **{**material, "role": role},
        packet_hash=packet_hash,
    )


def detect_impacted_stories(
    *,
    project: ProjectAuthorityRecord,
    changed_objective_id: str | None = None,
    changed_adr_id: str | None = None,
) -> list[str]:
    """Mark stories referencing a changed objective or ADR as requiring revalidation."""
    impacted: list[str] = []
    for story in project.stories.values():
        hit = False
        if changed_objective_id and story.objective_id == changed_objective_id:
            hit = True
        if changed_adr_id and changed_adr_id in story.adr_ids:
            hit = True
        if hit:
            story.revalidation_required = True
            impacted.append(story.story_id)
    return sorted(impacted)
