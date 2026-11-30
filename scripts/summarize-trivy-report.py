#!/usr/bin/env python3
"""Write a secret-safe Trivy severity summary and enforce a severity gate."""
import argparse
import json
from collections import Counter
from pathlib import Path


def summarize(source: Path) -> dict:
    document = json.loads(source.read_text(encoding="utf-8"))
    counts: Counter[str] = Counter()
    for result in document.get("Results") or []:
        for collection in ("Vulnerabilities", "Misconfigurations", "Secrets", "Licenses"):
            for finding in result.get(collection) or []:
                counts[str(finding.get("Severity", "UNKNOWN")).upper()] += 1
    return {
        "schema": "hybridops.trivy-summary.v1",
        "artifact_type": document.get("ArtifactType", "unknown"),
        "finding_counts_by_severity": dict(sorted(counts.items())),
        "policy_failed": any(counts[severity] > 0 for severity in ("HIGH", "CRITICAL")),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    report = summarize(args.source)
    args.destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, sort_keys=True))
    return 1 if report["policy_failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
