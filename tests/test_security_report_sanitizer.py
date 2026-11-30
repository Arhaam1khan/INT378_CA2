import json
import tempfile
import unittest
from pathlib import Path

from scripts.summarize_trivy_report import summarize


class TrivySummaryTests(unittest.TestCase):
    def test_summary_contains_counts_but_not_finding_values_or_paths(self):
        source_data = {
            "ArtifactType": "filesystem",
            "Results": [{
                "Target": "private/app/config.py",
                "Secrets": [{
                    "Severity": "HIGH",
                    "RuleID": "generic-secret",
                    "Match": "EXAMPLE_PRIVATE_SECRET_VALUE",
                    "Code": {"Lines": [{"Content": "token=EXAMPLE_PRIVATE_SECRET_VALUE"}]},
                }],
                "Vulnerabilities": [{"Severity": "CRITICAL", "VulnerabilityID": "CVE-EXAMPLE"}],
            }],
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            path.write_text(json.dumps(source_data), encoding="utf-8")
            result = summarize(path)
        rendered = json.dumps(result)
        self.assertNotIn("EXAMPLE_PRIVATE_SECRET_VALUE", rendered)
        self.assertNotIn("private/app", rendered)
        self.assertEqual(result["finding_counts_by_severity"], {"CRITICAL": 1, "HIGH": 1})
        self.assertTrue(result["policy_failed"])

    def test_empty_report_passes_policy_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            path.write_text(json.dumps({"Results": []}), encoding="utf-8")
            result = summarize(path)
        self.assertFalse(result["policy_failed"])
        self.assertEqual(result["finding_counts_by_severity"], {})


if __name__ == "__main__":
    unittest.main()
