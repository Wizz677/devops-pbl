# 🎓 EdgePulse: Comprehensive Viva Q&A Guide (25 Questions & Answers)

This guide provides beginner-friendly, conceptually thorough answers to the most frequently asked viva and interview questions regarding **EdgePulse**, DevOps, Kubernetes, Ansible, MQTT, and Edge Computing.

---

### Q1: What is Edge Computing, and why is it beneficial for IoT?
**Answer:**  
Edge computing is an architectural paradigm where data processing occurs near the physical source of data generation (the "edge", such as IoT gateways, sensors, or factory edge servers) rather than transferring all raw data across wide-area networks to a centralized cloud.  
**Benefits:**
- **Ultra-low latency:** Anomaly detection and safety alerts occur in milliseconds.
- **Bandwidth optimization:** Millions of raw readings are aggregated and filtered locally; only actionable metrics and alerts travel to the cloud.
- **Offline resilience:** Edge nodes continue monitoring even during cloud network disconnections.

---

### Q2: Why is MQTT chosen for IoT sensors instead of standard HTTP REST APIs?
**Answer:**  
MQTT (Message Queuing Telemetry Transport) is a lightweight publish-subscribe protocol specifically designed for constrained devices, low-bandwidth, and high-latency networks.
- **Minimal Packet Overhead:** An MQTT message header can be as small as 2 bytes, compared to hundreds of bytes of HTTP request headers (cookies, user-agents, tokens).
- **Decoupled Architecture:** Publishers (sensors) and subscribers (processors) do not need to know each other's IP addresses; they only interact through named topics on the Mosquitto broker.
- **Asynchronous & Efficient:** Keeps persistent TCP connections open, avoiding repeated TCP handshakes.

---

### Q3: What is the difference between K3s, K3d, and Minikube?
**Answer:**  
- **K3s:** A certified, lightweight Kubernetes distribution developed by Rancher (under 100MB binary) optimized for IoT, edge devices, and CI/CD pipelines by replacing etcd with SQLite/embedded storage.
- **K3d:** A wrapper utility that runs multi-node K3s clusters inside Docker containers on a development machine. In our project, K3d enables us to simulate a 3-node cluster (1 server + 2 worker nodes) effortlessly.
- **Minikube:** Typically runs Kubernetes inside a dedicated virtual machine or single container, often heavier on memory than K3d.

---

### Q4: What is a Kubernetes DaemonSet, and how does it differ from a Deployment?
**Answer:**  
- **Deployment:** Manages a specified number of replica pods distributed across the cluster based on scheduling algorithms. If you specify `replicas: 2`, Kubernetes places 2 pods wherever capacity exists.
- **DaemonSet:** Ensures that **exactly one copy of a pod** runs on every matching node in the cluster. When new edge nodes join the cluster, DaemonSet pods are automatically scheduled on them.  
In EdgePulse, we use a DaemonSet for the `edge-agent` because every edge worker node (simulated Raspberry Pi) requires its own dedicated agent reporting local node health.

---

### Q5: What is the Kubernetes Downward API, and why is it used in EdgePulse?
**Answer:**  
The Downward API allows containers inside a pod to access metadata about themselves and the host node without needing direct access to the Kubernetes API server or credentials.  
In our `edge-agent` DaemonSet, we use the Downward API to inject:
- `spec.nodeName`: Identifies which physical/simulated edge node the agent is running on.
- `metadata.name`: The exact pod name.
- `status.hostIP`: The IP address of the node.

---

### Q6: What is a `nodeSelector`, and how was it used in EdgePulse?
**Answer:**  
`nodeSelector` is the simplest form of node constraint in Kubernetes. It specifies key-value label pairs that a node must possess for the pod to be eligible to run on that node.  
In EdgePulse:
- Nodes labeled `edge-role: edge` receive the `edge-processor`, `mosquitto`, and `edge-agent` pods.
- The control-plane server does not carry this label, preventing edge workloads from competing with core Kubernetes control components.

---

### Q7: How does Kubernetes achieve self-healing when a pod crashes or is deleted?
**Answer:**  
Kubernetes continuously operates on a **Reconciliation Loop** comparing the *desired state* (declared in YAML) with the *current state* (observed in the cluster).  
When we delete an `edge-processor` pod:
1. The ReplicaSet controller notices that current replicas = 0, but desired replicas = 1.
2. It immediately requests the API server to create a new replacement pod.
3. The scheduler assigns it to an available worker node matching `edge-role: edge`.
4. The container runtime starts the container, bringing the cluster back to the desired state within 2-3 seconds.

