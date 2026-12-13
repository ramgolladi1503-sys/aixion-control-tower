# GitHub checkpoint template

Copy into a new PR comment. Use “pending” or “none” when appropriate. The [build plan](../BUILD_PLAN.md) specifies a separate JSON schema for gate evidence.

```text
CHECKPOINT | <gate>/<task> | <UTC> | <claimed / working / blocked / ready for review / handed off>
Agent and owner:
Previous checkpoint URL:
Verified base SHA and gate:
Task branch and PR URL:
Tested SHA / verified remote HEAD:
Exact paths claimed / changed:
Goal and exclusions:
Completed work and decisions:
Commands, environment, pass / fail / skipped / not run:
Evidence links and outstanding failures:
Unpublished work or dependencies:
Next single action, expected result and stop condition:
Next owner / acknowledgment / reviewer:
Owner approval link for scope changes:
```

A claim is not acceptance. Recheck remote state before resuming. Agents without write access should report that limit rather than claiming publication.
