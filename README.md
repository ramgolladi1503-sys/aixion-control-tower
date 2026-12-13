# Aixion Control Tower

**Continuing work from another agent?** Read the [GitHub handoff](HANDOFF.md) before making changes.

**One mobile inbox and project board for your AI engineering team.** See the [build plan](docs/BUILD_PLAN.md), [Control Core architecture](docs/CONTROL_CORE.md) and [integration research](docs/INTEGRATION_RESEARCH.md). See the [current gate](docs/build-scope.json) before changing implementation files.

**A universal remote control for AI coding agents.**

Leave your computer running. Get permission requests from supported coding agents in one mobile inbox, approve once, deny or redirect work where supported, and return each decision to the session that asked.

Start with the [problem statement](PROBLEM_STATEMENT.md) and [P0–P2 research roadmap](docs/REMOTE_CONTROL_ROADMAP.md). This is the product goal. Provider support requires real-session validation.

## Primary workflow

A waiting agent sends a request through its local connector. The phone opens the exact request. One response from the phone or laptop resolves it. The connector returns that answer to the original session. The next request starts a fresh cycle.

## Additional repository capabilities

```text
mobile project/work-order control
approval inbox and diff review
risk-aware approve/reject/revise flow
GitHub branch/file/PR worker path
approved AgentTask worker orchestration
retry and cancellation controls
MCP gateway wait-mode approval queue
connector registry for external agents
scoped external AgentTask access
generic inbound connector webhook
connector schema mapper
connector templates for OpenClaw, Antigravity, Gemini/custom, Claude/Cursor, and local bridge
Android connector management screen
connector simulator for safe sample payload testing
HMAC v1 callback hardening
containerized validation runner with fail-closed behavior
role/session/invite owner controls
audit-first execution model
runtime readiness checks
```

## Optional GitHub worker flow

```text
idea / external agent / MCP request
-> structured task or approval request
-> risk and scope controls
-> mobile review
-> approve / reject / revise
-> branch creation
-> file application
-> isolated workspace
-> containerized validation
-> pull request opened for human review
-> audit trail retained
```

## Non-Negotiable Rules

```text
No direct main branch edits by agents.
No auto-merge in the MVP/release candidate.
No silent mutating MCP tool calls.
No external-agent action outside its configured scope.
No connector webhook execution without authentication.
No HMAC callback replay within the nonce window.
No approved worker PR creation if validation fails.
No production startup with unsafe missing configuration.
```

## Repository Structure

```text
backend/      FastAPI backend: approvals, agents, MCP gateway, connectors, GitHub worker, audit, runtime readiness
mobile/       Android app: approvals, diff review, agent tasks, MCP queue, connectors, owner controls
docs/         Product, architecture, validation, release, connector, and deployment documentation
examples/     Sample approval/work-order artifacts where applicable
```

## Important Documentation

Start here:

```text
docs/DEMO_SCRIPT.md
docs/FINAL_RELEASE_CHECKLIST.md
docs/PLAY_STORE_READINESS.md
docs/CONNECTED_AGENT_INTERACTION_ROADMAP.md
docs/CONNECTED_AGENT_SCOPE.md
docs/PHASE0_LAN_VALIDATION.md
docs/PHASE0_REAL_DEVICE_SMOKE_VALIDATION.md
docs/ANDROID_DEBUG_APK_GITHUB_ACTIONS.md
docs/EXTERNAL_AGENT_SETUP_VALIDATION.md
docs/CONNECTOR_E2E_VALIDATION.md
docs/CONNECTOR_TEMPLATES.md
docs/CONNECTOR_SCHEMA_MAPPER.md
docs/CONNECTOR_SIMULATOR.md
docs/PUBLIC_CONNECTOR_CALLBACK_HARDENING.md
docs/CONTAINERIZED_VALIDATION_RUNNER.md
```

Legacy/product docs remain useful for background:

```text
docs/PRODUCT_SCOPE.md
docs/MVP_SPEC.md
docs/ARCHITECTURE.md
docs/APPROVAL_ENGINE.md
docs/RISK_ENGINE.md
docs/SECURITY_MODEL.md
docs/ELITE_ROADMAP.md
```

## Release Status

```text
Status: release-candidate / demo-ready control tower
Backend P0: effectively complete
Android MVP control flow: effectively complete
Configurable external-agent platform: effectively complete
Remaining work: release validation, deployment rehearsal, real-device testing, packaging, Play Store readiness, and UX polish
```

## What Not To Overclaim

Aixion Control Tower is strong release-candidate software, but it is not magic.

```text
It is not a high-assurance sandbox for arbitrary untrusted code.
It is not enterprise-grade vault-backed credential management yet.
It is not a replacement for real CI/CD.
It is not a fully autonomous merge bot.
It is not Play Store-ready until packaging, privacy, policy, signing, and backend deployment are complete.
```

## Demo positioning

Show two agents waiting on different projects. Answer one from the phone and the other from the laptop, then show the next request arriving in the same inbox. Label simulations explicitly.
