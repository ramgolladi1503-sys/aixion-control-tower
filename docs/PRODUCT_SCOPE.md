# Product Scope — Aixion Control Tower

The [build plan](BUILD_PLAN.md) supersedes earlier priority and acceptance ordering. See [Control Core](CONTROL_CORE.md) for shared project coordination.

## Current direction

The [problem statement](../PROBLEM_STATEMENT.md) defines the primary experience. The [build plan](BUILD_PLAN.md) defines the MVP acceptance tests. The following capabilities describe additional project and worker workflows.

## Secondary workflows

### 1. Idea Capture

The mobile app must let the user quickly capture raw ideas using text or voice and attach those ideas to either a new project or an existing project.

Examples:

- Build a Job Application Agent that creates tailored resumes and recruiter messages from a job description.
- Improve Tradebot feed stability so stale market data never becomes executable.

### 2. Project Brain

Every project must maintain structured memory:

- project goals
- risk rules
- important files
- previous decisions
- test requirements
- forbidden actions
- active branches and pending work

### 3. Agent Work Orders

Ideas are not sent directly to file editing. They are converted into work orders containing:

- goal
- context
- files likely affected
- implementation steps
- risk level
- required tests
- rollback plan
- approval checkpoints

### 4. Risk-Based Approval

Every proposed action must be classified as LOW, MEDIUM, HIGH, CRITICAL, or BLOCKED before the user approves it.

### 5. Mobile Diff Review

Approvals must show clear diffs, affected files, test impact, risk explanation, and rollback guidance.

### 6. Test Gate

Approval is not the same as merge. The correct flow is approval, branch application, tests, audit, and then PR readiness.

### 7. Audit Trail

Every request, decision, test result, and patch application must be recorded.
