"""Start an isolated CodeBuild build with validated repository parameters."""
import json
import re
import subprocess
import sys
from hybridops.validation import validate_branch, validate_repository_url


def main():
    if len(sys.argv) != 6:
        raise SystemExit("usage: start-codebuild.py REPOSITORY BRANCH DEPLOYMENT_ID REGION PROJECT")
    repository, branch, deployment_id, region, project = sys.argv[1:]
    repository = validate_repository_url(repository)
    branch = validate_branch(branch)
    if not branch or not re.fullmatch(r"[a-f0-9]{16}", deployment_id):
        raise SystemExit("Invalid branch or deployment ID.")
    environment = json.dumps([
        {"name": "DEPLOYMENT_ID", "value": deployment_id, "type": "PLAINTEXT"},
        {"name": "REPOSITORY_URL", "value": repository, "type": "PLAINTEXT"},
        {"name": "GIT_REF", "value": branch, "type": "PLAINTEXT"},
    ])
    command = ["aws", "codebuild", "start-build", "--project-name", project,
               "--environment-variables-override", environment, "--region", region,
               "--query", "build.id", "--output", "text"]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise SystemExit("CodeBuild could not start. Check Jenkins AWS permissions and Terraform setup.")
    print(result.stdout.strip())


if __name__ == "__main__":
    main()
