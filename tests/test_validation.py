import unittest

from hybridops.validation import validate_branch, validate_repository_url


class ValidationTests(unittest.TestCase):
    def test_github_repository_url_is_canonical(self):
        self.assertEqual(validate_repository_url("https://github.com/owner/project"),
                         "https://github.com/owner/project.git")
        self.assertEqual(validate_repository_url("https://github.com/owner/project.git"),
                         "https://github.com/owner/project.git")

    def test_non_github_and_embedded_credentials_are_rejected(self):
        for value in ("http://github.com/owner/project", "https://github.com.evil/owner/project",
                      "https://user:secret@github.com/owner/project", "https://localhost/owner/project",
                      "https://github.com/owner/project?x=1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_repository_url(value)

    def test_optional_branch_and_safe_branch_names(self):
        self.assertEqual(validate_branch(""), "")
        self.assertEqual(validate_branch("feature/demo-1"), "feature/demo-1")
        for value in ("-main", "../main", "main..backup", "bad name", "a//b"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_branch(value)


if __name__ == "__main__":
    unittest.main()
