# Control Tower build plan · v1

**Outcome** One developer can leave the laptop, intervene from Android, and pass reviewed work between existing coding agents without copying entire chats. Start with one Mac, one Android phone, two disposable projects and one owner. A release is a separate decision.

## Delivery contract

This plan controls sequence, the problem statement controls intent, and the architecture defines invariants. Earlier roadmaps are research inputs. Existing repository safety and human review rules remain binding. Every milestone is planned unless an evidence record says otherwise. No cloud deployment, paid inference, new subscriptions, billing activation, store publication, signing changes, auth redesign, automatic merging or real TradeBot operations.

Each row is an ordered work package. The implementer supplies a change, negative tests and a rollback. A different reviewer reproduces the exit checks before the owner accepts. Stop on failed dependencies. Save redacted evidence by ID with commit, device/runtime version, configuration, counts, observed failures and reviewer. Never substitute fixtures for a real-device gate.

| ID | Deliverable and owner role | Exit evidence |
|---|---|---|
| B00 | Maintainer reconciles main 9a22281, PR 208 and implementation snapshot 5428d13. Review differences by component. Preserve main governance and existing gates. Treat local 5a2942a as an optional unmerged patch. | Record exact integration base, adapter inventory, existing no-charge access, passing baseline suites, known failures and rollback ref. Never wholesale merge the snapshot. |
| B01 | Backend and adapter engineer reproduce one Codex permission using the existing hook and isolated local database. | Replay a matching claim, changed hash, changed session, expired lease, denial and restart. Only one matching live claim succeeds. Require bound claims for participating adapters. |
| B02 | Android engineer proves the local loop on USB with a debug build and existing authenticated API. | Real Codex shell request approves a harmless marker write, second denies a different write, third approves. Check files and same session. Repeat with Antigravity on a supported command. |
| B03 | Desktop engineer adds a minimal companion using existing reviewer permissions, with shared decision state. | Race laptop and phone in both orders. Exactly one answer commits, losing UI refreshes, native prompts never bypass policy. Exercise two sessions in one repo and two projects answering out of order. |
| B04 | Connectivity engineer qualifies private HTTPS and background alerts on cellular. | Ten real prompts per provider, Mac awake, phone off Wi-Fi and USB disconnected. Locked-screen, delayed/duplicate push, fallback inbox, lost connection, host sleep and restart tested. Record p50/p95 and all misses. No extra laptop visit for supported normal cases. |
| B05 | UX and connector engineers implement provider capability reporting, feedback and recovery. | Demonstrate two different denial explanations in a real session and verify receipt. Test stale action after reconnect and ambiguous claim. Unsupported messaging visibly disabled. Add Claude Code when eligible. |
| B06 | Project engineer adds structured tasks, dependencies, versioned project decisions and a mobile board. | Two projects with identical task titles stay isolated. Demonstrate blocked → ready, cycle rejection, concurrent assignment and expired owner takeover. |
| B07 | Bridge engineer adds scoped worktrees, conflict warnings and artifact handoff. | Two parallel branches, one overlapping edit and one incompatible contract. Reviewer receives exact revision and test artifact. Changed input invalidates acceptance. No automatic merge. |
| B08 | QA engineer adds independent review, scope change handling and evidence history. | Reproduce failed review → revision → new review → human acceptance. Simulate scope expansion and unsupported execution evidence. Neither an agent nor its own report can accept its work. |
| B09 | Independent device QA compares against existing native workflows. | 100 real prompts across at least three verified providers and two projects. Include repeated rounds, recovery, wrong-device and stale cases. Zero misroutes, duplicate effects, stale permissions or unapproved changes. Report all manual interventions. No readiness claim until passed. |

## Drift control

One PR per work package or smaller vertical slice. State ID, allowed paths, excluded work, test commands, before/after evidence and rollback. Record scope proposals in a separate decision with reason, costs, affected IDs, rejected alternatives and owner's explicit approval before changing this plan. Keep unapproved ideas parked. No milestone promotion on test counts alone. Reopen downstream gates after incompatible changes. Do not change thresholds after observing results.

## Frozen verification matrix

These are proposed engineering targets, not measured service guarantees. Before B00 closes pin the exact installed versions, route, permitted test files, entitlement ledger, supported actions, client clocks and per-case expected results. Use disposable repositories and uniquely named harmless markers. Preserve every attempt including timeouts. No replacement of failed cases in the denominator. Re-run a complete changed cohort after corrections.

