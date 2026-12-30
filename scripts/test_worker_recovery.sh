#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
project="documind-recovery-$(date +%s)-$$"
override=$(mktemp)
cat > "$override" <<EOF
services:
  db:
    ports: !reset []
  redis:
    ports: !reset []
  migrate:
    image: $project:local
    env_file: !reset []
    environment:
      AI_MODE: demo
      TEST_WORKER_URL: postgresql://documind_runtime:local-runtime-only@db:5432/documind
EOF
compose() {
    docker compose -p "$project" -f docker-compose.yml -f "$override" "$@"
}
cleanup() {
    compose down --volumes --remove-orphans
    docker image rm "$project:local" >/dev/null 2>&1 || true
    rm -f "$override"
}
trap cleanup EXIT
compose up -d --wait db redis
compose run --rm -T --build --no-deps migrate
compose run --rm -T --no-deps migrate python - < scripts/check_worker_recovery.py
