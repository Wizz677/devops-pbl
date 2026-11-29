# ⚡ EdgePulse – Edge Computing DevOps Platform for Smart IoT Monitoring

> **MCA Problem-Based Learning (PBL) Project 39**  
> Complete, production-grade DevOps edge platform demonstrating containerization, Kubernetes orchestration (K3d/K3s), configuration management (Ansible), publish-subscribe messaging (Eclipse Mosquitto MQTT), edge computing, and cloud telemetry analytics with a modern real-time Web Dashboard.

---

## 🌟 Executive Overview & Key Highlights

EdgePulse simulates an industrial IoT edge computing architecture:
1. **Multi-Sensor Edge Fleet:** 4 simulated smart sensors across multiple zones (`zone-a` and `zone-b`) generating environmental metrics (temperature, humidity, anomalies).
2. **Edge Message Broker:** Lightweight, secure Eclipse Mosquitto MQTT broker for low-latency edge messaging.
3. **Edge Stream Processing:** Filtering, threshold validation, and alert generation (Temp > 35°C, Humidity > 75%) before forwarding to cloud.
4. **Edge Node Agent (DaemonSet):** Deployed across all edge worker nodes using Kubernetes Downward API to broadcast continuous node health heartbeats.
5. **Cloud API & Persistence:** FastAPI service backed by SQLite persistent storage with unique event deduplication and REST endpoints.
6. **Glassmorphism Dark-Themed Web Dashboard:** Real-time responsive operations dashboard with live KPI counters, sensor telemetry cards, edge node CPU/memory load meters, alert feed, and pipeline audit log.
7. **Infrastructure as Code & Automation:** 100% automated node provisioning and platform deployment via Ansible.

---

## 📐 Architecture Diagram

```mermaid
flowchart TD
    subgraph IoT_Sensors["Simulated IoT Sensor Fleet (Zone A & B)"]
        S1["sensor-env-01<br/>Factory Floor (Zone A)"]
        S2["sensor-env-02<br/>Cold Storage (Zone A)"]
        S3["sensor-env-03<br/>Server Room (Zone B)"]
        S4["sensor-env-04<br/>Warehouse (Zone B)"]
    end

    subgraph Edge_Tier["Edge Computing Tier (Namespace: edge)"]
        MQTT["Mosquitto MQTT Broker<br/>Port 1883"]
        EP["Edge Processor Pod<br/>(NodeSelector: edge-role=edge)"]
        subgraph DaemonSet["Edge Node Agent (DaemonSet)"]
            EA0["Agent on Node 0<br/>(simulated-raspberry-pi)"]
            EA1["Agent on Node 1<br/>(simulated-raspberry-pi)"]
        end
    end

    subgraph Cloud_Tier["Cloud Analytics Tier (Namespace: cloud)"]
        API["Cloud API (FastAPI)<br/>Port 8000"]
        DB[("SQLite Storage<br/>PVC: cloud-api-pvc")]
        DASH["Web Dashboard<br/>(Real-Time Analytics)"]
    end

    S1 -->|MQTT Publish| MQTT
    S2 -->|MQTT Publish| MQTT
    S3 -->|MQTT Publish| MQTT
    S4 -->|MQTT Publish| MQTT

    MQTT -->|MQTT Subscribe| EP
    EP -->|Validated Telemetry & Alerts HTTP POST| API
    EA0 -->|5s Node Heartbeat HTTP POST| API
    EA1 -->|5s Node Heartbeat HTTP POST| API

    API <-->|Read / Write| DB
    API -->|Serve Static & REST API| DASH
```

---

## 🛠️ Technology Stack

