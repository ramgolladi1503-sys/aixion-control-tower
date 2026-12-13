"""Offline tests with disposable Git history, no network or application state."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CHECK = Path(__file__).with_name("check_build_scope.py").resolve()
MANIFEST = Path("docs/build-scope.json")
RECORD = Path("docs/evidence/B00/run.json")


class Guard(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.scope = dict(version=1, active="B00", accepted={}, allowed_files=[], allowed_roots=[])
        self.write(MANIFEST, json.dumps(self.scope))
        self.write("original", "text")
        self.base = self.commit()
        self.item = dict(gate="B00", commit=self.base, environment="fixture", commands="test",
                         expected="one", observed="one", counts="1", failures="none",
                         implementer="A", reviewer="B", result="pass", redacted=True)

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()

    def write(self, path, data):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(data)
        return p

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "fixture", "--allow-empty")
        return self.git("rev-parse", "HEAD")

    def verify(self, allowed=False):
        result = subprocess.run([sys.executable, str(CHECK), self.base, self.commit()],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, allowed, result.stderr)

    def test_allowed(self):
        self.write(RECORD, json.dumps(self.item))
        self.verify(True)

    def test_empty(self):
        self.verify()

    def test_wrong_gate(self):
        self.write("docs/evidence/B01/run.json", json.dumps(self.item))
        self.verify()

    def test_manifest(self):
        self.write(MANIFEST, "{}")
        self.verify()

    def test_invalid(self):
        self.write(RECORD, "{}")
        self.verify()

    def test_executable(self):
        self.write(RECORD, json.dumps(self.item)).chmod(0o755)
        self.verify()

    def test_link(self):
        self.write(RECORD, "").unlink()
        (self.root / RECORD).symlink_to("original")
        self.verify()

    def test_rename(self):
        self.write(RECORD, json.dumps(self.item))
        self.base = self.commit()
        (self.root / RECORD).rename(self.root / RECORD.with_name("new.json"))
        self.verify()

    def advance(self, present=True):
        if present:
            self.write(RECORD, json.dumps(self.item))
        self.scope.update(active="B01", accepted={"B00": str(RECORD)},
                          allowed_files=["src/one.py"], allowed_roots=["docs/"])
        self.write(MANIFEST, json.dumps(self.scope))
        self.base = self.commit()

    def test_missing(self):
        self.advance(False)
        self.write("src/one.py", "x")
        self.verify()

    def test_exact(self):
        self.advance()
        self.write("src/one.py", "x")
        self.verify(True)

    def test_locked(self):
        self.advance()
        self.write("docs/BUILD_PLAN.md", "x")
        self.verify()

    def test_other(self):
        self.advance()
        self.write("src/two.py", "x")
        self.verify()


if __name__ == "__main__":
    unittest.main()
