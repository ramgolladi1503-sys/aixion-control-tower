from __future__ import annotations

import hashlib
import hmac
import json

import pytest

from app.delivery import (
    AgentRole,
    ArchitectureDecision,
    Defect,
    DeliveryAuthError,
    DeliveryConflictError,
    EvidenceRef,
    GitHubAppError,
    GitHubAppService,
    ObjectiveVersion,
    ProjectAuthorityRecord,
    RequirementVersion,
    Story,
    StoryLifecycleEngine,
    StoryStatus,
    build_context_packet,
    detect_impacted_stories,
)

WEBHOOK_SECRET = "whsec_test_secret_2026_poket"


def _sign(body: bytes, secret: str = WEBHOOK_SECRET) -> str:
    return "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def _make_project() -> ProjectAuthorityRecord:
    proj = ProjectAuthorityRecord(
        project_id="proj_poket_demo",
        workspace_id="ws_a",
        repository_full_name="aixionlab/poket-sandbox",
    )
    proj.objectives["obj_1"] = ObjectiveVersion(
        objective_id="obj_1",
        version=1,
        statement="Deliver safe single-provider story lifecycle with human gate.",
    )
    proj.requirements["req_1"] = RequirementVersion(
        requirement_id="req_1",
        version=1,
        text="Never expose secrets like ghp_abcdefghijklmnopqrstuvwxyz123456 in packets.",
        objective_id="obj_1",
    )
    proj.adrs["adr_1"] = ArchitectureDecision(
        adr_id="adr_1",
        version=1,
        title="Backend is sole approval authority",
        constraint="DONE is not RELEASED; human approval binds exact commit SHA.",
    )
    proj.stories["story_1"] = Story(
        story_id="story_1",
        project_id="proj_poket_demo",
        title="Add safe health check header",
        objective_id="obj_1",
        objective_version=1,
        requirement_ids=["req_1"],
        adr_ids=["adr_1"],
        acceptance_criteria=["Returns HTTP 200", "Includes X-Poket-Service header"],
    )
    return proj


