"""Private Flask dashboard that submits builds to Jenkins."""
from __future__ import annotations

import hmac
import base64
import json
import os
import secrets
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path

from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from hybridops.validation import validate_branch, validate_repository_url

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "")
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "false").lower() == "true",
    MAX_CONTENT_LENGTH=16 * 1024,
)
DATA_FILE = Path(os.environ.get("DEPLOYMENTS_FILE", "data/deployments.json"))
LOCK = threading.Lock()


def deployments() -> list[dict]:
    try:
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_deployments(items: list[dict]) -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=DATA_FILE.parent, prefix="deployments-")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as output:
            json.dump(items[:20], output, indent=2)
        os.replace(temporary, DATA_FILE)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def login_required(function):
    @wraps(function)
    def wrapped(*args, **kwargs):
        if not session.get("logged_in"):
            if request.path.startswith("/api/"):
                return jsonify(error="Login required"), 401
            return redirect(url_for("index"))
        return function(*args, **kwargs)
    return wrapped


def csrf_valid() -> bool:
    expected = session.get("csrf", "")
    supplied = request.form.get("csrf", "")
    return bool(expected and supplied) and hmac.compare_digest(expected, supplied)


def jenkins_request(path: str, data: bytes | None = None, headers: dict | None = None):
    base = os.environ.get("JENKINS_URL", "").rstrip("/")
    user = os.environ.get("JENKINS_USER", "")
    token = os.environ.get("JENKINS_API_TOKEN", "")
    if not all((base, user, token)):
        raise RuntimeError("Jenkins connection is not configured.")
    auth = (user + ":" + token).encode()
    request_headers = {"Authorization": "Basic " + base64.b64encode(auth).decode()}
    request_headers.update(headers or {})
    req = urllib.request.Request(base + path, data=data, headers=request_headers)
    try:
        return urllib.request.urlopen(req, timeout=15)
    except urllib.error.HTTPError as exc:
        if exc.code not in (403,):
            raise RuntimeError("Jenkins rejected the deployment request.") from exc
        crumb_req = urllib.request.Request(base + "/crumbIssuer/api/json", headers=request_headers)
        crumb = json.load(urllib.request.urlopen(crumb_req, timeout=10))
        request_headers[crumb["crumbRequestField"]] = crumb["crumb"]
        return urllib.request.urlopen(urllib.request.Request(base + path, data=data, headers=request_headers), timeout=15)


@app.route("/", methods=["GET", "POST"])
def index():
    error = ""
    record = None
    if request.method == "POST":
        if not csrf_valid():
            error = "The form expired. Refresh and try again."
        elif request.form.get("action") == "logout":
            session.clear()
            return redirect(url_for("index"))
        elif not session.get("logged_in"):
            password = os.environ.get("DASHBOARD_PASSWORD", "")
            submitted = request.form.get("password", "")
            if password and hmac.compare_digest(submitted, password):
                session["logged_in"] = True
                session["csrf"] = secrets.token_urlsafe(24)
                return redirect(url_for("index"))
            error = "Login failed. Check the dashboard password."
        elif not error:
            try:
                repository = validate_repository_url(request.form.get("repository", ""))
                branch = validate_branch(request.form.get("branch", ""))
                if request.form.get("cost_ack") != "yes":
                    raise ValueError("Confirm that an AWS deployment can incur charges.")
                record = {
                    "id": secrets.token_hex(8), "application": repository.rstrip("/").split("/")[-1].removesuffix(".git"),
                    "repository": repository, "branch": branch or "default branch", "framework": "Pending",
                    "infrastructure": "Pending", "stage": "Queued",
                    "build": "Pending", "security": "Pending", "image": "Pending",
                    "deployment": "Pending", "url": "", "status": "Running", "error": "",
                    "timestamp": datetime.now(timezone.utc).isoformat(), "completed": "",
                }
                with LOCK:
                    current = deployments()
                    if any(item.get("status") == "Running" for item in current):
                        raise ValueError("A deployment is already running. Wait for it to finish before starting another.")
                    items = [record, *current]
                    save_deployments(items)
                query = urllib.parse.urlencode({
                    "DEPLOYMENT_ID": record["id"], "REPOSITORY_URL": repository,
                    "GIT_REF": branch,
                })
                jenkins_request("/job/hybridops-deploy/buildWithParameters?" + query, data=b"")
                return redirect(url_for("index", submitted=record["id"]))
            except (ValueError, RuntimeError, urllib.error.URLError, OSError) as exc:
                error = str(exc) if isinstance(exc, ValueError) else "Could not reach Jenkins. Check the Jenkins URL and credentials."
                if record:
                    with LOCK:
                        items = deployments()
                        for item in items:
                            if item["id"] == record["id"]:
                                item.update(status="Failed", stage="Jenkins trigger failed", error=error,
                                            completed=datetime.now(timezone.utc).isoformat())
                                save_deployments(items)
                                break
    if request.method == "GET" and not session.get("csrf"):
        session["csrf"] = secrets.token_urlsafe(24)
    if not app.secret_key or not os.environ.get("DASHBOARD_PASSWORD"):
        error = "Dashboard setup is incomplete. Set FLASK_SECRET_KEY and DASHBOARD_PASSWORD."
    return render_template("index.html", logged_in=session.get("logged_in", False), csrf=session.get("csrf", ""),
                           items=deployments() if session.get("logged_in") else [], error=error,
                           submitted=request.args.get("submitted", ""))


@app.get("/api/deployments")
@login_required
def api_deployments():
    return jsonify(deployments())


@app.post("/api/update")
def update_status():
    expected = os.environ.get("JENKINS_CALLBACK_TOKEN", "")
    supplied = request.headers.get("Authorization", "").removeprefix("Bearer ")
    if not expected or not hmac.compare_digest(expected, supplied):
        return jsonify(error="Unauthorized"), 401
    payload = request.get_json(silent=True) or {}
    deployment_id = payload.get("id", "")
    allowed = {"stage", "branch", "framework", "infrastructure", "build", "security", "image", "deployment", "url", "status", "error"}
    with LOCK:
        items = deployments()
        for item in items:
            if item["id"] == deployment_id:
                for key in allowed:
                    if isinstance(payload.get(key), str):
                        item[key] = payload[key][:1000]
                if item.get("status") in {"Success", "Failed"}:
                    item["completed"] = datetime.now(timezone.utc).isoformat()
                save_deployments(items)
                return jsonify(ok=True)
    return jsonify(error="Deployment not found"), 404


if __name__ == "__main__":
    if not app.secret_key or not os.environ.get("DASHBOARD_PASSWORD"):
        raise SystemExit("Set FLASK_SECRET_KEY and DASHBOARD_PASSWORD before starting.")
    app.run(host=os.environ.get("BIND_ADDRESS", "127.0.0.1"),
            port=int(os.environ.get("PORT", "8080")), debug=False)
