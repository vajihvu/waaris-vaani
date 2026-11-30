#!/usr/bin/env bash
# startup_check.sh — verifies the app starts correctly with no .env file.
# Run from the repo root: bash scripts/startup_check.sh
set -euo pipefail

TIMEOUT=60
PORT=3000

echo "==> Startup check: removing .env (if any)"
rm -f .env

echo "==> Stopping any existing containers"
docker compose down -v --remove-orphans 2>/dev/null || true

echo "==> Building and starting containers"
docker compose up --build -d

echo "==> Waiting for /api/health (up to ${TIMEOUT}s)"
for i in $(seq 1 $((TIMEOUT / 2))); do
  if curl -fs "http://localhost:${PORT}/api/health" > /dev/null 2>&1; then
    echo "    Health OK after $((i * 2))s"
    break
  fi
  if [ "$i" -eq "$((TIMEOUT / 2))" ]; then
    echo "ERROR: Health check timed out after ${TIMEOUT}s"
    docker compose logs app
    docker compose down
    exit 1
  fi
  sleep 2
done

echo "==> Checking /api/config has llm_enabled: false"
CONFIG=$(curl -fs "http://localhost:${PORT}/api/config")
echo "    Config: $CONFIG"
if ! echo "$CONFIG" | grep -q '"llm_enabled":false'; then
  echo "ERROR: llm_enabled should be false with no .env"
  docker compose down
  exit 1
fi

echo "==> Checking / serves the React app (not a default server page)"
HTML=$(curl -fs "http://localhost:${PORT}/")
if ! echo "$HTML" | grep -qi '<div id="root"'; then
  echo "ERROR: Root URL did not return the React app HTML"
  echo "Got: $(echo "$HTML" | head -20)"
  docker compose down
  exit 1
fi

echo "==> Startup check PASSED"
docker compose down
