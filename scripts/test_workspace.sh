#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
project="documind-workspace-$(date +%s)-$$"
override=$(mktemp)
cat > "$override" <<EOF
x-test-app: &test-app
  image: $project:local
  env_file: !reset []
  environment:
    AI_MODE: demo
    DOCUMIND_DEBUG: "true"
services:
  db:
    ports: !reset []
  redis:
    ports: !reset []
  migrate: *test-app
  ai: *test-app
  backend: *test-app
  frontend:
    ports: !override ["127.0.0.1::80"]
EOF
compose() {
    docker compose -p "$project" -f docker-compose.yml -f "$override" "$@"
}
cleanup() {
    compose down --volumes --remove-orphans
    docker image rm "$project:local" "$project-frontend" >/dev/null 2>&1 || true
    rm -f "$override"
}
trap cleanup EXIT
compose up -d --build --wait frontend
compose exec -T backend python - < scripts/check_rls.py
base_url="http://$(compose port frontend 80)"
(cd frontend && WORKSPACE_URL="$base_url" npx playwright test --config workspace.config.ts)
