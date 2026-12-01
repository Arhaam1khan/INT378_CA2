"""Send a short, authenticated status update from Jenkins to Flask."""
import json
import os
import sys
import urllib.error
import urllib.request


def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: dashboard_update.py DEPLOYMENT_ID key=value ...")
    fields = {}
    for value in sys.argv[2:]:
        key, separator, content = value.partition("=")
        if not separator:
            raise SystemExit("invalid status field")
        fields[key] = content
    payload = json.dumps({"id": sys.argv[1], **fields}).encode()
    request = urllib.request.Request(
        os.environ["DASHBOARD_CALLBACK_URL"].rstrip("/") + "/api/update",
        data=payload,
        headers={"Authorization": "Bearer " + os.environ["DASHBOARD_CALLBACK_TOKEN"],
                 "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            if response.status != 200:
                raise SystemExit("dashboard update failed")
    except (urllib.error.URLError, KeyError):
        raise SystemExit("dashboard update failed")


if __name__ == "__main__":
    main()
