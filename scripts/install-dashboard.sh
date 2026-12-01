#!/usr/bin/env bash
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Run this installer with sudo." >&2
  exit 1
fi

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP_DIR=/opt/hybridops-dashboard
ENV_DIR=/etc/hybridops
ENV_FILE="$ENV_DIR/dashboard.env"

id hybridops >/dev/null 2>&1 || useradd --system --home-dir "$APP_DIR" --shell /usr/sbin/nologin hybridops
install -d -o root -g hybridops -m 0750 "$APP_DIR" "$APP_DIR/hybridops" "$APP_DIR/templates" "$APP_DIR/static"
install -d -o root -g root -m 0755 "$ENV_DIR"
install -m 0644 "$SOURCE_DIR/app.py" "$APP_DIR/app.py"
install -m 0644 "$SOURCE_DIR/hybridops/validation.py" "$APP_DIR/hybridops/validation.py"
install -m 0644 "$SOURCE_DIR/hybridops/__init__.py" "$APP_DIR/hybridops/__init__.py"
install -m 0644 "$SOURCE_DIR/templates/index.html" "$APP_DIR/templates/index.html"
install -m 0644 "$SOURCE_DIR/static/style.css" "$APP_DIR/static/style.css"
install -m 0644 "$SOURCE_DIR/static/app.js" "$APP_DIR/static/app.js"
install -m 0644 "$SOURCE_DIR/requirements.txt" "$APP_DIR/requirements.txt"
python3 -m venv "$APP_DIR/venv"
"$APP_DIR/venv/bin/pip" install --requirement "$APP_DIR/requirements.txt"

if [ ! -e "$ENV_FILE" ]; then
  FLASK_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
  DASH_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
  CALLBACK_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
  cat > "$ENV_FILE" <<EOF
FLASK_SECRET_KEY=$FLASK_KEY
DASHBOARD_PASSWORD=$DASH_PASSWORD
JENKINS_URL=http://jenkins-private-address:8080
JENKINS_USER=configure-dashboard-user
JENKINS_API_TOKEN=configure-in-Jenkins
JENKINS_CALLBACK_TOKEN=$CALLBACK_TOKEN
BIND_ADDRESS=127.0.0.1
PORT=8080
COOKIE_SECURE=false
EOF
  chmod 0600 "$ENV_FILE"
  echo "Created protected configuration at $ENV_FILE. Read its generated dashboard password and callback token locally as root."
fi

install -m 0644 "$SOURCE_DIR/systemd/hybridops-dashboard.service" /etc/systemd/system/hybridops-dashboard.service
systemctl daemon-reload
systemctl enable --now hybridops-dashboard.service
systemctl --no-pager --full status hybridops-dashboard.service
