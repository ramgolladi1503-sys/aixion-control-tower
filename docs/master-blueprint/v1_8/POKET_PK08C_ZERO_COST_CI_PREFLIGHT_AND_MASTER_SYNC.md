# Poket PK-08C — zero-cost CI preflight and v1.8 master synchronization

## Mission and non-negotiable constraints
Stop repeating `BLOCKED_OWNER_BILLING_ACTION` as the only response. The GitHub Free account has exhausted its included Actions compute allowance, with $0 billable Actions spend on the inspected overview. The user does NOT authorize billing changes, payment methods, paid services, weakened CI checks, production changes, self-approval, or an unreviewed runner installation. Work only on the authorized Poket feature branch and disposable sandbox, preserving B04, `main`, `integ/b04-v4-remote`, DNS, global configs, GitHub App permissions, and `docs/build-scope.json`.

## Step 1 — ingest attached files and push them
The user will attach a ZIP named `POKET_V18_MASTER_SYNC_PACKAGE.zip` containing three actual v1.8 master files. Unzip to a temporary folder, verify filenames, nonzero content, and SHA-256, then add copies under `docs/master-blueprint/` without overwriting historical documents. Preserve append-only history and existing sections. Include the original ZIP manifest in evidence. If the ZIP is not accessible, report `BLOCKED_MISSING_ATTACHMENT` with the exact expected path and STOP asking for billing resolution. Do not claim synced until remote verification.

## Step 2 — zero-cost CI options audit (read-only, no installation yet)
Inspect the sandbox repo visibility, current workflow YAML, `runs-on`, required branch checks, GitHub Actions settings, workflow permissions, and whether an isolated self-hosted runner is technically feasible. Check Mac architecture/OS, Docker/VM support, available disk/RAM, user privileges, whether existing Poket services or secrets would be exposed, and whether runner credentials could reach production. Do not create runner registration tokens or change runner settings. Compare at least two approaches: (A) wait for included Actions quota reset and rerun on GitHub-hosted runner; (B) dedicated ephemeral self-hosted runner in a disposable isolated environment, restricted to sandbox repo, with separate user, minimal permissions, no production secrets, no shared working directories, no privileged Docker socket, and teardown/credential revocation plan. Note that self-hosted runners execute untrusted workflow code and that public-repo PRs increase risk. Do not assume that local tests or an arbitrary status check substitute for required GitHub CI.

## Step 3 — decision report, no authorization loop
Create `docs/master-blueprint/PK08C_ZERO_COST_CI_PREFLIGHT.md` and a redacted JSON evidence manifest. Recommend the safest $0 route based on observed facts. If self-hosted installation is necessary, produce a precise owner approval request with scope, security controls, and rollback; do NOT install until explicitly approved. If waiting for quota reset is safer, state the expected reset from live billing UI, not a guessed date. Do not repeat the existing payment warning without a materially new finding.

## Step 4 — push and verify
Commit and PUSH the three v1.8 master files, manifest, and PK08C preflight report to `feat/poket-delivery-slice-v1`. Verify `git status --porcelain` is clean and `git ls-remote origin refs/heads/feat/poket-delivery-slice-v1` equals local HEAD. Report exact new SHA and file inventory. If push is blocked, report the precise failure. No merge, release, or human approval simulation.

## Exit statuses
`PASS_MASTER_SYNC_AND_CI_PREFLIGHT` (documents synced and zero-cost options evaluated, CI not yet passed), `BLOCKED_MISSING_ATTACHMENT`, `BLOCKED_GIT_PUSH`, or `BLOCKED_SECURITY_APPROVAL`. PK-08 remains PARTIAL_BLOCKED until real provider-authored work and genuine required green CI on exact PR SHA plus SHA-bound human decision.
