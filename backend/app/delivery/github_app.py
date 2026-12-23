from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


class GitHubAppError(Exception):
    """Fail-closed GitHub App integration error with HTTP status semantics."""

    def __init__(self, message: str, *, status_code: int = 403) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass
class GitHubRepoBinding:
    repository_full_name: str
    workspace_id: str
    project_id: str
    default_branch: str = "main"
    write_authorized: bool = False
    active: bool = True
    last_event_at: datetime | None = None
    last_commit_sha: str | None = None
    pr_refs: dict[int, dict[str, Any]] = field(default_factory=dict)
    check_runs: dict[str, dict[str, Any]] = field(default_factory=dict)


@dataclass
class GitHubAppInstallation:
    installation_id: int
    workspace_id: str
    account_login: str
    active: bool = True
    permissions: dict[str, str] = field(
        default_factory=lambda: {
            "metadata": "read",
            "contents": "read",
            "pull_requests": "read",
            "checks": "read",
            "actions": "read",
        }
    )
    repositories: dict[str, GitHubRepoBinding] = field(default_factory=dict)


@dataclass(frozen=True)
class GitHubWebhookResult:
    delivery_id: str
    event_type: str
    outcome: str  # PROCESSED | DUPLICATE_IGNORED | STALE_IGNORED
    repository_full_name: str | None = None
    details: dict[str, Any] = field(default_factory=dict)


def verify_webhook_signature(
    *,
    raw_body: bytes,
    signature_header: str | None,
    webhook_secret: str,
) -> bool:
    """Verify GitHub X-Hub-Signature-256 against exact raw request bytes."""
    if not webhook_secret or not signature_header:
        return False
    if not signature_header.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(
        webhook_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature_header.strip())


def _parse_event_time(payload: dict[str, Any]) -> datetime:
    for container in (payload, payload.get("pull_request") or {}, payload.get("check_run") or {}):
        raw = container.get("updated_at") or container.get("completed_at") or container.get("created_at")
        if isinstance(raw, str) and raw:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc)


