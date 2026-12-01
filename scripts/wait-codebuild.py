"""Wait for the isolated CodeBuild job and fail the Jenkins stage on AWS failure."""
import subprocess
import sys
import time


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: wait-codebuild.py BUILD_ID AWS_REGION")
    build_id, region = sys.argv[1:]
    deadline = time.monotonic() + 2700
    while time.monotonic() < deadline:
        result = subprocess.run(
            ["aws", "codebuild", "batch-get-builds", "--ids", build_id,
             "--query", "builds[0].buildStatus", "--output", "text", "--region", region],
            capture_output=True, text=True,
        )
        if result.returncode:
            raise SystemExit("Could not read CodeBuild status. Check Jenkins AWS permissions.")
        status = result.stdout.strip()
        if status == "SUCCEEDED":
            print("CodeBuild succeeded.")
            return
        if status in {"FAILED", "FAULT", "STOPPED", "TIMED_OUT"}:
            raise SystemExit("CodeBuild failed. Review the build log in AWS CloudWatch.")
        if status not in {"IN_PROGRESS", "QUEUED"}:
            raise SystemExit("CodeBuild returned an unexpected status.")
        time.sleep(10)
    raise SystemExit("Timed out waiting for CodeBuild.")


if __name__ == "__main__":
    main()