---

### Q8: What is the role of Ansible in EdgePulse?
**Answer:**  
Ansible is an open-source **Infrastructure as Code (IaC)** and configuration management tool. In EdgePulse, Ansible:
1. Automatically discovers worker nodes in the K3d cluster.
2. Applies metadata labels (`edge-role=edge`, `edge-zone=zone-a/b`, `edge-device-type=simulated-raspberry-pi`).
3. Imports locally built container images into K3d's image storage.
4. Declaratively deploys all Kubernetes manifests across the `cloud` and `edge` namespaces.

---

### Q9: Why did we configure Ansible with `connection: local`?
**Answer:**  
Because K3d nodes run as Docker containers on the host, standard SSH access into each node container is unnecessary and fragile. By running Ansible with `connection: local`, the Ansible controller runs on `localhost` and drives `kubectl` commands to configure the cluster's Node objects directly through the Kubernetes API.

---

### Q10: What does "Idempotency" mean in DevOps and Ansible?
**Answer:**  
Idempotency means that running an operation multiple times produces the exact same result without unintended side effects or duplicate resource creation.  
In EdgePulse:
- The Ansible labeling tasks use `--overwrite` so re-running the playbook leaves already-labeled nodes in the identical valid state.
- The Cloud API uses `event_id` with `INSERT OR IGNORE` in SQLite, making telemetry ingestion idempotent.

---

### Q11: Why are workloads divided into `cloud` and `edge` namespaces?
**Answer:**  
Kubernetes namespaces provide logical isolation, multi-tenancy, and boundary management:
- **Security & RBAC:** Access permissions can be scoped per namespace.
- **Resource Quotas:** We can limit the memory and CPU allocated to edge workloads versus cloud workloads.
- **Architectural Clarity:** Separates local edge ingestion/filtering from cloud analytics and web presentation.

---

### Q12: How do pods communicate across different Kubernetes namespaces?
**Answer:**  
Kubernetes CoreDNS provides fully qualified domain names (FQDN) for all services in the format:  
`<service-name>.<namespace>.svc.cluster.local:<port>`  
For example:
- The Edge Processor in namespace `edge` forwards data to the Cloud API in namespace `cloud` via:  
  `http://cloud-api.cloud.svc.cluster.local:8000`
- Edge workloads reach the MQTT broker via:  
  `mosquitto.edge.svc.cluster.local:1883`

---

### Q13: What is a PersistentVolumeClaim (PVC), and why is it needed for SQLite?
**Answer:**  
Container file systems are ephemeral; any files written inside a container are lost when the pod restarts or updates.  
A PersistentVolumeClaim (PVC) requests persistent, non-volatile storage from the cluster. By mounting `cloud-api-pvc` to `/data`, the SQLite database (`edgepulse.db`) persists across pod crashes, upgrades, and restarts.

---

### Q14: How does the Cloud API prevent duplicate sensor readings?
**Answer:**  
The IoT Simulator generates a unique UUID `event_id` for every telemetry reading. The SQLite `telemetry` table defines `event_id TEXT UNIQUE`.  
When the Cloud API ingests data:
```sql
INSERT OR IGNORE INTO telemetry (event_id, sensor_id, ...) VALUES (...)
```
If network retries send the same message twice, the database ignores the duplicate, preventing corrupted analytics.

---

### Q15: What are Kubernetes Liveness and Readiness Probes?
**Answer:**  
- **Liveness Probe:** Checks if the container is still running and healthy. If it fails, Kubernetes terminates the container and restarts it. (e.g., HTTP GET `/api/v1/health`).
- **Readiness Probe:** Checks if the container is ready to accept user network traffic. If it fails, Kubernetes removes the pod's IP from the Service endpoints until it recovers.

---

### Q16: Why did we choose `python:3.12-slim` base images?
**Answer:**  
- **Minimal Image Size:** `python:3.12-slim` is only ~45MB compressed, compared to standard Python images (~350MB+).
- **Reduced Attack Surface:** Omits unnecessary compilation tools (gcc, build-essentials) reducing vulnerability exposure (CVEs).
- **Multi-Architecture Support:** Natively supports ARM64 (Apple Silicon / Raspberry Pi) and AMD64 (x86_64).

