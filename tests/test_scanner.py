"""Tests for linkaudit.scanner."""

import json
import os
import tempfile
import unittest
from pathlib import Path

from linkaudit import scanner


class AuditTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.root = base / "root"
        self.root.mkdir()
        self.outside = base / "outside"
        self.outside.mkdir()
        (self.outside / "file.txt").write_text("payload", encoding="utf-8")
        (self.root / "sub").mkdir()
        (self.root / "sub" / "real.txt").write_text("payload", encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def link(self, name, target):
        try:
            os.symlink(target, self.root / name)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks are unavailable here")

    def kinds(self, **kwargs):
        document = scanner.audit(self.root, **kwargs)
        return {record["path"]: record["kind"] for record in document["links"]}

    def test_relative_link_inside_root_is_ok(self):
        self.link("ok", "sub/real.txt")
        self.assertEqual(self.kinds()["ok"], "ok")

    def test_broken_link_is_reported(self):
        self.link("gone", "sub/missing.txt")
        document = scanner.audit(self.root)
        self.assertEqual(document["counts"]["broken"], 1)
        self.assertIsNone(document["links"][0]["resolved"])

    def test_absolute_link_inside_root(self):
        self.link("abs", str(self.root / "sub" / "real.txt"))
        self.assertEqual(self.kinds()["abs"], "absolute")

    def test_link_escaping_root_is_outside(self):
        self.link("up", "../outside/file.txt")
        self.assertEqual(self.kinds()["up"], "outside")

    def test_max_depth_limits_descent(self):
        (self.root / "sub" / "deep").mkdir()
        try:
            os.symlink("missing", self.root / "sub" / "deep" / "gone")
        except (OSError, NotImplementedError):
            self.skipTest("symlinks are unavailable here")
        self.assertEqual(self.kinds(max_depth=1), {})
        self.assertIn("sub/deep/gone", self.kinds(max_depth=4))

    def test_skip_names_are_ignored(self):
        (self.root / ".cache").mkdir()
        try:
            os.symlink("nope", self.root / ".cache" / "gone")
        except (OSError, NotImplementedError):
            self.skipTest("symlinks are unavailable here")
        self.assertEqual(self.kinds(skip=[".cache"]), {})

    def test_document_is_json_serialisable(self):
        self.link("gone", "sub/missing.txt")
        text = json.dumps(scanner.audit(self.root))
        self.assertIn('"schema_version": 1', text)

    def test_kind_filter(self):
        self.link("gone", "sub/missing.txt")
        self.link("ok", "sub/real.txt")
        self.assertEqual(set(self.kinds(kinds=["broken"])), {"gone"})

    def test_root_must_be_a_directory(self):
        plain = self.root / "sub" / "real.txt"
        with self.assertRaises(NotADirectoryError):
            scanner.normalize_root(plain)
        with self.assertRaises(FileNotFoundError):
            scanner.normalize_root(self.root / "absent")


if __name__ == "__main__":
    unittest.main()