def test_github_app_webhook_security_idempotency_and_revocation():
    svc = GitHubAppService(webhook_secret=WEBHOOK_SECRET)
    svc.register_installation(
        installation_id=101,
        workspace_id="ws_a",
        account_login="aixionlab",
        project_repo_map={"aixionlab/poket-sandbox": "proj_poket_demo"},
        write_authorized=False,
    )

    # Read-only default blocks writes
    with pytest.raises(GitHubAppError) as exc:
        svc.authorize_write(
            installation_id=101,
            workspace_id="ws_a",
            repository_full_name="aixionlab/poket-sandbox",
        )
    assert exc.value.status_code == 403

    # Cross-tenant access blocked
    with pytest.raises(GitHubAppError) as exc:
        svc.get_repo_binding(
            installation_id=101,
            workspace_id="ws_other",
            repository_full_name="aixionlab/poket-sandbox",
        )
    assert exc.value.status_code == 403

    # Invalid signature rejected (401)
    pr_body = json.dumps(
        {
            "action": "opened",
            "installation": {"id": 101},
            "repository": {"full_name": "aixionlab/poket-sandbox"},
            "pull_request": {
                "number": 7,
                "state": "open",
                "merged": False,
                "updated_at": "2026-12-23T05:00:00Z",
                "head": {"sha": "sha_new_002", "ref": "feat/story-1"},
            },
        }
    ).encode("utf-8")
    with pytest.raises(GitHubAppError) as exc:
        svc.process_webhook(
            raw_body=pr_body,
            signature_header="sha256=bad",
            delivery_id="deliv-1",
            event_type="pull_request",
        )
    assert exc.value.status_code == 401

    # Valid webhook processed
    r1 = svc.process_webhook(
        raw_body=pr_body,
        signature_header=_sign(pr_body),
        delivery_id="deliv-1",
        event_type="pull_request",
        expected_workspace_id="ws_a",
    )
    assert r1.outcome == "PROCESSED"
    binding = svc.get_repo_binding(
        installation_id=101,
        workspace_id="ws_a",
        repository_full_name="aixionlab/poket-sandbox",
    )
    assert binding.last_commit_sha == "sha_new_002"
    assert binding.pr_refs[7]["head_sha"] == "sha_new_002"

    # Replayed delivery ignored (idempotent)
    r2 = svc.process_webhook(
        raw_body=pr_body,
        signature_header=_sign(pr_body),
        delivery_id="deliv-1",
        event_type="pull_request",
    )
    assert r2.outcome == "DUPLICATE_IGNORED"

    # Out-of-order older event ignored without regressing commit SHA
    older_body = json.dumps(
        {
            "action": "synchronize",
            "installation": {"id": 101},
            "repository": {"full_name": "aixionlab/poket-sandbox"},
            "pull_request": {
                "number": 7,
                "state": "open",
                "updated_at": "2026-12-23T04:55:00Z",
                "head": {"sha": "sha_old_001", "ref": "feat/story-1"},
            },
        }
    ).encode("utf-8")
    r3 = svc.process_webhook(
        raw_body=older_body,
        signature_header=_sign(older_body),
        delivery_id="deliv-2",
        event_type="pull_request",
    )
    assert r3.outcome == "STALE_IGNORED"
    assert binding.last_commit_sha == "sha_new_002"

    # Removed repository fails closed (403)
    remove_body = json.dumps(
        {
            "action": "removed",
            "installation": {"id": 101},
            "repositories_removed": [{"full_name": "aixionlab/poket-sandbox"}],
        }
    ).encode("utf-8")
    svc.process_webhook(
        raw_body=remove_body,
        signature_header=_sign(remove_body),
        delivery_id="deliv-3",
        event_type="installation_repositories",
    )
    with pytest.raises(GitHubAppError) as exc:
        svc.get_repo_binding(
            installation_id=101,
            workspace_id="ws_a",
            repository_full_name="aixionlab/poket-sandbox",
        )
    assert exc.value.status_code == 403

    # Uninstalled/revoked installation fails closed (409)
    del_body = json.dumps({"action": "deleted", "installation": {"id": 101}}).encode("utf-8")
    svc.process_webhook(
        raw_body=del_body,
        signature_header=_sign(del_body),
        delivery_id="deliv-4",
        event_type="installation",
    )
    with pytest.raises(GitHubAppError) as exc:
        svc.process_webhook(
            raw_body=pr_body,
            signature_header=_sign(pr_body),
            delivery_id="deliv-5",
            event_type="pull_request",
        )
    assert exc.value.status_code == 409


def test_context_packet_determinism_redaction_and_change_impact():
    proj = _make_project()
    story = proj.stories["story_1"]

    p1 = build_context_packet(
        project=proj,
        story=story,
        role=AgentRole.IMPLEMENTER,
        provider="CODEX",
        allowed_tools=["read_file", "edit_file"],
        deliverables=["PR"],
        evidence_expectations=["CI_CHECK", "QA_REPORT"],
    )
    p2 = build_context_packet(
        project=proj,
        story=story,
        role=AgentRole.IMPLEMENTER,
        provider="CODEX",
        allowed_tools=["edit_file", "read_file"],
        deliverables=["PR"],
        evidence_expectations=["CI_CHECK", "QA_REPORT"],
    )
    assert p1.packet_hash == p2.packet_hash
    assert "ghp_" not in json.dumps(p1.to_dict())
    assert "[REDACTED_SECRET]" in json.dumps(p1.to_dict())

    # Objective change marks affected story for revalidation
    impacted = detect_impacted_stories(project=proj, changed_objective_id="obj_1")
    assert impacted == ["story_1"]
    assert story.revalidation_required is True


