import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from scripts.default_branch import resolve_default_branch


class DefaultBranchTests(unittest.TestCase):
    def test_reads_github_head_symbolic_reference(self):
        runner = Mock(return_value=SimpleNamespace(returncode=0, stdout="ref: refs/heads/trunk\tHEAD\nabc\tHEAD\n"))
        branch = resolve_default_branch("https://github.com/example/project", runner=runner)
        self.assertEqual(branch, "trunk")
        runner.assert_called_once()

    def test_missing_or_unreadable_default_branch_fails(self):
        for result in (SimpleNamespace(returncode=0, stdout="abc\tHEAD\n"),
                       SimpleNamespace(returncode=128, stdout="")):
            with self.subTest(result=result), self.assertRaises(ValueError):
                resolve_default_branch("https://github.com/example/project", runner=Mock(return_value=result))


if __name__ == "__main__":
    unittest.main()
