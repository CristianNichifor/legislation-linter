"""Reject accidental publication from other checkouts and unsafe build outputs."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from package import REPOSITORY, package


class CandidateTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.site = self.root / "site"
        self.site.mkdir()
        self.output = self.root / "output"
        context = patch.dict(
            os.environ,
            GITHUB_SHA=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            GITHUB_REPOSITORY=REPOSITORY,
            GITHUB_REF="refs/heads/dev",
            GITHUB_RUN_ID="123",
            GITHUB_RUN_ATTEMPT="1",
        )
        context.start()
        self.addCleanup(context.stop)

    def test_require_dev_run_for_checked_out_commit(self):
        for field, value in {
            "GITHUB_REPOSITORY": "someone/else",
            "GITHUB_REF": "refs/heads/main",
            "GITHUB_SHA": "0" * 40,
            "GITHUB_RUN_ID": "0",
            "GITHUB_RUN_ATTEMPT": "01",
        }.items():
            with self.subTest(field=field), patch.dict(os.environ, {field: value}):
                with self.assertRaises(ValueError):
                    package(self.site, self.output)
                self.assertFalse(self.output.exists())

    def test_reject_unsafe_files(self):
        for name in (".env", "private-link"):
            path = self.site / name
            if name == ".env":
                path.touch()
            else:
                path.symlink_to(self.root)
            with self.assertRaisesRegex(ValueError, "hidden path"):
                package(self.site, self.output)
            path.unlink()


if __name__ == "__main__":
    unittest.main()
