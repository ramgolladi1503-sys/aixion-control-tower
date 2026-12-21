#!/usr/bin/env python3
"""Minimal read-only Claude Code diff reviewer adapter for Poket Agile Team.

Runs the real installed `claude -p` CLI against a git diff produced by another agent
(e.g., Codex) and outputs structured JSON findings with diff SHA-256 provenance.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


REVIEW_PROMPT_TEMPLATE = """You are the independent Senior Code Reviewer (Claude Code) in the AixionLab Agile team.
Review the git diff AND the full changed-file context below produced by the Developer (Codex).
Use the full file context to avoid false positives about fixtures/helpers that already exist outside the diff hunk.
You MUST NOT execute edits or assume tests passed without evidence.

Work Order: {work_order_id}
Title: {title}
Allowed Paths: {allowed_paths}
Acceptance Criteria:
{acceptance_criteria}

Respond with STRICT JSON ONLY (no markdown fences, no commentary outside JSON):
{{
  "verdict": "APPROVED" or "CHANGES_REQUESTED",
  "summary": "one-sentence independent assessment",
  "scope_compliant": true or false,
  "findings": [
    {{
      "severity": "CRITICAL" | "HIGH" | "MEDIUM" | "LOW" | "INFO",
      "file": "path",
      "issue": "specific finding",
      "recommendation": "actionable fix or note"
    }}
  ],
  "positive_checks": ["brief list of concrete things verified in the diff"]
}}

GIT DIFF (SHA-256: {diff_sha256}):
{diff_text}

FULL CHANGED-FILE CONTEXT (at {head_ref}):
{file_context}
"""


def _extract_json(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    # Scan for the JSON object containing "verdict" in case prose surrounds it.
    decoder = json.JSONDecoder()
    for idx, ch in enumerate(cleaned):
        if ch == "{":
            try:
                obj, _ = decoder.raw_decode(cleaned, idx)
                if isinstance(obj, dict) and "verdict" in obj:
                    return obj
            except json.JSONDecodeError:
                continue
    raise ValueError(f"Could not extract verdict JSON from reviewer output: {cleaned[:300]}")


def run_claude_review(
    *,
    repo_path: Path,
    base_ref: str,
    head_ref: str,
    work_order_id: str,
    title: str,
    allowed_paths: list[str],
    acceptance_criteria: list[str],
    out_json: Path,
    timeout_s: int = 180,
) -> dict[str, Any]:
    diff_proc = subprocess.run(
        ["git", "-C", str(repo_path), "diff", f"{base_ref}..{head_ref}"],
        capture_output=True,
        text=True,
        check=True,
    )
    diff_text = diff_proc.stdout
    if not diff_text.strip():
        raise ValueError(f"Empty git diff for {base_ref}..{head_ref}")
    diff_sha256 = hashlib.sha256(diff_text.encode("utf-8")).hexdigest()

    names_proc = subprocess.run(
        ["git", "-C", str(repo_path), "diff", "--name-only", f"{base_ref}..{head_ref}"],
        capture_output=True,
        text=True,
        check=True,
    )
    changed_files = [line.strip() for line in names_proc.stdout.splitlines() if line.strip()]
    context_parts: list[str] = []
    for rel_path in changed_files[:8]:
        show_proc = subprocess.run(
            ["git", "-C", str(repo_path), "show", f"{head_ref}:{rel_path}"],
            capture_output=True,
            text=True,
        )
        if show_proc.returncode == 0:
            context_parts.append(f"=== {rel_path} ===\n{show_proc.stdout[:6000]}")
    file_context = "\n\n".join(context_parts) or "(no full file context available)"

    prompt = REVIEW_PROMPT_TEMPLATE.format(
        work_order_id=work_order_id,
        title=title,
        allowed_paths=", ".join(allowed_paths),
        acceptance_criteria="\n".join(f"- {c}" for c in acceptance_criteria),
        diff_sha256=diff_sha256,
        diff_text=diff_text[:40000],
        head_ref=head_ref,
        file_context=file_context,
    )

    started = time.monotonic()
    proc = subprocess.run(
        [
            "claude",
            "-p",
            "--no-session-persistence",
            "--strict-mcp-config",
            "--disable-slash-commands",
            "--settings",
            '{"hooks":{}}',
            "--tools",
            "",
            "--output-format",
            "text",
        ],
        input=prompt,
        capture_output=True,
        text=True,
        timeout=timeout_s,
    )
    duration_s = round(time.monotonic() - started, 2)
    if proc.returncode != 0:
        detail = (proc.stderr.strip() or proc.stdout.strip())[:500]
        raise RuntimeError(f"claude review failed (rc={proc.returncode}): {detail}")

    parsed = _extract_json(proc.stdout)
    verdict = parsed.get("verdict")
    if verdict not in {"APPROVED", "CHANGES_REQUESTED"}:
        raise ValueError(f"Unexpected reviewer verdict: {verdict!r}")

    result = {
        "reviewer": "claude-code",
        "work_order_id": work_order_id,
        "base_ref": base_ref,
        "head_ref": head_ref,
        "diff_sha256": diff_sha256,
        "duration_s": duration_s,
        "verdict": verdict,
        "scope_compliant": bool(parsed.get("scope_compliant", False)),
        "summary": str(parsed.get("summary", "")),
        "findings": parsed.get("findings", []),
        "positive_checks": parsed.get("positive_checks", []),
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--base", default="main")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--work-order-id", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--allowed-path", action="append", default=[])
    parser.add_argument("--criteria", action="append", default=[])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args()

    result = run_claude_review(
        repo_path=args.repo,
        base_ref=args.base,
        head_ref=args.head,
        work_order_id=args.work_order_id,
        title=args.title,
        allowed_paths=args.allowed_path,
        acceptance_criteria=args.criteria,
        out_json=args.out,
        timeout_s=args.timeout,
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
