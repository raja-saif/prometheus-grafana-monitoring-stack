#!/usr/bin/env bash
# Simple load-generator that hits the python-app to populate metrics.
# Usage: ./scripts/generate_load.sh [duration_seconds]
set -euo pipefail

BASE_URL="${BASE_URL:-http://localhost:8000}"
DURATION="${1:-60}"
END=$((SECONDS + DURATION))

echo "Generating load against ${BASE_URL} for ${DURATION}s..."
while [ $SECONDS -lt $END ]; do
  for path in / /work /slow /work /health; do
    curl -s -o /dev/null -w "%{http_code} ${path}\n" "${BASE_URL}${path}" || true
  done
  # occasional 5xx
  curl -s -o /dev/null -w "%{http_code} /error\n" "${BASE_URL}/error" || true
  sleep 0.2
done

echo "Done."
