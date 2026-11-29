#!/usr/bin/env bash
set -e

echo "=== Exposing EdgePulse Web Dashboard ==="
echo "Forwarding local port 8000 to cloud-api service in namespace 'cloud'..."
echo "Open your browser at: http://localhost:8000"
kubectl port-forward svc/cloud-api -n cloud 8000:8000
