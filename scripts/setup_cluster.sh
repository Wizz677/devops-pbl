#!/usr/bin/env bash
set -e

CLUSTER_NAME="edgepulse"

echo "=== Creating K3d Cluster: ${CLUSTER_NAME} ==="
if k3d cluster list | grep -q "${CLUSTER_NAME}"; then
    echo "Cluster '${CLUSTER_NAME}' already exists."
else
    k3d cluster create "${CLUSTER_NAME}" --servers 1 --agents 2 --wait
    echo "Cluster '${CLUSTER_NAME}' created successfully with 1 server and 2 agents."
fi

kubectl get nodes -o wide
