from __future__ import annotations

import json
import secrets
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status

from .github_app import _parse_event_time, verify_webhook_signature
from .persistence import SQLiteDeliveryRepository

MAX_WEBHOOK_BYTES = 1_048_576  # 1 MiB hard cap
ALLOWED_WEBHOOK_EVENTS = frozenset(
    {
        "installation",
        "installation_repositories",
        "pull_request",
        "check_run",
        "push",
    }
)


def build_github_webhook_router(
    *,
    repository: SQLiteDeliveryRepository,
    webhook_secret: str,
    enabled: bool = False,
    expected_workspace_id: str | None = None,
) -> APIRouter:
    """Create a feature-flagged POST /webhooks/github router (disabled by default)."""
    router = APIRouter(prefix="/webhooks", tags=["github-webhooks"])

    @router.post("/github")
    async def receive_github_webhook(request: Request) -> dict[str, Any]:
        if not enabled:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="GitHub webhook ingress is disabled",
            )

        raw_body = await request.body()
        if len(raw_body) > MAX_WEBHOOK_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="Webhook payload exceeds maximum allowed size",
            )

        event_type = (request.headers.get("X-GitHub-Event") or "").strip()
        if event_type not in ALLOWED_WEBHOOK_EVENTS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported webhook event type",
            )

        signature = request.headers.get("X-Hub-Signature-256")
        if not verify_webhook_signature(
            raw_body=raw_body,
            signature_header=signature,
            webhook_secret=webhook_secret,
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid webhook signature",
            )

        delivery_id = (request.headers.get("X-GitHub-Delivery") or "").strip()
        if not delivery_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing X-GitHub-Delivery header",
            )

        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Malformed JSON webhook payload",
            ) from exc

        inst_obj = payload.get("installation") or {}
        inst_id = inst_obj.get("id")
        if not isinstance(inst_id, int):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing installation.id",
            )

        inst = repository.get_installation(inst_id)
        if inst is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unknown GitHub App installation",
            )
        if expected_workspace_id is not None and inst["workspace_id"] != expected_workspace_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cross-tenant webhook rejected",
            )

        action = str(payload.get("action") or "")
        event_time = _parse_event_time(payload)

        # Atomic idempotency claim prevents concurrent duplicate execution
        inserted = repository.record_delivery_if_new(
            delivery_id=delivery_id,
            installation_id=inst_id,
            event_type=event_type,
            outcome="PROCESSING",
        )
        if not inserted:
            return {
                "delivery_id": delivery_id,
                "event_type": event_type,
                "outcome": "DUPLICATE_IGNORED",
            }

        if event_type == "installation" and action in {"deleted", "suspend"}:
            repository.set_installation_active(inst_id, False)
            repository.append_event(
                event_id=f"ev_{secrets.token_hex(6)}",
                project_id=inst["workspace_id"],
                story_id=None,
                event_type="github_app.installation_revoked",
                actor="github-webhook",
                details={"installation_id": inst_id, "action": action, "delivery_id": delivery_id},
            )
            return {
                "delivery_id": delivery_id,
                "event_type": event_type,
                "outcome": "PROCESSED",
                "action": action,
            }

        if not inst["active"]:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Installation has been revoked or uninstalled",
            )

        if event_type == "installation_repositories" and action == "removed":
            removed = [
                r.get("full_name")
                for r in payload.get("repositories_removed") or []
                if isinstance(r, dict) and r.get("full_name")
            ]
            for full_name in removed:
                repository.set_repo_active(inst_id, full_name, False)
            repository.append_event(
                event_id=f"ev_{secrets.token_hex(6)}",
                project_id=inst["workspace_id"],
                story_id=None,
                event_type="github_app.repositories_removed",
                actor="github-webhook",
                details={"installation_id": inst_id, "repositories_removed": removed},
            )
            return {
                "delivery_id": delivery_id,
                "event_type": event_type,
                "outcome": "PROCESSED",
                "repositories_removed": removed,
            }

        repo_name = (payload.get("repository") or {}).get("full_name")
        if not repo_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing repository.full_name",
            )
        binding = repository.get_repo(inst_id, repo_name)
        if binding is None or not binding["active"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Repository is not authorized or has been removed",
            )

        pr_refs = dict(binding["pr_refs"])
        check_runs = dict(binding["check_runs"])
        last_commit_sha = binding["last_commit_sha"]
        repo_last_event_at = binding["last_event_at"]

        if event_type == "pull_request":
            pr = payload.get("pull_request") or {}
            num = pr.get("number")
            head_sha = (pr.get("head") or {}).get("sha")
            if isinstance(num, int):
                existing_pr = pr_refs.get(str(num))
                if isinstance(existing_pr, dict) and existing_pr.get("updated_at"):
                    prev_pr_time = datetime.fromisoformat(
                        str(existing_pr["updated_at"]).replace("Z", "+00:00")
                    )
                    if prev_pr_time.tzinfo is None:
                        prev_pr_time = prev_pr_time.replace(tzinfo=timezone.utc)
                    if event_time < prev_pr_time:
                        return {
                            "delivery_id": delivery_id,
                            "event_type": event_type,
                            "outcome": "STALE_IGNORED",
                            "repository": repo_name,
                        }
                pr_refs[str(num)] = {
                    "number": num,
                    "state": pr.get("state"),
                    "head_sha": head_sha,
                    "merged": bool(pr.get("merged")),
                    "updated_at": event_time.isoformat(),
                }
            if isinstance(head_sha, str) and head_sha:
                last_commit_sha = head_sha
        elif event_type == "check_run":
            cr = payload.get("check_run") or {}
            cr_id = cr.get("id")
            name = str(cr.get("name") or "check")
            head_sha = str(cr.get("head_sha") or "")
            new_status = str(cr.get("status") or "")
            check_key = f"{cr_id}:{head_sha}" if cr_id is not None else f"{name}:{head_sha}"
            existing_cr = check_runs.get(check_key)
            if isinstance(existing_cr, dict) and existing_cr.get("completed_at"):
                prev_cr_time = datetime.fromisoformat(
                    str(existing_cr["completed_at"]).replace("Z", "+00:00")
                )
                if prev_cr_time.tzinfo is None:
                    prev_cr_time = prev_cr_time.replace(tzinfo=timezone.utc)
                prev_status = str(existing_cr.get("status") or "")
                # Ignore strictly older check_run updates or regressions from completed -> in_progress
                if event_time < prev_cr_time or (
                    event_time == prev_cr_time
                    and prev_status == "completed"
                    and new_status != "completed"
                ):
                    return {
                        "delivery_id": delivery_id,
                        "event_type": event_type,
                        "outcome": "STALE_IGNORED",
                        "repository": repo_name,
                    }
            check_runs[check_key] = {
                "id": cr_id,
                "name": name,
                "status": new_status,
                "conclusion": cr.get("conclusion"),
                "head_sha": head_sha,
                "check_suite_id": (cr.get("check_suite") or {}).get("id"),
                "completed_at": event_time.isoformat(),
            }
            if head_sha:
                last_commit_sha = head_sha
        elif event_type == "push":
            if repo_last_event_at:
                prev_push_time = datetime.fromisoformat(repo_last_event_at.replace("Z", "+00:00"))
                if prev_push_time.tzinfo is None:
                    prev_push_time = prev_push_time.replace(tzinfo=timezone.utc)
                if event_time < prev_push_time:
                    return {
                        "delivery_id": delivery_id,
                        "event_type": event_type,
                        "outcome": "STALE_IGNORED",
                        "repository": repo_name,
                    }
            repo_last_event_at = event_time.isoformat()
            after = payload.get("after")
            if isinstance(after, str) and after:
                last_commit_sha = after

        repository.update_repo_state(
            installation_id=inst_id,
            repository_full_name=repo_name,
            last_event_at=repo_last_event_at or event_time.isoformat(),
            last_commit_sha=last_commit_sha,
            pr_refs=pr_refs,
            check_runs=check_runs,
        )
        repository.append_event(
            event_id=f"ev_{secrets.token_hex(6)}",
            project_id=binding["project_id"],
            story_id=None,
            event_type=f"github_app.webhook.{event_type}",
            actor="github-webhook",
            details={
                "delivery_id": delivery_id,
                "repository": repo_name,
                "commit_sha": last_commit_sha,
            },
        )
        return {
            "delivery_id": delivery_id,
            "event_type": event_type,
            "outcome": "PROCESSED",
            "repository": repo_name,
            "commit_sha": last_commit_sha,
        }

    return router