def test_story_lifecycle_single_provider_defect_loop_and_sha_invalidation():
    proj = _make_project()
    story = proj.stories["story_1"]
    engine = StoryLifecycleEngine(proj)

    packet = build_context_packet(
        project=proj,
        story=story,
        role=AgentRole.IMPLEMENTER,
        provider="CODEX",
        allowed_tools=["edit_file"],
        deliverables=["PR"],
        evidence_expectations=["CI_CHECK", "QA_REPORT"],
    )

    engine.transition(story_id="story_1", target=StoryStatus.READY, actor="founder")
    engine.transition(
        story_id="story_1",
        target=StoryStatus.ASSIGNED,
        actor="founder",
        owner_user_id="founder_1",
        provider="CODEX",
        role=AgentRole.IMPLEMENTER,
        packet_hash=packet.packet_hash,
    )
    engine.transition(story_id="story_1", target=StoryStatus.IN_DEVELOPMENT, actor="codex")
    engine.transition(
        story_id="story_1",
        target=StoryStatus.CODE_REVIEW_CI,
        actor="codex",
        branch_name="feat/story-1",
        pr_number=42,
        commit_sha="sha_v1",
    )

    # Duplicate transition blocked
    with pytest.raises(DeliveryConflictError):
        engine.transition(story_id="story_1", target=StoryStatus.CODE_REVIEW_CI, actor="codex")

    # CI fails -> defect routes back to IN_DEVELOPMENT preserving failure evidence
    engine.record_evidence(
        story_id="story_1",
        actor="github-actions",
        evidence=EvidenceRef(
            evidence_id="ev_ci_fail",
            kind="CI_CHECK",
            commit_sha="sha_v1",
            passed=False,
            summary="Header missing on /health",
        ),
    )
    with pytest.raises(DeliveryConflictError):
        engine.transition(story_id="story_1", target=StoryStatus.QA, actor="codex")

    engine.open_defect_and_rework(
        story_id="story_1",
        actor="claude-qa",
        defect=Defect(
            defect_id="def_1",
            story_id="story_1",
            category="CODE",
            summary="Missing X-Poket-Service header",
            commit_sha="sha_v1",
            evidence_id="ev_ci_fail",
        ),
    )
    assert story.status == StoryStatus.IN_DEVELOPMENT.value

    # Revised commit sha_v2 passes CI and self-verification QA (explicitly labeled)
    engine.transition(
        story_id="story_1",
        target=StoryStatus.CODE_REVIEW_CI,
        actor="codex",
        commit_sha="sha_v2",
    )
    engine.record_evidence(
        story_id="story_1",
        actor="github-actions",
        evidence=EvidenceRef(
            evidence_id="ev_ci_pass",
            kind="CI_CHECK",
            commit_sha="sha_v2",
            passed=True,
            summary="All checks green",
        ),
    )
    engine.transition(story_id="story_1", target=StoryStatus.QA, actor="codex")
    engine.record_evidence(
        story_id="story_1",
        actor="codex",
        evidence=EvidenceRef(
            evidence_id="ev_qa_self",
            kind="QA_REPORT",
            commit_sha="sha_v2",
            passed=True,
            summary="Single-provider self-verification passed",
            self_verification=True,
        ),
    )
    engine.transition(story_id="story_1", target=StoryStatus.UAT, actor="codex")

    # Agent cannot self-approve DONE
    with pytest.raises(DeliveryAuthError):
        engine.transition(
            story_id="story_1",
            target=StoryStatus.DONE,
            actor="codex",
            actor_is_human=False,
            expected_commit_sha="sha_v2",
        )

    # Stale SHA human approval rejected
    with pytest.raises(DeliveryConflictError):
        engine.transition(
            story_id="story_1",
            target=StoryStatus.DONE,
            actor="founder",
            actor_is_human=True,
            expected_commit_sha="sha_v1",
        )

    # Exact SHA human approval transitions to DONE, explicitly NOT RELEASED
    engine.transition(
        story_id="story_1",
        target=StoryStatus.DONE,
        actor="founder",
        actor_is_human=True,
        expected_commit_sha="sha_v2",
    )
    assert story.status == StoryStatus.DONE.value
    assert story.approved_commit_sha == "sha_v2"
    assert story.released is False