---

### Q17: Why did we use `k3d image import`?
**Answer:**  
K3d clusters run their own internal containerd runtime. Since we built our Docker images locally (`edgepulse-cloud-api`, `edgepulse-edge-processor`, etc.) without pushing them to a public registry like Docker Hub, `k3d image import` directly loads the image tarballs into each K3d node's image cache.

---

### Q18: What is `kubectl port-forward`, and how does it work?
**Answer:**  
`kubectl port-forward` opens an encrypted tunnel between a local port on your host machine (e.g., port 8000) and a Kubernetes Service or Pod port inside the cluster. It allows developers to access internal ClusterIP services securely in a browser without exposing external LoadBalancers or NodePorts.

---

### Q19: What is MQTT Quality of Service (QoS)?
**Answer:**  
MQTT defines three QoS levels:
- **QoS 0 (At most once):** Best-effort delivery without acknowledgment ("fire and forget").
- **QoS 1 (At least once):** Message is guaranteed to arrive, but duplicates may occur (acknowledged with `PUBACK`). *Used in EdgePulse.*
- **QoS 2 (Exactly once):** Four-step handshake ensuring the message is delivered exactly once without loss or duplicates (highest overhead).

---

### Q20: What is CORS, and why is it configured in FastAPI?
**Answer:**  
CORS (Cross-Origin Resource Sharing) is a browser security mechanism that restricts web applications from requesting resources from a different origin (domain, protocol, or port). We configured `CORSMiddleware` in FastAPI with `allow_origins=["*"]` so external web clients and browser tools can query the API seamlessly.

---

### Q21: How does EdgePulse detect that an edge node has gone offline?
**Answer:**  
Every edge worker node runs an `edge-agent` that sends a heartbeat to `/api/v1/nodes/heartbeat` every 5 seconds.  
When the Cloud API queries `/api/v1/nodes`, it computes `seconds_since_heartbeat = now - last_heartbeat`. If an agent has not sent a heartbeat in over 20 seconds, the API dynamically transitions the node status to `OFFLINE` and highlights it on the dashboard.

---

### Q22: What is the difference between Kubernetes Resource Requests and Limits?
**Answer:**  
- **Resource Requests:** The minimum guaranteed amount of CPU and Memory that the Kubernetes scheduler uses to place a pod on a suitable node. (e.g., `requests: {cpu: 50m, memory: 64Mi}`).
- **Resource Limits:** The maximum cap of CPU and Memory the container is allowed to consume. If memory exceeds the limit, the container is OOMKilled (Out-of-Memory); if CPU exceeds the limit, it is throttled.

---

### Q23: Why is SQLite sufficient here, and how would you scale this in enterprise production?
**Answer:**  
- **In EdgePulse (MCA PBL):** SQLite is zero-configuration, serverless, self-contained, transactional (ACID), and requires no separate database daemon, making it ideal for educational and edge demonstrations.
- **In Enterprise Production:** We would replace SQLite with distributed timeseries databases like **TimescaleDB**, **InfluxDB**, or **PostgreSQL with Citus**, and use Kafka or EMQX for cluster-wide millions-of-events-per-second ingestion.

---

### Q24: How does Docker Compose differ from Kubernetes?
**Answer:**  
- **Docker Compose:** Excellent for local development on a single host. It starts multiple containers with a shared network but lacks automated self-healing, multi-node clustering, dynamic horizontal autoscaling, rolling zero-downtime updates, and DaemonSet semantics.
- **Kubernetes:** A production-grade distributed container orchestrator capable of managing thousands of nodes, automating failover, health probing, service discovery, load balancing, and declarative infrastructure states.

---

### Q25: What CI/CD pipeline would you design to automate EdgePulse deployments?
**Answer:**  
A modern GitHub Actions or GitLab CI pipeline would consist of:
1. **Lint & Test Stage:** Runs `flake8` and `pytest` on code changes.
2. **Build Stage:** Builds multi-arch Docker images via `docker buildx` and runs container vulnerability scanning (`trivy`).
3. **Registry Stage:** Pushes signed images to Harbor or GitHub Container Registry (GHCR).
4. **Deploy Stage:** Executes Ansible playbooks or ArgoCD (GitOps) to apply versioned manifests to staging and production Kubernetes edge clusters.
