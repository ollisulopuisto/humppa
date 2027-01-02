"""Tests for scripts/verify_branch.py guardrail rules (positive + adversarial)."""
import importlib.util
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

_spec = importlib.util.spec_from_file_location(
    "verify_branch", ROOT / "scripts" / "verify_branch.py"
)
verify_branch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(verify_branch)


class BranchProtectionTest(unittest.TestCase):
    def test_blocks_main_and_master(self):
        self.assertTrue(verify_branch.check_branch("main"))
        self.assertTrue(verify_branch.check_branch("master"))

    def test_allows_feature_detached_none_and_override(self):
        self.assertEqual(verify_branch.check_branch("fix/guardrails"), [])
        self.assertEqual(verify_branch.check_branch("HEAD"), [])
        self.assertEqual(verify_branch.check_branch(None), [])
        self.assertEqual(verify_branch.check_branch("main", allow_main=True), [])


class ProtectedFilesTest(unittest.TestCase):
    def test_blocks_release_and_ci_files(self):
        errs = verify_branch.check_protected_files(
            ["pyproject.toml", ".github/workflows/tests.yml"]
        )
        self.assertEqual(len(errs), 2)

    def test_allows_normal_files_and_override(self):
        self.assertEqual(verify_branch.check_protected_files(["humppa/band.py"]), [])
        self.assertEqual(
            verify_branch.check_protected_files(
                ["pyproject.toml", ".github/workflows/tests.yml"], allow_release=True
            ),
            [],
        )


class StubTestsTest(unittest.TestCase):
    def test_rejects_placeholder_tests(self):
        for body in (
            "def test_a(): pass\n",
            "def test_b(): ...\n",
            "def test_c():\n    '''doc'''\n    pass\n",
            "def test_d():\n    '''doc'''\n    ...\n",
            "def test_e():\n    '''doc only'''\n",
        ):
            errs = verify_branch.check_stub_tests("tests/test_sample.py", body)
            self.assertTrue(errs, body)

    def test_allows_real_and_skipped_tests(self):
        source = (
            "import unittest\n"
            "class T(unittest.TestCase):\n"
            "    def test_real(self):\n"
            "        self.assertEqual(1, 1)\n"
            "    @unittest.skip('later')\n"
            "    def test_skipped(self):\n"
            "        pass\n"
            "    @unittest.skipIf(True, 'env')\n"
            "    def test_skip_if(self):\n"
            "        ...\n"
        )
        self.assertEqual(verify_branch.check_stub_tests("tests/test_sample.py", source), [])


class DebugOutputTest(unittest.TestCase):
    def test_rejects_debug_print_and_console_log(self):
        self.assertTrue(
            verify_branch.check_debug_output("humppa/harmony.py", "def f():\n    print(1)\n")
        )
        self.assertTrue(
            verify_branch.check_debug_output("device/band.js", "function f() { console.log(1); }\n")
        )

    def test_allows_cli_print_test_js_and_comments(self):
        self.assertEqual(
            verify_branch.check_debug_output("humppa/cli.py", "def f():\n    print('ok')\n"),
            [],
        )
        self.assertEqual(
            verify_branch.check_debug_output("device/test/run.js", "console.log('ok');\n"),
            [],
        )
        self.assertEqual(
            verify_branch.check_debug_output("device/band.js", "// console.log('commented')\n"),
            [],
        )


class RuffCommandTest(unittest.TestCase):
    """Homebrew and uv install ruff as a program this Python cannot import."""

    def command(self, *, module, program):
        with mock.patch("importlib.util.find_spec", return_value=module), \
                mock.patch("shutil.which", return_value=program):
            return verify_branch.ruff_command()

    def test_the_module_wins_when_it_is_there(self):
        self.assertEqual(self.command(module=object(), program="/opt/bin/ruff"),
                         [sys.executable, "-m", "ruff"])

    def test_the_program_will_do_without_the_module(self):
        self.assertEqual(self.command(module=None, program="/opt/bin/ruff"),
                         ["/opt/bin/ruff"])

    def test_no_ruff_at_all_still_fails_the_check(self):
        """Running the missing module exits non-zero; lint is never skipped."""
        self.assertEqual(self.command(module=None, program=None),
                         [sys.executable, "-m", "ruff"])


class DemoAndRepoHygieneTest(unittest.TestCase):
    def test_demo_smoke_passes(self):
        self.assertEqual(verify_branch.check_demo_smoke(ROOT), [])

    def test_repo_wide_hygiene_is_clean(self):
        code = verify_branch.main(["--quick", "--all", "--allow-main", "--allow-release"])
        self.assertEqual(code, 0)

    def test_pre_commit_hook_exists_and_invokes_verifier(self):
        hook = ROOT / ".githooks" / "pre-commit"
        self.assertTrue(hook.is_file())
        self.assertIn("scripts/verify_branch.py --quick --staged", hook.read_text())
        self.assertTrue(os.access(hook, os.X_OK))


if __name__ == "__main__":
    unittest.main()