| Domain | Technology | Purpose |
| :--- | :--- | :--- |
| **Edge Hardware Simulation** | K3d / K3s Multi-node Containers | 1 Control Plane + 2 Raspberry Pi Worker Nodes |
| **Edge Orchestration** | Kubernetes 1.36+ | Deployments, Services, ConfigMaps, PVC, DaemonSets |
| **Configuration Management**| Ansible Core 2.21+ | Idempotent node discovery, labeling, and deployment |
| **Messaging Protocol** | Eclipse Mosquitto (MQTT 3.1.1/5.0) | High-throughput, low-overhead edge messaging |
| **Edge & Cloud Runtimes** | Python 3.12 (slim) | Lightweight, cross-platform ARM64/x86 container images |
| **Cloud API & REST** | FastAPI & Uvicorn | Asynchronous ingestion, telemetry deduplication |
| **Database** | SQLite 3 with PVC | Persistent storage with transactional integrity |
| **Frontend Monitoring** | HTML5, CSS3 (Dark Theme), Vanilla JS | Real-time glassmorphism dashboard (no CDN dependency)|
| **Testing** | Pytest, Requests, TestClient | Unit tests, edge logic tests, and E2E integration tests |

---

## 🚀 Quickstart Guide

### Prerequisites
- macOS (Apple Silicon or Intel) or Linux (Ubuntu 22.04+)
- Docker & Docker Compose
- K3d & Kubectl
- Python 3.10+ & Virtualenv

### Option A: Run via Docker Compose (Local Standalone)
To verify the entire microservices pipeline in a lightweight local container network:
```bash
# 1. Start all 5 services
docker compose up -d

# 2. Verify containers are healthy
docker compose ps

# 3. View the dashboard
open http://localhost:8000

# 4. Stop when finished
docker compose down
```

### Option B: Run on Multi-Node Kubernetes with Ansible (Recommended)
This executes the full DevOps workflow on a 3-node simulated edge cluster:

```bash
# Step 1: Create K3d Multi-Node Cluster (1 server + 2 Raspberry Pi worker nodes)
./scripts/setup_cluster.sh

# Step 2: Configure Edge Nodes via Ansible (Node Discovery & Labeling)
.venv/bin/ansible-playbook -i ansible/inventory.ini ansible/configure-edge-nodes.yml

# Step 3: Deploy Platform via Ansible (Builds, Imports images, applies K8s manifests)
.venv/bin/ansible-playbook -i ansible/inventory.ini ansible/deploy-platform.yml

# Step 4: Expose Web Dashboard via Port-Forward
./scripts/port_forward.sh
```
Open **http://localhost:8000** in your browser.

---

## 📊 Live Verification & Endpoints

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `http://localhost:8000/` | `GET` | Web Dashboard UI |
| `http://localhost:8000/api/v1/health` | `GET` | Application health probe |
| `http://localhost:8000/api/v1/summary` | `GET` | Aggregated metrics, sensor states, active nodes, alerts |
| `http://localhost:8000/api/v1/telemetry/latest` | `GET` | Latest 50 ingested telemetry events |
| `http://localhost:8000/api/v1/alerts` | `GET` | Active edge alerts & incidents |
| `http://localhost:8000/api/v1/nodes` | `GET` | Edge node status & heartbeat telemetry |

### Inspecting Kubernetes Pods:
```bash
# View Cloud API in cloud namespace
kubectl get pods -n cloud -o wide

# View Edge services in edge namespace
kubectl get pods -n edge -o wide
```

### Running Automated Test Suite:
```bash
PYTHONPATH=. .venv/bin/pytest tests/
```

---

## 🛡️ Self-Healing Demonstration

To demonstrate Kubernetes self-healing and fault tolerance:
```bash
# 1. Identify current edge-processor pod
kubectl get pods -n edge -l app=edge-processor

# 2. Delete the pod
kubectl delete pod -n edge -l app=edge-processor

# 3. Watch the ReplicaSet automatically recreate a replacement pod within seconds
kubectl get pods -n edge -l app=edge-processor -w
```
The new pod immediately re-subscribes to MQTT and continues processing telemetry without any dashboard interruption.

---

## 🧹 Teardown

To cleanly remove all containers, clusters, and volumes:
```bash
./scripts/teardown.sh
```
