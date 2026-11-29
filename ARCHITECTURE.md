# 🏛️ EdgePulse Architecture & Technical Specifications

This document outlines the detailed system architecture, component contracts, networking topologies, and DevOps decisions implemented in the **EdgePulse** platform.

---

## 1. Architectural Philosophy: Edge vs. Cloud Tiering

In real-world Internet of Things (IoT) and Industrial 4.0 applications, streaming high-frequency raw telemetry (e.g., thousands of readings per second) directly to a centralized cloud incurs severe network latency, excessive bandwidth costs, and single points of failure.

**EdgePulse employs a two-tier edge computing paradigm:**
1. **Edge Tier (Namespace: `edge`):**
   - Placed close to the physical sensors.
   - Responsible for ingesting raw data via MQTT, validating payloads, filtering noise, and evaluating critical safety thresholds in sub-milliseconds.
   - Emits alerts immediately at the edge and forwards lightweight, normalized telemetry to the cloud.
2. **Cloud Tier (Namespace: `cloud`):**
   - Centralized analytics, historical persistence, API serving, and user presentation.
   - Insulated from high-frequency sensor broadcast storms.

---

## 2. Microservice Components

### A. IoT Sensor Simulator (`apps/iot_simulator`)
- **Language / Runtime:** Python 3.12 (slim) + `paho-mqtt`.
- **Sensors Simulated:**
  - `sensor-env-01` (Zone A, Factory Floor) - Baseline: 24.0°C, 52% RH.
  - `sensor-env-02` (Zone A, Cold Storage) - Baseline: 4.0°C, 80% RH.
  - `sensor-env-03` (Zone B, Server Room) - Baseline: 22.0°C, 45% RH.
  - `sensor-env-04` (Zone B, Warehouse) - Baseline: 28.0°C, 60% RH.
- **Message Payload:**
  ```json
  {
    "event_id": "b61f41d0-a527-4f52-88b2-4c7fd0636ad0",
    "sensor_id": "sensor-env-01",
    "zone": "zone-a",
    "location": "Factory Floor",
    "temperature": 40.57,
    "humidity": 86.29,
    "timestamp": "2026-11-17T08:21:53.216336+00:00",
    "status": "ANOMALY"
  }
  ```
- **Anomaly Injection:** 25-30% stochastic anomaly generation inducing temperature spikes (>35°C or >40°C) and humidity saturation (>75%).

### B. Mosquitto MQTT Broker (`mosquitto`)
- Lightweight MQTT v3.1.1/5.0 broker container running on port 1883.
- Internal ClusterIP service: `mosquitto.edge.svc.cluster.local:1883`.
- Decouples sensor publishers from edge consumers.

### C. Edge Stream Processor (`apps/edge_processor`)
- Subscribes to topic `edgepulse/telemetry`.
- Validates JSON structure, verifies required fields.
- **Threshold Alerts:**
  - Temp > 40.0°C: `CRITICAL` alert.
  - Temp > 35.0°C: `WARNING` alert.
  - Humidity > 75.0%: `WARNING` moisture alert.
- Dispatches HTTP POST to Cloud API `/api/v1/telemetry` and `/api/v1/alerts`.
- Scheduled strictly on edge worker nodes via `nodeSelector: edge-role: edge`.

### D. Edge Node Agent DaemonSet (`apps/edge_agent`)
- Deployed as a Kubernetes `DaemonSet`.
- Runs on every node matching `edge-role: edge`.
- Uses the **Kubernetes Downward API** to query host node metadata:
  ```yaml
  env:
    - name: NODE_NAME
      valueFrom:
        fieldRef:
          fieldPath: spec.nodeName
    - name: POD_NAME
      valueFrom:
        fieldRef:
          fieldPath: metadata.name
    - name: HOST_IP
      valueFrom:
        fieldRef:
          fieldPath: status.hostIP
  ```
- Sends heartbeats every 5 seconds with CPU and Memory resource telemetry to the Cloud API (`/api/v1/nodes/heartbeat`).

### E. Cloud Ingestion API & Persistence (`apps/cloud_api`)
- Built with FastAPI for async high-throughput ingestion.
- **Database Schema:**
  - `telemetry`: Stores incoming readings. `event_id` is indexed and enforced `UNIQUE` to ensure idempotency.
  - `alerts`: Stores incident logs with alert type, severity, threshold, and metric value.
  - `nodes`: Tracks edge nodes, last heartbeat time, and dynamic status (`ONLINE` vs `OFFLINE` if no heartbeat for > 20s).
  - `activity_log`: High-level audit feed for all pipeline operations.
- Backed by Kubernetes `PersistentVolumeClaim` (`cloud-api-pvc`) to persist SQLite database across pod restarts.

### F. Dark Cyber-Edge Web Dashboard
- Served statically from FastAPI at `/`.
- Polling cycle: 2.5s against `/api/v1/summary`.
- Zero external CDN dependencies (uses local SVG and modern CSS variables).
- Visual elements:
  - 4 KPI metric summary cards.
  - Live sensor tiles with temperature/humidity indicators and anomaly flags.
  - Edge worker infrastructure panel with CPU/Memory usage meters.
  - Incidents & alerts feed with severity badges.
  - Live terminal activity log.

---

## 3. Kubernetes Namespace & Scheduling Strategy

| Resource | Namespace | Workload Type | Scheduling Constraint |
| :--- | :--- | :--- | :--- |
| `cloud-api` | `cloud` | Deployment (1 replica) | Default scheduler |
| `cloud-api-pvc` | `cloud` | PersistentVolumeClaim | Local path storage class |
| `mosquitto` | `edge` | Deployment (1 replica) | `edge-role: edge` |
| `edge-processor` | `edge` | Deployment (1 replica) | `edge-role: edge` |
| `edge-agent` | `edge` | DaemonSet (1 per node) | `edge-role: edge` |
| `iot-simulator` | `edge` | Deployment (1 replica) | `edge-role: edge` |

Cross-namespace communication is enabled via standard Kubernetes CoreDNS:
- Edge workloads reach Cloud API via `http://cloud-api.cloud.svc.cluster.local:8000`.
- Edge workloads reach MQTT via `mosquitto.edge.svc.cluster.local:1883`.

---

## 4. Ansible Automation Architecture

Ansible acts as the orchestrator running on the controller machine (`localhost`):
1. **Dynamic Node Discovery:** Queries `kubectl` for all worker nodes excluding control planes.
2. **Metadata Labeling:** Idempotently applies:
   - `edge-role=edge`
   - `edge-zone=zone-a` (or `zone-b`)
   - `edge-device-type=simulated-raspberry-pi`
3. **Cluster Ingestion:** Imports locally built Docker images directly into K3d's containerd image store.
4. **Declarative State Enforcement:** Applies all YAML manifests and asserts readiness conditions with `kubectl rollout status`.
