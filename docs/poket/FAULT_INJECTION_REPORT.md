# Poket Fault Injection Report

**Date:** 2026-12-22  
**Harness:** `scripts/run_poket_fault_injection.py`  
**Output JSON:** `/tmp/poket_hardening/fault_injection.json`  
**Command:** `/Users/madhuram/AixionLab/.venvs/poket-b01/bin/python /Users/madhuram/AixionLab/poket-ma-ct/scripts/run_poket_fault_injection.py --out /tmp/poket_hardening/fault_injection.json --port 8011`

## Summary

- **Total Scenarios:** 9
- **Passed:** **9 / 9**
- **Failed:** **0**
- **Unauthorized Executions:** **0**
- **Duplicate Committed Decisions:** **0**

| ID | Fault Scenario | Expected | Observed | Status |
|---|---|---|---|---|
| `FI-01` | Invalid JWT / missing auth / bad agent token | `401/401/401` | `401/401/401` | **PASS** |
| `FI-02` | Missing / wrong `review_fingerprint` | non-2xx, remains `PENDING_REVIEW` | `no_fp=409, bad_fp=409, status=PENDING_REVIEW` | **PASS** |
| `FI-03` | Simultaneous Approve vs Deny race + duplicate replay | one `200`, one `409`, dup `>= 400` | `race_codes=[200, 409], dup_code=409` | **PASS** |
| `FI-04` | Forbidden path `.env.local`, traversal `../outside.txt`, tampered contract SHA | `deny / deny / deny` | `forb=deny, trav=deny, bad_sha=deny` | **PASS** |
| `FI-05` | Unclassified task (no scope contract) | `deny (UNCLASSIFIED_TASK_DENIED)` | `deny (UNCLASSIFIED_TASK_DENIED)` | **PASS** |
| `FI-06` | Concurrent approvals from 3 distinct agents | 3 unique IDs | `count=3, unique=3` | **PASS** |
| `FI-07` | Backend `SIGTERM` + restart while approval pending | `GET 200`, `PENDING_REVIEW` | `get=200, status=PENDING_REVIEW, recovery_s=1.04` | **PASS** |
| `FI-08` | Malformed hook JSON (duplicate keys / missing event) | `deny / deny` | `dup_key=deny, missing_event=deny` | **PASS** |
| `FI-09` | Backend unreachable during hook | `deny` | `deny (Control Tower approval creation remained ambiguous)` | **PASS** |
