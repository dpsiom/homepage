import importlib.util
from pathlib import Path
import unittest
import subprocess
import sys
import tempfile

SPEC = importlib.util.spec_from_file_location("calver", Path(__file__).with_name("release-calendar.py"))
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class ReleaseCalendarTests(unittest.TestCase):
    def test_first_and_same_day(self):
        today = "2027-01-02T23:59:00Z"
        self.assertEqual(module.resolve(today, ["v1.11.0"]), "20270102.0.0")
        self.assertEqual(module.resolve(today, ["v20270102.0.0"]), "20270102.0.1")
        self.assertEqual(module.resolve(today, ["v20270102.0.0", "v20270102.0.4"]), "20270102.0.5")

    def test_reruns_and_next_day(self):
        tags = ["v20270102.0.0", "v20270102.0.1", "v20270102.0.02"]
        timestamp = "2027-01-02T00:00:00Z"
        self.assertEqual(module.resolve(timestamp, tags), module.resolve(timestamp, tags))
        self.assertEqual(module.resolve("2027-01-03T00:00:00Z", tags), "20270103.0.0")

    def test_actual_cli_in_git_repo(self):
        with tempfile.TemporaryDirectory() as repo:
            def git(*args):
                return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()
            def run(sha, when="2027-01-02T00:00:00Z", drafts=""):
                return subprocess.check_output(
                    [sys.executable, SPEC.origin, when, sha, drafts], cwd=repo, text=True
                )
            git("init", "-q")
            git("config", "user.name", "Test")
            git("config", "user.email", "test@example.com")
            git("commit", "--allow-empty", "-qm", "first")
            sha = git("rev-parse", "HEAD")
            self.assertEqual(run(sha), "version=20270102.0.0\nskip=false\n")
            self.assertEqual(run(sha, drafts="v20270103.0.0"), "skip=true\n")
            self.assertEqual(run(sha, drafts="v20270102.0.2"), "skip=true\n")
            self.assertEqual(run(sha, drafts="v20270102.0.0"), "version=20270102.0.0\nskip=false\n")
            git("tag", "-a", "v20270102.0.0", "-m", "first")
            self.assertEqual(run(sha, "2027-01-03T00:00:00Z"), "skip=true\n")
            git("commit", "--allow-empty", "-qm", "second")
            self.assertEqual(run(git("rev-parse", "HEAD")), "version=20270102.0.1\nskip=false\n")


if __name__ == "__main__":
    unittest.main()
