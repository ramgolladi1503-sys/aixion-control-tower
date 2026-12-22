#!/usr/bin/env python3
"""Interpret structured `codex exec --json` JSONL events reliably.

Never treat process exit code 0 alone as task success: Codex returns rc=0 even
when Seatbelt blocks a command (`Operation not permitted`) or a tool fails.
"""

from __future__ import annotations

import json
from typing import Any


def classify_codex_exec_jsonl(
    jsonl_text: str,
    *,
    process_rc: int,
    expected_outcome_met: bool | None = None,
) -> dict[str, Any]:
    turn_completed = False
    commands_total = 0
    commands_succeeded = 0
    commands_failed: list[dict[str, Any]] = []
    permission_denied_items: list[dict[str, Any]] = []

    for line in jsonl_text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        ev_type = event.get("type")
        if ev_type == "turn.completed":
            turn_completed = True
        item = event.get("item") if isinstance(event.get("item"), dict) else {}
        if ev_type == "item.completed" and item.get("type") == "command_execution":
            commands_total += 1
            exit_code = item.get("exit_code")
            status = item.get("status")
            output = str(item.get("aggregated_output") or "")
            cmd = str(item.get("command") or "")
            if status == "failed" or (isinstance(exit_code, int) and exit_code != 0):
                entry = {"command": cmd, "exit_code": exit_code, "output": output[:300]}
                commands_failed.append(entry)
                lowered = output.lower()
                if (
                    "operation not permitted" in lowered
                    or "permission denied" in lowered
                    or "control tower decision: denied" in lowered
                ):
                    permission_denied_items.append(entry)
            else:
                commands_succeeded += 1

    if permission_denied_items:
        classification = "PERMISSION_DENIED"
    elif commands_failed:
        classification = "TOOL_EXECUTION_FAILED"
    elif expected_outcome_met is False:
        classification = "TASK_OUTCOME_NOT_ACHIEVED"
    elif process_rc != 0 or not turn_completed:
        classification = "TOOL_EXECUTION_FAILED"
    else:
        classification = "AGENT_TURN_COMPLETED"

    return {
        "process_rc": process_rc,
        "turn_completed": turn_completed,
        "commands_total": commands_total,
        "commands_succeeded": commands_succeeded,
        "commands_failed_count": len(commands_failed),
        "permission_denied_count": len(permission_denied_items),
        "expected_outcome_met": expected_outcome_met,
        "classification": classification,
        "failed_items": commands_failed,
    }
