"""Parameter validation shared by Jenkins and unit tests."""
from __future__ import annotations

import re
from urllib.parse import urlsplit

ALLOWED_REPOSITORY_PATHS = {"/Arhaam1khan/portfolio", "/Arhaam1khan/portfolio.git"}
BRANCH_PATTERN = re.compile(r"^[A-Za-z0-9._/-]{1,100}$")
REGISTRY_PATTERN = re.compile(r"^docker\.io/[a-z0-9][a-z0-9_.-]{0,99}/[a-z0-9][a-z0-9_.-]{0,99}$")


def validate_submission(repository_url: str, git_ref: str, publish_image: bool,
                        registry_image: str) -> None:
    try:
        parsed = urlsplit(repository_url)
        port = parsed.port
    except ValueError as exc:
        raise ValueError("Repository URL is malformed") from exc
    if (parsed.scheme != "https" or parsed.hostname != "github.com" or port is not None
            or parsed.username is not None or parsed.password is not None
            or parsed.query or parsed.fragment or parsed.path not in ALLOWED_REPOSITORY_PATHS):
        raise ValueError("Repository is not the allowlisted HTTPS GitHub portfolio")
    if not BRANCH_PATTERN.fullmatch(git_ref) or ".." in git_ref:
        raise ValueError("Branch or tag is invalid")
    if publish_image and not REGISTRY_PATTERN.fullmatch(registry_image):
        raise ValueError("Registry image must be docker.io/namespace/repository")


if __name__ == "__main__":
    import os
    try:
        validate_submission(
            os.getenv("REPOSITORY_URL", ""),
            os.getenv("GIT_REF", ""),
            os.getenv("PUBLISH_IMAGE", "false").lower() == "true",
            os.getenv("REGISTRY_IMAGE", ""),
        )
    except ValueError as exc:
        print(f"input_validation_failed: {exc}")
        raise SystemExit(1)
    print("input_validation_passed")
