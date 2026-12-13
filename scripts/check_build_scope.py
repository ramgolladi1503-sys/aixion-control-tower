"""Offline path and evidence check. Run trusted base copy at repository root."""
import json
import re
import subprocess
import sys
from pathlib import PurePosixPath

LOCKED = {
    "AGENTS.md", "README.md", "PROBLEM_STATEMENT.md", "docs/BUILD_PLAN.md",
    "docs/CONTROL_CORE.md", "docs/INTEGRATION_RESEARCH.md", "docs/PLAN_REVIEWS.md",
    "docs/ARCHITECTURE.md", "docs/PRODUCT_SCOPE.md", "docs/REMOTE_CONTROL_ROADMAP.md",
    "docs/build-scope.json", "scripts/check_build_scope.py", "scripts/test_build_scope.py",
}


def git(*args):
    return subprocess.check_output(["git", *args])


def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


def entry(ref, path):
    return git("ls-tree", "-z", ref, "--", ":(literal)" + path)


def record(ref, path, gate, accepted=False):
    require(re.fullmatch(r"docs/evidence/" + gate + r"/[a-zA-Z0-9_-]+\.json", path),
            "Invalid evidence path")
    require(entry(ref, path).startswith(b"100644 blob "), "Expected normal evidence file")
    data = git("show", ref + ":" + path)
    require(0 < len(data) <= 65536, "Invalid evidence size")
    item = json.loads(data)
    fields = {"gate", "commit", "environment", "commands", "expected", "observed",
              "counts", "failures", "implementer", "reviewer", "result", "redacted"}
    require(isinstance(item, dict) and set(item) == fields and
            all(isinstance(item[k], str) and item[k].strip() for k in fields - {"redacted"}),
            "Missing or invalid evidence fields")
    require(item["gate"] == gate and item["redacted"] is True and
            item["implementer"].strip().casefold() != item["reviewer"].strip().casefold()
            and re.fullmatch("[0-9a-f]{40}", item["commit"])
            and item["result"] in ({"pass"} if accepted else {"pass", "fail", "blocked"}),
            "Invalid evidence declaration")


def check(base, head):
    require(not git("rev-parse", "--show-prefix").strip(), "Run at repository root")
    base, head = (git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
                  .decode().strip() for ref in (base, head))
    git("merge-base", "--is-ancestor", base, head)
    scope = json.loads(git("show", base + ":docs/build-scope.json"))
    ids = ["B%02d" % i for i in range(10)]
    active = scope["active"]
    require(active in ids + ["COMPLETE"], "Unknown gate")
    required = ids if active == "COMPLETE" else ids[:ids.index(active)]
    require(scope["version"] == 1 and set(scope["accepted"]) == set(required),
            "Invalid scope version or prerequisite list")
    for gate in required:
        record(base, scope["accepted"][gate], gate, accepted=True)
    require(active != "COMPLETE", "Build closed")
    roots, files = scope["allowed_roots"], scope["allowed_files"]
    require(isinstance(roots, list) and isinstance(files, list), "Invalid paths")
    for p in roots + files:
        require(p and p != "." and not p.startswith("/") and ".." not in PurePosixPath(p).parts
                and (p not in roots or p.endswith("/")), "Invalid path")
    paths = git("diff", "--no-ext-diff", "--name-only", "--no-renames", "-z", base, head)
    require(paths, "Empty diff")
    changed = paths.split(b"\0")[:-1]
    for raw in changed:
        path = raw.decode("utf-8")
        require(path not in LOCKED and not path.startswith(".github/") and
                PurePosixPath(path).name != "AGENTS.md", "Protected path " + repr(path))
        if path.startswith("docs/evidence/"):
            require(not entry(base, path), "Evidence is append-only")
            record(head, path, active)
            continue
        require(active != "B00" and (path in files or path.startswith(tuple(roots))),
                "Outside " + active + " scope: " + repr(path))
        item = entry(head, path)
        require(not item or item.startswith((b"100644 blob ", b"100755 blob ")),
                "Unexpected file mode")
    print(active, "path scope passed for", len(changed), "files. Review semantics separately.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: check_build_scope.py BASE HEAD")
    check(*sys.argv[1:])
