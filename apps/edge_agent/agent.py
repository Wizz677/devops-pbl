import os
import time
import socket
import logging
import random
from datetime import datetime, timezone
import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] [edge-agent]: %(message)s")
logger = logging.getLogger("agent")

CLOUD_API_URL = os.getenv("CLOUD_API_URL", "http://localhost:8000").rstrip("/")
HEARTBEAT_INTERVAL_SEC = float(os.getenv("HEARTBEAT_INTERVAL_SEC", "5.0"))

# Kubernetes Downward API / Environment Variables
NODE_NAME = os.getenv("NODE_NAME", socket.gethostname())
POD_NAME = os.getenv("POD_NAME", f"edge-agent-{socket.gethostname()}")
POD_NAMESPACE = os.getenv("POD_NAMESPACE", "edge")
HOST_IP = os.getenv("HOST_IP", "127.0.0.1")
EDGE_ZONE = os.getenv("EDGE_ZONE", "zone-a" if "0" in NODE_NAME else "zone-b")
DEVICE_TYPE = os.getenv("DEVICE_TYPE", "simulated-raspberry-pi")

session = requests.Session()

def get_system_metrics():
    # Read memory info if on Linux procfs, otherwise generate realistic simulated load
    mem_mb = 0.0
    cpu_pct = 0.0
    try:
        if os.path.exists("/proc/meminfo"):
            with open("/proc/meminfo", "r") as f:
                lines = f.readlines()
            mem_total = 0
            mem_free = 0
            for line in lines:
                if line.startswith("MemTotal:"):
                    mem_total = int(line.split()[1]) // 1024
                elif line.startswith("MemAvailable:"):
                    mem_free = int(line.split()[1]) // 1024
            if mem_total > 0:
                mem_mb = float(mem_total - mem_free)
    except Exception:
        pass

    if mem_mb <= 0:
        mem_mb = round(random.uniform(420.0, 780.0), 1)

    # Simulated Raspberry Pi 4 CPU load between 12% and 48%
    cpu_pct = round(random.uniform(12.5, 45.0), 1)

    return cpu_pct, mem_mb

def send_heartbeat(seq: int):
    cpu_pct, mem_mb = get_system_metrics()
    now_iso = datetime.now(timezone.utc).isoformat()

    payload = {
        "node_name": NODE_NAME,
        "pod_name": POD_NAME,
        "device_type": DEVICE_TYPE,
        "zone": EDGE_ZONE,
        "status": "ONLINE",
        "cpu_percent": cpu_pct,
        "memory_mb": mem_mb,
        "host_ip": HOST_IP,
        "timestamp": now_iso
    }

    url = f"{CLOUD_API_URL}/api/v1/nodes/heartbeat"
    try:
        resp = session.post(url, json=payload, timeout=3.0)
        if resp.status_code == 200:
            logger.info(
                f"[Heartbeat #{seq}] Node='{NODE_NAME}' Zone='{EDGE_ZONE}' "
                f"CPU={cpu_pct}% Mem={mem_mb}MB -> Success"
            )
        else:
            logger.warning(f"Heartbeat rejected ({resp.status_code}): {resp.text}")
    except Exception as e:
        logger.error(f"Failed to post heartbeat to {url}: {e}")

def run_agent():
    logger.info("Initializing EdgePulse Edge Node Agent (DaemonSet)...")
    logger.info(f"Identity: Node='{NODE_NAME}', Pod='{POD_NAME}', Namespace='{POD_NAMESPACE}', Zone='{EDGE_ZONE}'")
    logger.info(f"Target Cloud API: {CLOUD_API_URL}")
    logger.info(f"Heartbeat Interval: {HEARTBEAT_INTERVAL_SEC} seconds")

    seq = 0
    while True:
        seq += 1
        send_heartbeat(seq)
        time.sleep(HEARTBEAT_INTERVAL_SEC)

if __name__ == "__main__":
    run_agent()