class GitHubAppService:
    """Least-privilege GitHub App installation, webhook verification, and state sync."""

    def __init__(self, *, webhook_secret: str) -> None:
        if not webhook_secret:
            raise ValueError("webhook_secret is required (fail closed)")
        self._webhook_secret = webhook_secret
        self._installations: dict[int, GitHubAppInstallation] = {}
        self._processed_deliveries: set[str] = set()
        self.audit_log: list[dict[str, Any]] = []

    def register_installation(
        self,
        *,
        installation_id: int,
        workspace_id: str,
        account_login: str,
        project_repo_map: dict[str, str],
        write_authorized: bool = False,
    ) -> GitHubAppInstallation:
        """Bind a GitHub App installation to explicit repositories within one workspace."""
        repos: dict[str, GitHubRepoBinding] = {}
        for repo_full_name, project_id in project_repo_map.items():
            repos[repo_full_name] = GitHubRepoBinding(
                repository_full_name=repo_full_name,
                workspace_id=workspace_id,
                project_id=project_id,
                write_authorized=write_authorized,
                active=True,
            )
        inst = GitHubAppInstallation(
            installation_id=installation_id,
            workspace_id=workspace_id,
            account_login=account_login,
            active=True,
            repositories=repos,
        )
        self._installations[installation_id] = inst
        self.audit_log.append(
            {
                "event": "github_app.installation_registered",
                "installation_id": installation_id,
                "workspace_id": workspace_id,
                "repositories": sorted(repos.keys()),
                "write_authorized": write_authorized,
            }
        )
        return inst

    def authorize_write(
        self,
        *,
        installation_id: int,
        workspace_id: str,
        repository_full_name: str,
    ) -> GitHubRepoBinding:
        """Require active installation, workspace match, active repo, and explicit write flag."""
        inst = self._require_active_installation(installation_id, workspace_id)
        binding = inst.repositories.get(repository_full_name)
        if binding is None or not binding.active:
            raise GitHubAppError(
                f"Repository {repository_full_name} is not authorized or has been removed",
                status_code=403,
            )
        if not binding.write_authorized:
            raise GitHubAppError(
                f"Repository {repository_full_name} is read-only; explicit write authorization required",
                status_code=403,
            )
        return binding

    def _require_active_installation(
        self, installation_id: int, workspace_id: str | None = None
    ) -> GitHubAppInstallation:
        inst = self._installations.get(installation_id)
        if inst is None:
            raise GitHubAppError("Unknown GitHub App installation", status_code=403)
        if workspace_id is not None and inst.workspace_id != workspace_id:
            raise GitHubAppError("Cross-tenant GitHub App access denied", status_code=403)
        if not inst.active:
            raise GitHubAppError("GitHub App installation has been revoked/uninstalled", status_code=409)
        return inst

    def get_repo_binding(
        self,
        *,
        installation_id: int,
        workspace_id: str,
        repository_full_name: str,
    ) -> GitHubRepoBinding:
        inst = self._require_active_installation(installation_id, workspace_id)
        binding = inst.repositories.get(repository_full_name)
        if binding is None or not binding.active:
            raise GitHubAppError("Repository not found or removed from installation", status_code=403)
        return binding

    def process_webhook(
        self,
        *,
        raw_body: bytes,
        signature_header: str | None,
        delivery_id: str | None,
        event_type: str,
        expected_workspace_id: str | None = None,
    ) -> GitHubWebhookResult:
        """Verify raw signature, enforce idempotency, tenant binding, and event ordering."""
        if not verify_webhook_signature(
            raw_body=raw_body,
            signature_header=signature_header,
            webhook_secret=self._webhook_secret,
        ):
            raise GitHubAppError("Invalid webhook signature", status_code=401)
        if not delivery_id or not delivery_id.strip():
            raise GitHubAppError("Missing X-GitHub-Delivery header", status_code=400)
        delivery_id = delivery_id.strip()

        if delivery_id in self._processed_deliveries:
            return GitHubWebhookResult(
                delivery_id=delivery_id,
                event_type=event_type,
                outcome="DUPLICATE_IGNORED",
            )

        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise GitHubAppError("Malformed webhook JSON payload", status_code=400) from exc

        inst_obj = payload.get("installation") or {}
        inst_id = inst_obj.get("id")
        if not isinstance(inst_id, int):
            raise GitHubAppError("Missing installation.id in webhook payload", status_code=400)

        inst = self._installations.get(inst_id)
        if inst is None:
            raise GitHubAppError("Unknown GitHub App installation", status_code=403)
        if expected_workspace_id is not None and inst.workspace_id != expected_workspace_id:
            raise GitHubAppError("Cross-tenant webhook rejected", status_code=403)

        action = str(payload.get("action") or "")
        event_time = _parse_event_time(payload)

        if event_type == "installation" and action in {"deleted", "suspend"}:
            inst.active = False
            self._processed_deliveries.add(delivery_id)
            self.audit_log.append(
                {
                    "event": "github_app.installation_revoked",
                    "installation_id": inst_id,
                    "workspace_id": inst.workspace_id,
                    "action": action,
                    "delivery_id": delivery_id,
                }
            )
            return GitHubWebhookResult(
                delivery_id=delivery_id,
                event_type=event_type,
                outcome="PROCESSED",
                details={"action": action},
            )

        if not inst.active:
            raise GitHubAppError("Webhook rejected for revoked/uninstalled installation", status_code=409)

        if event_type == "installation_repositories" and action == "removed":
            removed = [r.get("full_name") for r in payload.get("repositories_removed") or []]
            for name in removed:
                if name in inst.repositories:
                    inst.repositories[name].active = False
            self._processed_deliveries.add(delivery_id)
            self.audit_log.append(
                {
                    "event": "github_app.repositories_removed",
                    "installation_id": inst_id,
                    "repositories": [r for r in removed if r],
                    "delivery_id": delivery_id,
                }
            )
            return GitHubWebhookResult(
                delivery_id=delivery_id,
                event_type=event_type,
                outcome="PROCESSED",
                details={"repositories_removed": [r for r in removed if r]},
            )

        repo_name = (payload.get("repository") or {}).get("full_name")
        if not repo_name or repo_name not in inst.repositories:
            raise GitHubAppError("Repository not bound to this installation", status_code=403)
        binding = inst.repositories[repo_name]
        if not binding.active:
            raise GitHubAppError("Repository has been removed from this installation", status_code=403)

        if event_type == "pull_request":
            pr = payload.get("pull_request") or {}
            number = pr.get("number")
            head_sha = (pr.get("head") or {}).get("sha")
            if isinstance(number, int):
                existing_pr = binding.pr_refs.get(number)
                if existing_pr and existing_pr.get("updated_at"):
                    prev_pr_time = datetime.fromisoformat(
                        str(existing_pr["updated_at"]).replace("Z", "+00:00")
                    )
                    if prev_pr_time.tzinfo is None:
                        prev_pr_time = prev_pr_time.replace(tzinfo=timezone.utc)
                    if event_time < prev_pr_time:
                        self._processed_deliveries.add(delivery_id)
                        return GitHubWebhookResult(
                            delivery_id=delivery_id,
                            event_type=event_type,
                            outcome="STALE_IGNORED",
                            repository_full_name=repo_name,
                        )
                binding.pr_refs[number] = {
                    "number": number,
                    "state": pr.get("state"),
                    "head_sha": head_sha,
                    "head_ref": (pr.get("head") or {}).get("ref"),
                    "merged": bool(pr.get("merged")),
                    "updated_at": event_time.isoformat(),
                }
            if isinstance(head_sha, str) and head_sha:
                binding.last_commit_sha = head_sha

        elif event_type == "check_run":
            cr = payload.get("check_run") or {}
            cr_id = cr.get("id")
            name = str(cr.get("name") or "check")
            head_sha = str(cr.get("head_sha") or "")
            new_status = str(cr.get("status") or "")
            check_key = f"{cr_id}:{head_sha}" if cr_id is not None else f"{name}:{head_sha}"
            existing_cr = binding.check_runs.get(check_key)
            if existing_cr and existing_cr.get("completed_at"):
                prev_cr_time = datetime.fromisoformat(
                    str(existing_cr["completed_at"]).replace("Z", "+00:00")
                )
                if prev_cr_time.tzinfo is None:
                    prev_cr_time = prev_cr_time.replace(tzinfo=timezone.utc)
                if event_time < prev_cr_time or (
                    event_time == prev_cr_time
                    and existing_cr.get("status") == "completed"
                    and new_status != "completed"
                ):
                    self._processed_deliveries.add(delivery_id)
                    return GitHubWebhookResult(
                        delivery_id=delivery_id,
                        event_type=event_type,
                        outcome="STALE_IGNORED",
                        repository_full_name=repo_name,
                    )
            binding.check_runs[check_key] = {
                "id": cr_id,
                "name": name,
                "status": new_status,
                "conclusion": cr.get("conclusion"),
                "head_sha": head_sha,
                "check_suite_id": (cr.get("check_suite") or {}).get("id"),
                "completed_at": event_time.isoformat(),
            }
            if head_sha:
                binding.last_commit_sha = head_sha

        elif event_type == "push":
            if binding.last_event_at is not None and event_time < binding.last_event_at:
                self._processed_deliveries.add(delivery_id)
                return GitHubWebhookResult(
                    delivery_id=delivery_id,
                    event_type=event_type,
                    outcome="STALE_IGNORED",
                    repository_full_name=repo_name,
                )
            binding.last_event_at = event_time
            after = payload.get("after")
            if isinstance(after, str) and after:
                binding.last_commit_sha = after

        self._processed_deliveries.add(delivery_id)
        self.audit_log.append(
            {
                "event": f"github_app.webhook.{event_type}",
                "installation_id": inst_id,
                "workspace_id": inst.workspace_id,
                "project_id": binding.project_id,
                "repository": repo_name,
                "delivery_id": delivery_id,
                "commit_sha": binding.last_commit_sha,
            }
        )
        return GitHubWebhookResult(
            delivery_id=delivery_id,
            event_type=event_type,
            outcome="PROCESSED",
            repository_full_name=repo_name,
            details={"commit_sha": binding.last_commit_sha},
        )
