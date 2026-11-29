#!/usr/bin/env bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$DIR"

echo "=== 1. Building Local Docker Images ==="
docker compose build

echo "=== 2. Configuring Edge Nodes via Ansible ==="
.venv/bin/ansible-playbook -i ansible/inventory.ini ansible/configure-edge-nodes.yml

echo "=== 3. Deploying EdgePulse Platform to K3d Cluster via Ansible ==="
.venv/bin/ansible-playbook -i ansible/inventory.ini ansible/deploy-platform.yml

echo "=== 4. Deployment Verification Complete ==="
kubectl get pods -n cloud -o wide
kubectl get pods -n edge -o wide
