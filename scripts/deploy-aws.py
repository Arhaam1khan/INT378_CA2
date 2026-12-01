"""Deploy, finalize, or roll back an app using AWS Systems Manager."""
import json
import re
import shlex
import subprocess
import sys
import time


def aws(*args, missing_ok=False):
    result = subprocess.run(["aws", *args], capture_output=True, text=True)
    if result.returncode:
        if missing_ok and "InvocationDoesNotExist" in result.stderr:
            return ""
        raise RuntimeError("AWS CLI request failed; check Jenkins AWS permissions and configuration.")
    return result.stdout.strip()


def main():
    if len(sys.argv) != 5:
        raise SystemExit("usage: deploy-aws.py INSTANCE_ID IMAGE_URI AWS_REGION deploy|finalize|rollback")
    instance, image, region, action = sys.argv[1:]
    if not re.fullmatch(r"i-[a-f0-9]+", instance):
        raise SystemExit("Invalid configured EC2 instance ID.")
    if not re.fullmatch(r"[0-9]{12}\.dkr\.ecr\.[a-z0-9-]+\.amazonaws\.com/hybridops-apps:[a-f0-9]{16}", image):
        raise SystemExit("Image is outside the HYBRIDOPS ECR repository.")
    if not re.fullmatch(r"[a-z]{2}(?:-[a-z0-9]+)+-[0-9]", region):
        raise SystemExit("Invalid configured AWS region.")
    if action not in {"deploy", "finalize", "rollback"}:
        raise SystemExit("Invalid deployment action.")

    if action == "deploy":
        commands = f"""#!/bin/bash
set -euo pipefail
REGION={shlex.quote(region)}
IMAGE={shlex.quote(image)}
REGISTRY=${{IMAGE%%/*}}
aws ecr get-login-password --region "$REGION" | docker login --username AWS --password-stdin "$REGISTRY"
docker pull "$IMAGE"
docker rm -f hybridops-previous >/dev/null 2>&1 || true
if docker inspect hybridops-app >/dev/null 2>&1; then
  docker stop hybridops-app >/dev/null
  docker rename hybridops-app hybridops-previous
fi
docker run --name hybridops-app --restart unless-stopped -d -p 80:3000 --log-driver=awslogs --log-opt awslogs-region="$REGION" --log-opt awslogs-group=/hybridops/application --log-opt awslogs-stream=application "$IMAGE"
for attempt in $(seq 1 36); do
  state=$(docker inspect --format '{{{{.State.Health.Status}}}}' hybridops-app 2>/dev/null || echo starting)
  if [ "$state" = healthy ]; then exit 0; fi
  if [ "$state" = unhealthy ]; then break; fi
  sleep 5
done
docker rm -f hybridops-app >/dev/null 2>&1 || true
if docker inspect hybridops-previous >/dev/null 2>&1; then docker rename hybridops-previous hybridops-app; docker start hybridops-app >/dev/null; fi
echo 'Container health check failed.' >&2
exit 1
"""
    elif action == "finalize":
        commands = "docker rm -f hybridops-previous >/dev/null 2>&1 || true"
    else:
        commands = """#!/bin/bash
set -euo pipefail
docker rm -f hybridops-app >/dev/null 2>&1 || true
if docker inspect hybridops-previous >/dev/null 2>&1; then docker rename hybridops-previous hybridops-app; docker start hybridops-app >/dev/null; fi
"""

    response = json.loads(aws(
        "ssm", "send-command", "--instance-ids", instance, "--document-name", "AWS-RunShellScript",
        "--parameters", json.dumps({"commands": [commands]}), "--comment", "HYBRIDOPS " + action,
        "--cloud-watch-output-config", "CloudWatchOutputEnabled=true,CloudWatchLogGroupName=/hybridops/deployments",
        "--region", region,
    ))
    command_id = response["Command"]["CommandId"]
    deadline = time.time() + 360
    while time.time() < deadline:
        status = aws("ssm", "get-command-invocation", "--command-id", command_id,
                     "--instance-id", instance, "--query", "Status", "--output", "text",
                     "--region", region, missing_ok=True)
        if status == "Success":
            break
        if status in {"Cancelled", "TimedOut", "Failed", "Undeliverable", "Terminated"}:
            raise RuntimeError("EC2 command failed. Review the Systems Manager command status.")
        time.sleep(5)
    else:
        raise RuntimeError("Timed out waiting for Systems Manager.")

    if action == "deploy":
        ip = aws("ec2", "describe-instances", "--instance-ids", instance,
                 "--query", "Reservations[0].Instances[0].PublicIpAddress", "--output", "text", "--region", region)
        if not re.fullmatch(r"(?:\d{1,3}\.){3}\d{1,3}", ip):
            raise RuntimeError("The configured EC2 instance has no public IPv4 address.")
        print("http://" + ip)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, KeyError, json.JSONDecodeError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
