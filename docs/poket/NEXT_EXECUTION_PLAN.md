# Next Execution Plan (Smallest Safe Steps)

1. **Re-authenticate Claude Code CLI (Founder Action):**
   Run `claude auth login` in your terminal to refresh the expired OAuth session.
2. **Resume `WO-AGILE-001` Independent Review:**
   Run:
   ```bash
   python3 /Users/madhuram/AixionLab/poket-ma-ct/integrations/claude/review_diff.py \
     --repo /Users/madhuram/AixionLab/pilots/poket-agile-sandbox \
     --base main --head feat/task-priority \
     --work-order-id WO-AGILE-001 \
     --title "Add validated task priority field and filter" \
     --allowed-path app.py --allowed-path tests/test_app.py --allowed-path README.md \
     --out /tmp/poket_agile_run/claude_review.json
   ```
   - If `verdict == "APPROVED"`, advance `WO-AGILE-001` through `REVIEW → QA → FOUNDER_APPROVAL`.
   - If `verdict == "CHANGES_REQUESTED"`, route back `REVIEW → ASSIGNED` to Codex, re-run QA, and re-review.
3. **Final Poket Emulator-Tap Gate for `WO-AGILE-001`:**
   Start the disposable backend (`127.0.0.1:8000`) and emulator `aixion_arm64_api35`, post the exact `WO-AGILE-001` final release approval request (bound to `51f1a69` diff SHA-256 and `review_fingerprint`), tap **Approve** in Poket UI V2, and record `COMPLETED` in `orchestrator.sqlite3`.
4. **Integrate Coordinator Status into Control Tower API (Follow-up):**
   Expose read-only `agile_work_orders` and `agile_transitions` summaries via the existing backend `WorkOrders` route so Poket Android UI V2 displays the exact 8-state Agile pipeline (`CREATED → ... → COMPLETED`) natively.
5. **Defer Expansion:**
   Do not add additional agents, Antigravity live pause/resume changes, or unattended execution until `WO-AGILE-001` completes Step 3 cleanly.
