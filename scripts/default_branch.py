"""Resolve a public repository's default branch without checking out its code."""
import subprocess
import sys

from hybridops.validation import validate_branch, validate_repository_url


def resolve_default_branch(repository: str, runner=subprocess.run) -> str:
    repository = validate_repository_url(repository)
    result = runner(["git", "ls-remote", "--symref", repository, "HEAD"],
                    capture_output=True, text=True, check=False)
    if result.returncode:
        raise ValueError("Could not read the GitHub repository's default branch.")
    for line in result.stdout.splitlines():
        if line.startswith("ref: refs/heads/") and line.endswith("\tHEAD"):
            return validate_branch(line[len("ref: refs/heads/"):-len("\tHEAD")])
    raise ValueError("GitHub did not report a default branch for this repository.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: default_branch.py REPOSITORY_URL")
    try:
        print(resolve_default_branch(sys.argv[1]))
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
