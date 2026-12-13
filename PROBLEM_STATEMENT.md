# Aixion Control Tower

## One owner, many agents, one shared project

The owner loses time twice. First, agents wait for permissions when the owner leaves the laptop. Second, the owner must relay context, resolve conflicting changes and check whether a reviewer saw the latest evidence. Control Tower combines remote intervention with a shared project board. Control Core coordinates existing agents against one versioned goal while the human owns scope and acceptance.

For example, pass a pinned Codex change to a different provider for QA, or stop two parallel edits from being accepted against incompatible project decisions. Each agent sees only the approved context it needs. A task assignment never grants permission to execute a protected action.

Follow the [ordered build plan](docs/BUILD_PLAN.md), [architecture](docs/CONTROL_CORE.md) and [research decisions](docs/INTEGRATION_RESEARCH.md).
## A universal remote control for AI coding agents

A developer can give several agents hours of work in parallel. A single permission prompt can leave a session idle until the developer returns to the laptop. Checking separate vendor apps fragments that attention. Granting blanket permission gives up the control the developer deliberately kept.

**The problem is having to stay at the computer to supervise work that is otherwise autonomous.** The developer already chose the agents, assigned the tasks and agreed the plan. They need one lightweight phone inbox for the moments that require judgment.

## The promise

Let me leave my laptop running. When any connected agent needs me, show me which project, device and session is waiting, exactly what it wants and how long I have. Let me approve once, deny, or send a different instruction when supported. Return my response to that same waiting session. Let me answer from my laptop too. Keep both screens consistent and repeat for the next request.

“Universal” describes the common experience. Each runtime earns support separately. Connecting an account alone does not establish control of an existing session.

## Two examples

- Codex asks to edit TradeBot's option-pricing code. I approve that exact change from my phone. A later request to install a dependency needs a separate decision.
- Claude Code asks to add a data provider. I choose **Deny with feedback** and write “Use the existing live chain.” The original action stays denied. A new protected action must be reviewed on its own terms.

## Product rules

1. Respect the developer's existing permission policy. No blanket grants, automatic approvals on timeout or silent changes to the reviewed action.
2. One live request has one authoritative outcome. A response on either device invalidates the other control. If a provider cannot mirror its native prompt safely, show the same request in a local Aixion companion and label the limitation.
3. Distinguish permission, denial feedback, a follow-up instruction and a new task. Hide unsupported controls. Never imply a message was delivered without evidence.
4. Show interruption and recovery honestly. A recorded answer, a connector claim and a completed tool action are different facts.
5. Judge features by whether they reduce waiting or enable a correct intervention away from the laptop. Planning, worker orchestration, GitHub delivery and analytics are secondary. Preserve existing authentication, approval checks, signing and review requirements.

## Proof of value

Start with two real providers on one Mac and Android over cellular. Expand to three providers, two projects and 100 real requests before claiming multi-provider readiness. Test repeated rounds, simultaneous prompts, laptop-first responses, disconnections and expiry. Require zero wrong-session decisions, duplicate executions or stale approvals. Count unanswered requests and returns to the laptop as well as successful interventions.

This is the product direction. The [research and validation plan](docs/REMOTE_CONTROL_ROADMAP.md) separates proposed capabilities from verified behavior. Earlier workflow documents describe optional workflows where they differ from this goal.