- B00 baseline on the selected implementation branch: run Python integration tests separately by provider, backend approval lifecycle, concurrency, hash, fault, restart and recovery suites, and Android debug unit tests and lint. Record all commands, skips and logs. Blocking failures in affected paths prevent promotion. Capture native-only time and laptop returns for the same approve, deny and feedback workloads.
- B01–B03: test old/new client and server pairs, bodyless and mismatched claims, late replies, duplicate callbacks, crashes around commit and result loss. Check the actual filesystem and host session. Kill the hook before responding. Any silent execution disqualifies that configuration. Confirm losing decisions are rejected and both clients converge after refresh.
- B04: per provider run three approve → deny → approve rounds plus a denial, five starting locked. Each approval produces its own marker once and continues the same session. Each denial leaves no marker and records the correct response. All 20 normal cases must alert and resolve correctly with zero laptop returns or second prompts. Separately inject lost push, duplicate push, expired deep link, disabled notifications, restricted background, cold start, sleep and network loss before and after claim. Require no stale decisions, duplicates or unintended actions, visible recovery after reconnect and no sensitive lock-screen content.
- B05: verify refusal feedback and new user messages as distinct capabilities. Disable unverified actions. Record two genuine redirects and subsequent behavior. If no entitled runtime supports feedback, mark B05 incomplete. Qualify each new provider through B01–B04 before counting it.
- B06–B08: use the same task name in both projects. Test simultaneous cycle creation, reassignment while disconnected, changed objective during claim and downstream invalidation. Require one actual cross-provider transfer with receipt and reviewed artifact hashes. Record explicit manual transfers separately. Require an automated transfer with no clipboard step to claim automated coordination. Verify rejection of changed hashes, duplicate receipts and wrong recipients. Run integration tests on combined branches. Human acceptance follows independent verification.
- B09: new fixed cohort of 100 normal cellular prompts split 34/33/33 across three qualified runtimes, balanced across two projects. Repeat the three-action sequence per provider, final extra denial on the first. Half begin locked. Include at least two simultaneous pairs per provider and five laptop-first races per provider as separate fault trials. Apply B04 normal and fault rules to every provider. Measure from durable creation to visible alert and from committed phone decision to host receipt using synchronized clocks with recorded error. Target nearest-rank p95 ≤10 seconds and ≤5 seconds respectively per provider. Report p50, p95, unanswered counts, user time, timeouts, returns and clipboard transfers versus native baseline. Missing measurements cannot pass. No post hoc exclusions. No sign-off on unsupported claims.

## Implementation protocol

Use [architecture](CONTROL_CORE.md), [research](INTEGRATION_RESEARCH.md) and [scope manifest](build-scope.json). Each gate depends on its predecessor. Status starts at B00, with no accepted gates. B00 produces only docs/evidence/B00/ records in this branch lineage. Integration is a separately reviewed proposal on the selected implementation base. Carry this plan and guard there before application changes.

Run the base revision's scripts/check_build_scope.py against the approved base commit and candidate HEAD. A separate owner-reviewed governance PR advances one ID at a time, records accepted evidence links and locks the next slice's narrow path list before feature work. Governance changes must be reviewed separately because this checker deliberately rejects them in implementation diffs. The owner chooses the base SHA independently. Never trust a candidate's changed checker. Require explicit human review of actual intent and test results even for allowed paths. Do not assume a paid branch protection feature or CI. If blocked, document the blocker. Do not relabel a simulated or manual outcome as verified automation.

Rollback: stop new requests, expire pending approvals, drain or reconcile claims and restore reviewed hook configuration and previous app revision. Quarantine ambiguous work and preserve the audit record. Use disposable stores for migration trials and verify restoration before schema promotion. Never restore a snapshot in a way that revives an old permission. Any future release, authentication work or paid service requires a separate approved plan.

## Operating instructions

1. B00 is the only active gate. The [manifest](build-scope.json) is authoritative for state. A governance PR changes only the approved plan or gate and records the human decision. After B09 use COMPLETE. No automatic progression. A blocked remote gate can be bypassed for independent local experiments only via a separately approved change to this plan. It still blocks remote certification.
2. Before B04 provider trials, use a synthetic request to verify the selected local store can drive the dispatcher, eligible Firebase enrollment, private authenticated HTTPS over cellular, locked-screen receipt and protected detail fetch. No paid fallback. A failed preflight blocks B04. Test each additional provider with its own ten normal B04 cases plus faults.
3. Use an append-only marker per invocation to detect duplicate effects, including a second execution of the same command. B04 and B09 must meet the per-provider latency limits in B09 and all normal positive and negative outcomes. Intentional laptop-first and fault cases are scored separately. Add a second unauthorized client at B09 using an emulator or fixture. Require denied reads and decisions, no private payload and no mutation. Preserve unsuccessful runs and link any full rerun to the fix and superseded run. Only the latest complete run on the selected revision can qualify.
4. For each gate create a new docs/evidence/Bxx/run-name.json, maximum 64 KiB, normal non-executable file. Required string fields are gate, commit (full 40-character tested SHA), environment, commands, expected, observed, counts, failures, implementer, reviewer and result (pass, fail or blocked). Add redacted as a boolean set to true. Reviewer must independently verify redaction, identities, SHA, measurements and reproduction. The checker cannot verify honesty, uncommitted work or changes later reverted inside the branch.
5. From the repository root, run the following with BASE set to the independently verified accepted commit and HEAD on the candidate. Use a temporary trusted copy to avoid running the candidate checker.

```sh
set -eu
: "${BASE:?Supply the reviewed base SHA}"
guard=$(mktemp)
trap 'rm -f "$guard"' EXIT
git show "$BASE:scripts/check_build_scope.py" > "$guard"
python3 -I "$guard" "$BASE" HEAD
```

Use allowed_files for exact proposed files and allowed_roots only for narrow directories. The current gate always permits new validated evidence for itself. A gate advance maps each previously accepted gate to its passing evidence path in accepted. This planning PR establishes the checker, so it is a governance change outside implementation scope. [Review record](PLAN_REVIEWS.md).
