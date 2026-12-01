"""Small, fail-closed validation helpers for dashboard submissions."""
from __future__ import annotations

import re
from urllib.parse import urlsplit

BRANCH_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,99}$")


def validate_repository_url(value: str) -> str:
    """Return the canonical GitHub clone URL or raise ValueError."""
    try:
        parsed = urlsplit(value.strip())
        if parsed.port is not None:
            raise ValueError
    except ValueError as exc:
        raise ValueError("Enter a valid HTTPS GitHub repository URL.") from exc
    parts = parsed.path.strip("/").split("/")
    if (parsed.scheme != "https" or parsed.hostname != "github.com" or
            parsed.username or parsed.password or parsed.query or parsed.fragment or
            len(parts) != 2 or not all(parts) or not re.fullmatch(r"[A-Za-z0-9_.-]+", parts[0]) or
            not re.fullmatch(r"[A-Za-z0-9_.-]+", parts[1].removesuffix(".git"))):
        raise ValueError("Use a public repository URL in the form https://github.com/owner/repository.")
    return f"https://github.com/{parts[0]}/{parts[1].removesuffix('.git')}.git"


def validate_branch(value: str) -> str:
    value = value.strip()
    if not value:
        return ""
    if value.startswith("-") or ".." in value or "//" in value or not BRANCH_PATTERN.fullmatch(value):
        raise ValueError("Branch name contains unsupported characters.")
    return value


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 4:
        raise SystemExit("usage: python -m hybridops.validation REPOSITORY_URL BRANCH DEPLOYMENT_ID")
    try:
        validate_repository_url(sys.argv[1])
        validate_branch(sys.argv[2])
        if not re.fullmatch(r"[a-f0-9]{16}", sys.argv[3]):
            raise ValueError("Deployment ID is invalid.")
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    print("Submission validated.")
