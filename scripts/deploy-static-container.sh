#!/usr/bin/env bash
set -Eeuo pipefail

if [[ $# -ne 2 ]]; then
  echo "Usage: $0 IMAGE:TAG HOST_PORT" >&2
  exit 2
fi

image=$1
host_port=$2
container_name=${HYBRIDOPS_CONTAINER_NAME:-hybridops-portfolio}
candidate_name="${container_name}-candidate-${BUILD_NUMBER:-manual}"
previous_name="${container_name}-previous-${BUILD_NUMBER:-manual}"
candidate_port=
previous_exists=false
committed=false
secret_args=()

if [[ ! $host_port =~ ^[0-9]+$ ]] || (( host_port < 1 || host_port > 65535 )); then
  echo "Invalid host port." >&2
  exit 2
fi
if [[ -n ${APP_SECRET_FILE:-} ]]; then
  if [[ ! -f $APP_SECRET_FILE ]]; then
    echo "Configured application secret file is unavailable." >&2
    exit 2
  fi
  secret_args+=(--mount "type=bind,src=$APP_SECRET_FILE,dst=/run/secrets/application-secret,readonly")
fi

rollback() {
  local status=$?
  trap - EXIT INT TERM
  if [[ $committed == false && $previous_exists == true ]]; then
    echo "Deployment failed; restoring previous known-good container." >&2
    docker rm -f "$container_name" >/dev/null 2>&1 || true
    if docker container inspect "$previous_name" >/dev/null 2>&1; then
      docker rename "$previous_name" "$container_name" >/dev/null 2>&1 || true
      docker start "$container_name" >/dev/null 2>&1 || true
      restored=false
      for _ in $(seq 1 15); do
        if curl --fail --silent "http://127.0.0.1:${host_port}/" >/dev/null; then
          restored=true
          break
        fi
        sleep 2
      done
      if [[ $restored != true ]]; then
        echo "Previous container was restarted but its rollback health check failed; operator action is required." >&2
      else
        echo "Previous known-good container restored and healthy." >&2
      fi
    fi
  fi
  docker rm -f "$candidate_name" >/dev/null 2>&1 || true
  return "$status"
}
trap rollback EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

docker image inspect "$image" >/dev/null
docker rm -f "$candidate_name" >/dev/null 2>&1 || true
docker run -d --name "$candidate_name" --restart no --memory=256m --cpus=1.0 \
  -p 127.0.0.1::80 "${secret_args[@]}" "$image" >/dev/null
candidate_port=$(docker inspect --format '{{(index (index .NetworkSettings.Ports "80/tcp") 0).HostPort}}' "$candidate_name")
candidate_ok=false
for _ in $(seq 1 30); do
  if curl --fail --silent --show-error "http://127.0.0.1:$candidate_port/" >/dev/null; then
    candidate_ok=true
    break
  fi
  sleep 2
done
if [[ $candidate_ok != true ]]; then
  echo "Candidate image failed HTTP health verification; the current deployment was not stopped." >&2
  exit 1
fi

if docker container inspect "$container_name" >/dev/null 2>&1; then
  previous_exists=true
  previous_image=$(docker inspect --format '{{.Image}}' "$container_name")
  docker tag "$previous_image" "${container_name}:rollback-${BUILD_NUMBER:-manual}"
  docker stop --time 15 "$container_name" >/dev/null
  docker rename "$container_name" "$previous_name"
fi

docker run -d --name "$container_name" --restart unless-stopped --memory=256m --cpus=1.0 \
  -p "127.0.0.1:${host_port}:80" "${secret_args[@]}" "$image" >/dev/null
production_ok=false
for _ in $(seq 1 30); do
  if curl --fail --silent --show-error "http://127.0.0.1:${host_port}/" >/dev/null; then
    production_ok=true
    break
  fi
  sleep 2
done
if [[ $production_ok != true ]]; then
  echo "Production health check failed; deployment will roll back." >&2
  exit 1
fi

committed=true
if [[ $previous_exists == true ]]; then
  docker rm "$previous_name" >/dev/null 2>&1 || true
fi
docker rm -f "$candidate_name" >/dev/null 2>&1 || true
echo "Deployment healthy at http://127.0.0.1:${host_port}/ using image ${image}."
