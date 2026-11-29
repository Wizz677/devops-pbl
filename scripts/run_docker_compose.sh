#!/usr/bin/env bash
set -e

echo "=== Building and Starting EdgePulse with Docker Compose ==="
docker compose build
docker compose up -d

echo "=== Service Status ==="
docker compose ps

echo "=== Waiting for Cloud API Health ==="
for i in {1..15}; do
    if curl -s http://localhost:8000/api/v1/health | grep -q "HEALTHY"; then
        echo "EdgePulse is live at http://localhost:8000"
        break
    fi
    sleep 2
done
