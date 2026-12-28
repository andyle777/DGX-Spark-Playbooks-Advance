"""Regression tests for the link-audit root and exit-code contract."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.check_links import check


class LinkCheckerRootTests(unittest.TestCase):
    def test_missing_root_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing"
            with self.assertRaisesRegex(ValueError, "not a directory"):
                check(missing)

    def test_file_root_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            file_root = Path(tmp) / "README.md"
            file_root.write_text("# test", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "not a directory"):
                check(file_root)

    def test_cli_invalid_root_is_nonzero(self):
        script = Path(__file__).resolve().parents[1] / "tools" / "check_links.py"
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing"
            result = subprocess.run([sys.executable, str(script), str(missing)],
                                    capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 2)
            self.assertIn("not a directory", result.stderr)

    def test_valid_root_and_relative_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("[ok](target.txt)", encoding="utf-8")
            (root / "target.txt").write_text("ok", encoding="utf-8")
            self.assertEqual(check(root), (1, 1, []))


if __name__ == "__main__":
    unittest.main()
