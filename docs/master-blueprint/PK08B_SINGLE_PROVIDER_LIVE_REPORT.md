# Poket — PK-08B Bounded Live Single-Provider Pilot Report

**Date:** 2026-12-23 (IST) / 2026-12-23T00:49Z  
**Branch:** `feat/poket-delivery-slice-v1`  
**Verified Baseline Commit:** `e850929813efd5446ca1b5d68d4b1b2065b6a104`  
**Exit Gate Verdict:** **`PARTIAL_BLOCKED`** (genuine live `agy 1.6.2` packet consumption **PASS**; GitHub Actions runner **BLOCKED** by account billing/spending limit).

---

## 1. Live Adapter-to-Provider `TaskContextPacket` Consumption (`PASS`)

Executed via `integrations/context_adapter.py::dispatch_context_packet()` against a **real `agy 1.6.2 --output-format json` subprocess** (read-only, zero file edits, zero mocks):

| Field | Observed Live Value |
|---|---|
| Task ID | `task_pk08b_agy_live_01` |
| Provider / Version | `ANTIGRAVITY` / `agy 1.6.2` |
| Launch Mode | `agy_cli_json_readonly` |
| Canonical Packet Hash | `sha256:f615fb258e3fc15ca6f0cafa070dd3d72092c9b81111a3e620e0bd1a2df20dc7` |
| Real Provider `session_id` | `850eab43-219e-4bba-9206-f1d9168cf5cd` (`conversation_id`) |
| First Dispatch Outcome | **`ACKNOWLEDGED`** (exact `task_id` + `packet_hash` echoed by `agy 1.6.2`) |
| Duplicate Re-Dispatch Outcome | **`DUPLICATE_IGNORED`** (`TOTAL_AGY_INVOCATIONS: 1`) |
| Durable Event Persisted | `delivery_story_events` row `('context_packet.acknowledged', 'ANTIGRAVITY', ...)` |
| Elapsed Time | `13 s` |

> **Honest distinction:** This proves verified **wrapper + model receipt/acknowledgement** of the exact canonical `packet_hash` inside a real `agy 1.6.2` session with durable idempotency. It does **not** yet prove an end-to-end PR code edit + green CI + SHA-bound human decision.

## 2. Exact Root Cause of GitHub Actions Failure (`BLOCKED`)

Read-only inspection of `repos/ramgolladi1503-sys/poket-sandbox-test/check-runs/158149536430/annotations` (run `51202718775`, PR #1 head `7d55a10fea728399e987ad98e2ac4bfe47057188`):

> *"The job was not started because recent account payments have failed or your spending limit needs to be increased. Please check the 'Billing & plans' section in your settings"*

- This is a GitHub account billing/quota block, **not** a workflow YAML defect.
- Per hard boundaries: no billing/spending changes made, no CI gates bypassed, no fake green check substituted.

## 3. Append-Only Status Register Checkpoint (v1.8 — 2026-12-23)

- **PK-06 (Context Packet Consumption):** Live read-only `agy 1.6.2` acknowledgement & durable idempotency verified (`850eab43-219e-4bba-9206-f1d9168cf5cd`); remains **`IMPLEMENTED_UNVERIFIED`** pending full story edit + persistence integration.
- **PK-08 (Single-Provider Story Pilot):** **`PARTIAL_BLOCKED`** — blocked solely on GitHub Actions billing/spending limit (or owner-approved alternative CI runner) to obtain exact-SHA passing CI + genuine human decision (`DONE ≠ RELEASED`).
- `main`, `integ/b04-v4-remote`, live B04 (`127.0.0.1:8000`), DNS, global provider configs, `docs/build-scope.json`, and sandbox repo/App remain untouched and preserved.
