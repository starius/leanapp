"""Manual source preparation supports repeated builds of overlapping patches."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "content"))
from build_game import apply_patch_stack  # noqa: E402


class PatchStackTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.checkout = root / "game" / ".lake" / "packages" / "example"
        self.source = self.checkout / "Library" / "Example.lean"
        self.source.parent.mkdir(parents=True)
        subprocess.run(["git", "init", "--quiet"], cwd=self.checkout, check=True)
        self.files = []
        for i in range(3):
            patch = root / f"step {i}.patch"
            patch.write_text(
                "--- a/Library/Example.lean\n+++ b/Library/Example.lean\n@@ -1 +1 @@\n"
                f"-def n := {i}\n+def n := {i + 1}\n")
            self.files.append(patch)

    def test_all_applied_prefixes_and_repeated_builds(self):
        for prefix in range(4):
            with self.subTest(prefix=prefix):
                self.source.write_text(f"def n := {prefix}\n")
                for _ in range(2):
                    apply_patch_stack(self.checkout, self.files)
                    self.assertEqual(self.source.read_text(), "def n := 3\n")

    def test_conflicting_manual_edit_preserved_without_partial_application(self):
        self.source.write_text("def n := 1\n")
        extra = self.checkout / "lean-toolchain"
        extra.write_text("manual edit\n")
        with self.files[-1].open("a") as patch:
            patch.write("--- a/lean-toolchain\n+++ b/lean-toolchain\n@@ -1 +1 @@\n-old\n+new\n")
        with self.assertRaises(subprocess.CalledProcessError):
            apply_patch_stack(self.checkout, self.files)
        self.assertEqual(self.source.read_text(), "def n := 1\n")
        self.assertEqual(extra.read_text(), "manual edit\n")

    def test_empty_stack_leaves_checkout_untouched(self):
        self.source.write_text("manual edit\n")
        apply_patch_stack(self.checkout, [])
        self.assertEqual(self.source.read_text(), "manual edit\n")


if __name__ == "__main__":
    unittest.main()
