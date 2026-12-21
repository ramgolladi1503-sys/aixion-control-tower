# Poket Multi-Agent Agile Team Workflow

## 1. Logical Roles

| Role | Executor / Surface | Responsibility | Self-Certification Prohibited |
|---|---|---|---|
| **Product Owner** | Founder via Poket Android | Defines work order, reviews pending requests, approves or denies final gate | N/A (authority) |
| **Coordinator** | `scripts/agile_team_orchestrator.py` (SQLite durable state) | Enforces lifecycle transitions, persists work-order state, records audit events & artifact hashes, bridges to Control Tower API | Cannot bypass REVIEW, QA, or FOUNDER_APPROVAL |
| **Architect** | Scoped contract generator (Coordinator phase) | Produces Scope Contract (`allowed_paths`, `prohibited_paths`, acceptance criteria, contract SHA-256) | Cannot execute code changes |
| **Developer** | **Codex CLI** (`codex exec` in isolated branch `feat/task-priority`) | Implements the scoped feature inside the sandbox repository | Cannot review or certify its own diff |
| **Reviewer** | **Claude Code CLI** (`claude -p`, read-only diff review) | Independently reviews the actual `git diff` produced by Codex and emits structured JSON findings (`APPROVED` / `CHANGES_REQUESTED`) | Separate model/CLI process from Developer |
| **QA** | Deterministic **`pytest`** runner | Executes unit + API + negative validation tests, captures exit code, stdout/stderr, and SHA-256 hashes | Cannot modify source code to make tests pass |
| **Release Gate** | Founder via **Poket Android UI V2** (`ApprovalDetailScreen`) | Approves or denies the exact final action bound to `review_fingerprint` and work-order ID | Single-use decision; HTTP `409` on stale/changed state |

## 2. Enforced State Machine

Happy path:
```
CREATED → PLANNED → ASSIGNED → RUNNING → REVIEW → QA → FOUNDER_APPROVAL → COMPLETED
```

Exceptional terminal/pause states (allowed from active stages):
- `FAILED` — tool/process/test failure with recorded error
- `BLOCKED` — missing prerequisite or dependency
- `DENIED` — founder rejected at `FOUNDER_APPROVAL` (or reviewer blocked after max retries)
- `CANCELLED` — explicit cancellation

Remediation loop:
- `REVIEW → ASSIGNED` (when Claude Code returns `CHANGES_REQUESTED`)
- `QA → ASSIGNED` (when `pytest` exits non-zero)

No transition may skip `REVIEW`, `QA`, or `FOUNDER_APPROVAL`. All transitions are persisted atomically in SQLite with UTC timestamp, actor, correlation ID, and evidence SHA-256.

## 3. Work-Order Record Schema

Every work order persists:
- `work_order_id`, `project_id`, `title`, `description`
- `assigned_role`, `assigned_agent`
- `scope_contract` (JSON) + `scope_contract_sha256`
- `repository_path`, `branch_name`
- `allowed_actions`, `prohibited_actions`, `dependencies`
- `lifecycle_state`
- `approval_refs` (Control Tower `approval_id`, `correlation_id`, `decision`)
- `evidence_refs` (commit SHA, diff SHA-256, review JSON path/hash, QA log path/hash)
- `retry_count`, `max_retries`, `last_error`, `created_at`, `updated_at`
- `transitions` table (append-only audit log of every state change)

## 4. Security & Governance Boundaries

- Work orders never authorize automatic merge to `main`/`master`, deployment, credential mutation, or destructive operations.
- Control Tower approvals remain authoritative: exact `approval_id`, `review_fingerprint`, expiry, and single-use consumption are enforced server-side.
- Coordinator restart recovery reads directly from the durable SQLite database; no in-memory state is treated as authoritative.
