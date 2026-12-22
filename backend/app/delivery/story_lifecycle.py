from __future__ import annotations

from enum import StrEnum

from .context_packet import (
    AgentRole,
    Defect,
    DeliveryAuditEvent,
    EvidenceRef,
    ProjectAuthorityRecord,
    Story,
)


class StoryStatus(StrEnum):
    BACKLOG = "BACKLOG"
    READY = "READY"
    ASSIGNED = "ASSIGNED"
    IN_DEVELOPMENT = "IN_DEVELOPMENT"
    CODE_REVIEW_CI = "CODE_REVIEW_CI"
    QA = "QA"
    UAT = "UAT"
    DONE = "DONE"


ALLOWED_TRANSITIONS: dict[StoryStatus, frozenset[StoryStatus]] = {
    StoryStatus.BACKLOG: frozenset({StoryStatus.READY}),
    StoryStatus.READY: frozenset({StoryStatus.ASSIGNED}),
    StoryStatus.ASSIGNED: frozenset({StoryStatus.IN_DEVELOPMENT}),
    StoryStatus.IN_DEVELOPMENT: frozenset({StoryStatus.CODE_REVIEW_CI}),
    StoryStatus.CODE_REVIEW_CI: frozenset({StoryStatus.QA, StoryStatus.IN_DEVELOPMENT, StoryStatus.READY}),
    StoryStatus.QA: frozenset({StoryStatus.UAT, StoryStatus.IN_DEVELOPMENT, StoryStatus.READY}),
    StoryStatus.UAT: frozenset({StoryStatus.DONE, StoryStatus.IN_DEVELOPMENT, StoryStatus.READY}),
    StoryStatus.DONE: frozenset(),
}


class DeliveryConflictError(Exception):
    """Raised on invalid state transition, duplicate transition, stale SHA, or missing gate."""


class DeliveryAuthError(Exception):
    """Raised on cross-project access or unauthorized self-approval."""


