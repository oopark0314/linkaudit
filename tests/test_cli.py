"""Tests for the linkaudit command line."""

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from linkaudit import cli


class CliTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def link(self, name, target):
        try:
            os.symlink(target, self.root / name)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks are unavailable here")

    def run_cli(self, *argv):
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(list(argv))
        return code, out.getvalue()

    def test_json_document_shape(self):
        self.link("gone", "missing.txt")
        code, out = self.run_cli(str(self.root), "--json")
        document = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(document["schema_version"], 1)
        self.assertEqual(document["counts"]["broken"], 1)

    def test_fail_on_broken(self):
        self.link("gone", "missing.txt")
        code, _ = self.run_cli(str(self.root), "--fail-on", "broken")
        self.assertEqual(code, 1)

    def test_fail_on_never_keeps_zero(self):
        self.link("gone", "missing.txt")
        code, _ = self.run_cli(str(self.root), "--fail-on", "never")
        self.assertEqual(code, 0)

    def test_missing_root_exits_two(self):
        code, _ = self.run_cli(str(self.root / "nope"))
        self.assertEqual(code, 2)

    def test_text_output_summary(self):
        code, out = self.run_cli(str(self.root))
        self.assertEqual(code, 0)
        self.assertIn("scanned", out)


if __name__ == "__main__":
    unittest.main()
