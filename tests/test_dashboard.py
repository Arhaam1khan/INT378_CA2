import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app as dashboard


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        dashboard.DATA_FILE = Path(self.temp.name) / "deployments.json"
        dashboard.app.config.update(TESTING=True, SECRET_KEY="unit-test-session-secret", SESSION_COOKIE_SECURE=False)
        self.env = patch.dict(os.environ, {
            "FLASK_SECRET_KEY": "unit-test-session-secret",
            "DASHBOARD_PASSWORD": "test-password",
            "JENKINS_URL": "http://jenkins.test",
            "JENKINS_USER": "dashboard",
            "JENKINS_API_TOKEN": "not-a-real-token",
            "JENKINS_CALLBACK_TOKEN": "test-callback-token",
        })
        self.env.start()
        self.client = dashboard.app.test_client()

    def tearDown(self):
        self.env.stop()
        self.temp.cleanup()

    def csrf(self):
        response = self.client.get("/")
        return re.search(rb'name="csrf" value="([^"]+)"', response.data).group(1).decode()

    def login(self):
        token = self.csrf()
        response = self.client.post("/", data={"csrf": token, "password": "test-password"})
        self.assertEqual(response.status_code, 302)

    def test_dashboard_starts_and_login_requires_csrf(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Sign in", response.data)
        rejected = self.client.post("/", data={"password": "test-password"})
        self.assertIn(b"form expired", rejected.data.lower())
        self.login()
        self.assertIn(b"Deploy a repository", self.client.get("/").data)

    def test_invalid_github_urls_are_rejected(self):
        self.login()
        bad_urls = [
            "http://github.com/owner/repo", "https://github.com.evil.test/owner/repo",
            "https://user:pass@github.com/owner/repo", "https://127.0.0.1/owner/repo",
            "https://github.com/owner/repo?next=localhost",
        ]
        for repository in bad_urls:
            with self.subTest(repository=repository):
                with patch.object(dashboard, "jenkins_request") as trigger:
                    response = self.client.post("/", data={
                        "csrf": self.csrf(), "repository": repository, "branch": "main", "cost_ack": "yes",
                    })
                self.assertIn(b"github.com/owner/repository", response.data)
                trigger.assert_not_called()

    def test_valid_repository_queues_jenkins_and_blank_branch_uses_default(self):
        self.login()
        with patch.object(dashboard, "jenkins_request") as trigger:
            response = self.client.post("/", data={
                "csrf": self.csrf(), "repository": "https://github.com/example/demo.git",
                "branch": "", "cost_ack": "yes",
            })
        self.assertEqual(response.status_code, 302)
        self.assertIn("submitted=", response.location)
        item = json.loads(dashboard.DATA_FILE.read_text())[0]
        self.assertEqual(item["repository"], "https://github.com/example/demo.git")
        self.assertEqual(item["branch"], "default branch")
        self.assertEqual(item["status"], "Running")
        query = trigger.call_args.args[0]
        self.assertIn("GIT_REF=", query)
        second = self.client.post("/", data={
            "csrf": self.csrf(), "repository": "https://github.com/example/other",
            "branch": "main", "cost_ack": "yes",
        })
        self.assertIn(b"A deployment is already running", second.data)
        self.assertEqual(trigger.call_count, 1)

    def test_callback_updates_status_and_requires_secret(self):
        self.login()
        with patch.object(dashboard, "jenkins_request"):
            self.client.post("/", data={"csrf": self.csrf(), "repository": "https://github.com/example/demo",
                                         "branch": "main", "cost_ack": "yes"})
        item = json.loads(dashboard.DATA_FILE.read_text())[0]
        payload = {"id": item["id"], "stage": "Health check passed", "status": "Success", "url": "http://203.0.113.1"}
        denied = self.client.post("/api/update", json=payload)
        self.assertEqual(denied.status_code, 401)
        accepted = self.client.post("/api/update", json=payload,
                                    headers={"Authorization": "Bearer test-callback-token"})
        self.assertEqual(accepted.status_code, 200)
        updated = json.loads(dashboard.DATA_FILE.read_text())[0]
        self.assertEqual(updated["deployment"], "Pending")
        self.assertEqual(updated["status"], "Success")
        self.assertTrue(updated["completed"])


if __name__ == "__main__":
    unittest.main()
