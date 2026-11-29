# 🎬 EdgePulse PBL Demonstration Script

This script provides a structured, professional 5 to 7-minute demonstration walkthrough for project evaluation, practical exams, and technical reviews.

---

## ⏱️ Demonstration Timeline (5–7 Minutes)

- **Minute 1: Introduction & Architecture Overview**
- **Minute 2: Infrastructure & Ansible Automation Verification**
- **Minute 3: Live Web Dashboard & Telemetry Stream**
- **Minute 4: Edge Processing & Alert Thresholds**
- **Minute 5: Kubernetes Self-Healing & Fault Tolerance Test**
- **Minute 6: Q&A and Conclusion**

---

## 🎙️ Step-by-Step Presentation Walkthrough

### Part 1: Introduction & Architecture Overview (1 Minute)
> **What to Say:**
> *"Good morning/afternoon, examiners. Today I am presenting EdgePulse, an Edge Computing DevOps Platform for Smart IoT Monitoring. In industrial IoT systems, thousands of sensors emit high-velocity data. Sending all raw data directly to the cloud causes latency bottlenecks and bandwidth strain. EdgePulse implements a two-tier edge computing architecture where lightweight edge nodes validate, filter, and alert on sensor data locally, while forwarding processed telemetry and heartbeats to a centralized Cloud API."*

---

### Part 2: Infrastructure & Ansible Automation (1 Minute)
> **What to Say:**
> *"To simulate edge hardware without physical Raspberry Pis, we use K3d to create a multi-node Kubernetes cluster with one control-plane and two worker nodes representing edge devices. We automated our entire infrastructure using Ansible."*

**Run Command:**
```bash
kubectl get nodes -o wide -L edge-role,edge-zone,edge-device-type
```

**What to Point Out:**
- Point out the 3 nodes: `k3d-edgepulse-server-0` (control plane), `k3d-edgepulse-agent-0` (worker in `zone-a`), and `k3d-edgepulse-agent-1` (worker in `zone-b`).
- Show the metadata labels applied by Ansible: `edge-role=edge`, `edge-device-type=simulated-raspberry-pi`.
- Explain: *"Our Ansible playbook automatically discovered these worker nodes and labeled them idempotently, ensuring edge workloads are strictly scheduled on edge-capable nodes."*

---

### Part 3: Live Web Dashboard & Telemetry Stream (1.5 Minutes)
> **What to Say:**
> *"Now let's look at the operational dashboard, which reflects real backend state with continuous 2.5-second auto-refresh."*

**Open Browser:** `http://localhost:8000`

**What to Point Out:**
1. **Top KPI Bar:** Point to *Total Readings*, *Active Sensors (4)*, *Edge Worker Nodes (2/2)*, and *Active Alerts*.
2. **Sensor Fleet Grid:** Point to the 4 sensors:
   - `sensor-env-01` (Factory Floor)
   - `sensor-env-02` (Cold Storage)
   - `sensor-env-03` (Server Room)
   - `sensor-env-04` (Warehouse)
   Show how temperatures and humidities update live.
3. **Edge Worker Panel:** Point to `k3d-edgepulse-agent-0` and `k3d-edgepulse-agent-1`.
   Explain: *"These nodes are running our Edge Node Agent as a Kubernetes DaemonSet. Every 5 seconds, each agent uses the Kubernetes Downward API to identify its host node, gather CPU and memory telemetry, and send a heartbeat to the Cloud API."*

---

### Part 4: Edge Alerting Logic (1 Minute)
> **What to Say:**
> *"Our Edge Processor subscribes to the MQTT broker and enforces safety thresholds locally at the edge. When temperature exceeds 35°C, it triggers a Warning alert; when it exceeds 40°C, it triggers a Critical alert. Humidity above 75% triggers a moisture alert."*

**What to Point Out:**
- Point to the **Edge Alerts & Incidents** panel on the dashboard.
- Show the Critical and Warning pills updating in real-time.
- Point to the **Live Edge Pipeline Activity** log showing the timestamped ingestion events.

---

### Part 5: Kubernetes Fault Tolerance & Self-Healing Test (1.5 Minutes)
> **What to Say:**
> *"A hallmark of DevOps and cloud-native engineering is self-healing. I will now simulate a sudden crash of our Edge Processor pod to prove how Kubernetes automatically restores service without operator intervention."*

**Run Command:**
```bash
# 1. Show existing edge pods
kubectl get pods -n edge

# 2. Delete the edge-processor pod
kubectl delete pod -n edge -l app=edge-processor

# 3. Observe instant recreation
kubectl get pods -n edge -l app=edge-processor
```

**What to Point Out:**
- Show that the pod was deleted and within 2-3 seconds, a replacement pod was spawned with `Status: Running`.
- Return to the browser dashboard at `http://localhost:8000` to show that the telemetry stream continued seamlessly without data loss or service degradation.

---

### Part 6: Conclusion (30 Seconds)
> **What to Say:**
> *"In summary, EdgePulse delivers a complete, reproducible DevOps lifecycle: containerization with Docker, publish-subscribe messaging with Mosquitto MQTT, multi-node clustering with K3d, declarative orchestration with Kubernetes Deployments and DaemonSets, Infrastructure as Code with Ansible, and real-time observability through our modern Web Dashboard. Thank you, I am now ready for questions."*
