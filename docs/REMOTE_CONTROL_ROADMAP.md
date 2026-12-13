# Remote control research and delivery plan

The [build plan](BUILD_PLAN.md) supersedes earlier priority and acceptance ordering. See [Control Core](CONTROL_CORE.md) for shared project coordination.

13 December 2026 · [Product problem](../PROBLEM_STATEMENT.md) · Proposed gates, no release certification

## Start with the waiting session

A model name identifies neither the runtime nor the intervention API. Integrate the program that owns the prompt. A hook can sometimes answer before the native dialog even exists. The first experiment must establish whether both devices can safely answer the same request.

The default branch at 9a22281 describes worker workflows. The newer [implementation snapshot](https://github.com/ramgolladi1503-sys/aixion-control-tower/tree/5428d13d7e39ed8712dadde87a8fbb9c35a3be6c) contains integrations/codex, integrations/antigravity and Android ControlTowerMessagingService. Reuse those after review. The two example hook configurations set timeout to 960 seconds. That configuration alone proves neither an effective wait time nor native session support. An hours-long task can contain many shorter intervention windows.

## Provider research

| Order | Runtime and source | Capability to test | Boundary |
|---|---|---|---|
| 1 | [Codex hooks](https://developers.openai.com/codex/hooks/) | PermissionRequest returns allow or deny for supported prompts. Test a shell request and a file change separately. | An allow can suppress the native prompt. Verify actual tool coverage and hook trust on each installed CLI and desktop version. |
| 2 | [Antigravity hooks](https://antigravity.google/docs/hooks/) | Existing PreToolUse integration covers selected operations. Verify a file write and command. | allow delegates to policy. auto_approve can satisfy a default prompt while explicit user rules still apply. Never equate seeing a tool call with a native permission request. |
| 3 | [Claude Code hooks](https://code.claude.com/docs/en/hooks) | Test PermissionRequest in interactive mode. Return deny with message for a corrected approach. | A denial explanation is distinct from a new user turn. Compare against [Remote Control](https://code.claude.com/docs/en/remote-control). |
| 4 | [Gemini CLI](https://geminicli.com/docs/hooks/reference/) | BeforeTool can deny and give a reason. Test whether a second native prompt remains after allowing. | Label as a pre-tool gate until an actual phone-only round trip works. Verify timeout and callback failure behavior. |
| Separate | [Codex App Server](https://developers.openai.com/codex/app-server/) | For client-managed sessions evaluate requestApproval and turn/steer with thread and turn correlation. | Do not assume attachment to arbitrary desktop sessions or steering while a permission request is pending. |
| Separate | [Jules API](https://developers.google.com/jules/api/reference/rest) | Expose approvePlan and sendMessage as cloud session actions. | Plan approval is different from per-tool permission. Do not invent a deny endpoint. |

For each adapter record version, OS, launch method, supported events, decision types, measured deadline, local prompt behavior, feedback path, failure fallback and evidence link. Label each capability documented, implemented, tested with fixtures, or verified on device. Only expose controls validated for that configuration.

## P0 — close the approval loop

1. **Capture.** In disposable projects run one real Codex and one Antigravity session. Record the host request ID, provider, device, workspace, session, invocation, action digest and deadline. If no stable ID exists bind a fresh ID to that live callback. Never select the most recent session by project name.
2. **Deliver.** Publish the durable request before sending a minimal Android notification. Use [high priority](https://firebase.google.com/docs/cloud-messaging/android-message-priority) for time-sensitive visible alerts and [TTL](https://firebase.google.com/docs/cloud-messaging/customize-messages/setting-message-lifespan) no longer than remaining validity. Fetch the current record on tap, resume and reconnect. Test locked phone, missing push, duplicate push and mobile data.
3. **Decide.** Display source, project, device, requested operation, scope and expiry. Show exact arguments in the protected review view. Approve once or deny. Revalidate authority, identity, payload and live wait at commit. Reject mismatches. Keep current authentication intact.
4. **Return.** Commit one decision atomically and let only the matching live callback claim it once. Return the provider-specific response. Verify the original session proceeds after approval or refuses the operation after denial. Preserve native restrictions. An ambiguous receipt must never trigger blind replay. See [AWS retry patterns](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/).
5. **Repeat and parallelize.** Run approve → deny → approve in one session. Open two sessions in the same project and another in a different project, issue similar operations and answer in reverse order. Kill a callback and verify its old prompt cannot authorize a replacement. Check host behavior when the hook itself fails, not only when it emits deny.
6. **First gate.** Run ten real requests per provider over cellular, including simultaneous requests. Log expected and observed action using harmless test files. Require zero misroutes, unintended changes, duplicate effects or stale approvals. Record every timeout and additional laptop prompt. Stop expanding providers if normal approvals still require visiting the laptop.

## P1 — make it useful away from the desk

- **Instructions.** Offer Deny with feedback only when the runtime sends the reason to the agent. Offer Send follow-up only for a verified session messaging API. Keep the rejected operation closed. Test “use the existing dependency” and “write tests first” against actual session transcripts.
- **Two-device synchronization.** Prefer a supported native resolution event. Otherwise provide a small laptop companion sharing the phone's authoritative decision record. Race opposite decisions, expire stale controls, cancel notifications and show which device decided. If native decisions cannot be observed safely, mark that mode unsupported. Single-winner safety belongs in P0.
- **Recovery.** Exercise network loss before decision and after claim, laptop sleep, app termination and backend restart. Refresh current state on reconnect. Surface disconnected, expired or delivery unknown with a safe next action. Never release a new invocation using an old approval.
- **Mobile UX.** Default to waiting requests ordered by valid deadline, then sessions and history. Show connection health separately from last server sync. Deep-link to the exact request. Validate [TalkBack and touch targets](https://developer.android.com/codelabs/jetpack-compose-accessibility), large type, lock-screen privacy and notification denial. Keep motion outside the decision path.

## P2 — outcome evidence and governance

Preserve an event history from requested through decided, claimed and observed result. A claim proves neither execution nor success. Use correlated provider result events where available, otherwise display unknown. Test one failed command after approval and one lost acknowledgement after a successful operation. Deduplicate by event identity. Minimize stored arguments and redact telemetry. Add cross-project audit filters and optional policy reporting only after the remote loop works. Never infer blanket consent from past approvals.

## Competitive test and release decision

[AgentPager](https://play.google.com/store/apps/details?id=com.cosmovex.agentpager) advertises multi-provider phone intervention. [Agent Approve](https://www.agentapprove.com/agents) lists Antigravity and Claude Code among supported agents. These are vendor claims. Benchmark both before claiming an advantage.

Compare the same scripted scenarios with native apps and competitors. Measure setup time, required relaunches, missed prompts, median and p95 alert latency, answer-to-host latency, unplanned returns to the laptop, wrong-session actions and duplicate effects. Separate user thinking time from network delay. Report raw denominators by provider, including failures. The proposed differentiation is fewer laptop returns while keeping existing workflows and permissions.

Expand to 100 real prompts across three providers and two projects. Require zero wrong-session, duplicate or stale effects. Report failures independently of latency. Have independent QA reproduce the results and obtain human review before release. Revisit authentication design separately after core validation.