class StoryLifecycleEngine:
    """Explicit, auditable story lifecycle with strict SHA-bound gates and defect rework."""

    def __init__(self, project: ProjectAuthorityRecord) -> None:
        self.project = project
        self.audit_events: list[DeliveryAuditEvent] = []

    def _get_story(self, story_id: str) -> Story:
        story = self.project.stories.get(story_id)
        if story is None:
            raise DeliveryAuthError(f"Story {story_id} does not belong to project {self.project.project_id}")
        if story.project_id != self.project.project_id:
            raise DeliveryAuthError("Cross-project story access denied")
        return story

    def transition(
        self,
        *,
        story_id: str,
        target: StoryStatus,
        actor: str,
        actor_is_human: bool = False,
        expected_commit_sha: str | None = None,
        owner_user_id: str | None = None,
        provider: str | None = None,
        role: AgentRole | None = None,
        packet_hash: str | None = None,
        branch_name: str | None = None,
        pr_number: int | None = None,
        commit_sha: str | None = None,
    ) -> Story:
        story = self._get_story(story_id)
        current = StoryStatus(story.status)

        if current == target:
            raise DeliveryConflictError(f"Duplicate transition: story already in {current.value}")
        if target not in ALLOWED_TRANSITIONS[current]:
            raise DeliveryConflictError(f"Invalid transition: {current.value} -> {target.value}")
        if story.revalidation_required and target != StoryStatus.READY:
            raise DeliveryConflictError(
                "Story requires explicit revalidation after objective/architecture change"
            )

        if expected_commit_sha is not None and story.commit_sha and expected_commit_sha != story.commit_sha:
            raise DeliveryConflictError("Stale commit SHA: approval/transition invalidated by changed revision")

        if target == StoryStatus.READY:
            if not story.acceptance_criteria:
                raise DeliveryConflictError("READY requires non-empty acceptance criteria")
            story.revalidation_required = False

        elif target == StoryStatus.ASSIGNED:
            if not (owner_user_id or story.owner_user_id):
                raise DeliveryConflictError("ASSIGNED requires an owner_user_id")
            if not (provider and role and packet_hash):
                raise DeliveryConflictError("ASSIGNED requires provider, role, and deterministic packet_hash")
            story.owner_user_id = owner_user_id or story.owner_user_id
            story.assigned_provider = provider
            story.assigned_role = role
            story.packet_hash = packet_hash

        elif target == StoryStatus.CODE_REVIEW_CI:
            if not commit_sha or not (branch_name or pr_number or story.branch_name or story.pr_number):
                raise DeliveryConflictError("CODE_REVIEW_CI requires commit_sha and branch/PR reference")
            if story.approved_commit_sha and story.approved_commit_sha != commit_sha:
                story.approved_commit_sha = None
                story.approved_by = None
            story.commit_sha = commit_sha
            story.branch_name = branch_name or story.branch_name
            story.pr_number = pr_number if pr_number is not None else story.pr_number

        elif target == StoryStatus.QA:
            if not story.commit_sha:
                raise DeliveryConflictError("QA requires an active commit_sha")
            ci_passed = any(
                ev.kind == "CI_CHECK" and ev.commit_sha == story.commit_sha and ev.passed
                for ev in story.evidence_refs
            )
            if not ci_passed:
                raise DeliveryConflictError(f"QA requires passing CI_CHECK evidence for {story.commit_sha}")

        elif target == StoryStatus.UAT:
            qa_passed = any(
                ev.kind == "QA_REPORT" and ev.commit_sha == story.commit_sha and ev.passed
                for ev in story.evidence_refs
            )
            if not qa_passed:
                raise DeliveryConflictError(f"UAT requires passing QA_REPORT evidence for {story.commit_sha}")

        elif target == StoryStatus.DONE:
            if not actor_is_human:
                raise DeliveryAuthError("Agents cannot self-approve DONE; human decision is required")
            if not story.commit_sha or expected_commit_sha != story.commit_sha:
                raise DeliveryConflictError("DONE requires human decision bound to the exact current commit_sha")
            story.approved_commit_sha = story.commit_sha
            story.approved_by = actor
            story.released = False  # DONE is explicitly NOT RELEASED

        story.status = target.value
        self.audit_events.append(
            DeliveryAuditEvent(
                event_type=f"story.transition.{target.value}",
                project_id=self.project.project_id,
                story_id=story.story_id,
                actor=actor,
                details={
                    "from": current.value,
                    "to": target.value,
                    "commit_sha": story.commit_sha,
                    "released": story.released,
                },
            )
        )
        return story

    def record_evidence(self, *, story_id: str, evidence: EvidenceRef, actor: str) -> None:
        story = self._get_story(story_id)
        story.evidence_refs.append(evidence)
        self.audit_events.append(
            DeliveryAuditEvent(
                event_type=f"story.evidence.{evidence.kind}",
                project_id=self.project.project_id,
                story_id=story.story_id,
                actor=actor,
                details={
                    "evidence_id": evidence.evidence_id,
                    "commit_sha": evidence.commit_sha,
                    "passed": evidence.passed,
                    "self_verification": evidence.self_verification,
                },
            )
        )

    def open_defect_and_rework(
        self,
        *,
        story_id: str,
        defect: Defect,
        actor: str,
    ) -> Story:
        """Preserve failure evidence and route defect to IN_DEVELOPMENT (CODE) or READY (DESIGN/REQ)."""
        story = self._get_story(story_id)
        story.defects.append(defect)
        story.approved_commit_sha = None
        story.approved_by = None
        target = (
            StoryStatus.IN_DEVELOPMENT
            if defect.category.upper() == "CODE"
            else StoryStatus.READY
        )
        self.audit_events.append(
            DeliveryAuditEvent(
                event_type="story.defect_opened",
                project_id=self.project.project_id,
                story_id=story.story_id,
                actor=actor,
                details={
                    "defect_id": defect.defect_id,
                    "category": defect.category,
                    "evidence_id": defect.evidence_id,
                    "routed_to": target.value,
                },
            )
        )
        return self.transition(story_id=story_id, target=target, actor=actor)
