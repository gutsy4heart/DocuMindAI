#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
# Trivy 0.69.3. Mount the project read-only and keep reports out of the checkout.
scanner=aquasec/trivy@sha256:bcc376de8d77cfe086a917230e818dc9f8528e3c852f7b1aff648949b6258d1c
docker run --rm -v "$PWD:/src:ro" "$scanner" fs --no-progress --skip-version-check \
  --skip-dirs /src/.venv --skip-dirs /src/frontend/node_modules --skip-dirs /src/frontend/dist \
  --skip-dirs /src/graphify-out --skip-dirs /src/private_learning --skip-dirs /src/.git \
  --scanners vuln,secret --severity HIGH,CRITICAL --exit-code 1 /src
