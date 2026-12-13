# Start here · Aixion Control Tower

**One phone inbox for the moments a coding agent needs its owner.** Return one decision to the exact session that asked. Prove repeated interventions before adding shared project coordination. A work assignment never authorizes a protected operation.

## Resume safely

1. Check [PR #208](https://github.com/ramgolladi1503-sys/aixion-control-tower/pull/208). While it is open, fetch its latest head on docs/universal-remote. A checkout of main alone misses this plan. After merge follow the accepted successor on main. If closed unmerged, confirm the successor with Ram.
2. Read [AGENTS.md](AGENTS.md), [problem statement](PROBLEM_STATEMENT.md), [active gate](docs/build-scope.json), [build plan](docs/BUILD_PLAN.md), [architecture](docs/CONTROL_CORE.md) and [integration research](docs/INTEGRATION_RESEARCH.md). The manifest controls scope. The plan controls sequence. A checkpoint cannot authorize scope expansion.
3. Read the [B00 checkpoint and task queue](docs/handoffs/B00.md), latest evidence, active task PRs and their comments. Verify the PR head and the previous handoff SHA. Reconcile any mismatch before editing. From an existing clone these commands inspect the branch without switching your checkout.

```sh
git status --short --branch
git worktree list
git fetch origin refs/heads/docs/universal-remote
git rev-parse FETCH_HEAD
git show FETCH_HEAD:docs/build-scope.json
git show FETCH_HEAD:HANDOFF.md
```

## One protocol across Claude, Antigravity and Codex

- Claim a single task in the coordination PR before editing. Include task ID, agent, base SHA and paths. Check for overlapping claims again before writing. Comments are advisory. Resolve overlaps with the owners. Use separate worktrees and branches per task. Never force-push, reset another checkout or assume ownership of the integration branch.
- At each meaningful result, failed gate, interruption or handoff, commit permitted work and push the task branch to GitHub. Verify its remote SHA. Leave a new [checkpoint](docs/handoffs/CHECKPOINT.md) on the task PR and link it from the coordination PR. For read-only findings use a comment with the inspected SHA. Preserve failed runs. Redact private data, credentials and prompts.
- If publishing fails, say **local only** and preserve a patch. Do not claim another machine can resume unpublished work. The receiver must acknowledge the exact remote SHA and task before taking ownership.
- Use the trusted base checker procedure in the build plan. B00 implementation changes can only append eligible evidence. Propose changes to scope, thresholds or gate through separate owner-reviewed governance. Never modify the checker or manifest to pass your own work.
- Require independent reproduction and Ram's acceptance before moving gates. Do not merge, deploy, change authentication or signing, buy services or operate live TradeBot.

## Copy into any new coding agent

> Fetch the latest GitHub head of Aixion Control Tower PR #208. Read HANDOFF.md and follow its links. Report the verified SHA, current gate, task owner, permitted paths and next action. Claim one available task. Preserve prior evidence. Run the applicable checks, publish your branch and post a checkpoint with the exact next action. Do not promote the gate yourself.
