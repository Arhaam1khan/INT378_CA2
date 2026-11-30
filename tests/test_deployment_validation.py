import unittest

from hybridops.validation import validate_submission


class DeploymentValidationTests(unittest.TestCase):
    def valid(self, **overrides):
        values = {
            "repository_url": "https://github.com/Arhaam1khan/portfolio.git",
            "git_ref": "main",
            "publish_image": False,
            "registry_image": "docker.io/example/portfolio",
        }
        values.update(overrides)
        return validate_submission(**values)

    def test_allowlisted_https_repository_and_branch_pass(self):
        self.assertIsNone(self.valid())
        self.assertIsNone(self.valid(repository_url="https://github.com/Arhaam1khan/portfolio", git_ref="release/2026.1"))

    def test_rejects_non_https_host_path_credentials_and_ports(self):
        for url in (
            "http://github.com/Arhaam1khan/portfolio.git",
            "https://github.com.evil.test/Arhaam1khan/portfolio.git",
            "https://github.com/other/repository.git",
            "https://user:token@github.com/Arhaam1khan/portfolio.git",
            "https://github.com:444/Arhaam1khan/portfolio.git",
            "https://github.com/Arhaam1khan/portfolio.git?x=1",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                self.valid(repository_url=url)

    def test_rejects_branch_injection_and_traversal(self):
        for branch in ("main; touch bad", "../main", "main..bad", "\nmain"):
            with self.subTest(branch=branch), self.assertRaises(ValueError):
                self.valid(git_ref=branch)

    def test_registry_is_validated_only_when_publishing(self):
        self.assertIsNone(self.valid(registry_image="CHANGE_ME", publish_image=False))
        with self.assertRaises(ValueError):
            self.valid(registry_image="docker.io/name/repo:latest", publish_image=True)
        with self.assertRaises(ValueError):
            self.valid(registry_image="docker.io/name/repo", publish_image=True)


if __name__ == "__main__":
    unittest.main()
