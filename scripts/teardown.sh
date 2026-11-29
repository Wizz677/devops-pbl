#!/usr/bin/env bash
set -e

echo "=== Tearing Down EdgePulse Platform ==="
echo "Stopping Docker Compose containers if running..."
docker compose down -v 2>/dev/null || true

echo "Deleting K3d Cluster 'edgepulse'..."
k3d cluster delete edgepulse 2>/dev/null || true

echo "EdgePulse environment cleaned up."
