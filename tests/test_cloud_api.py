import pytest
import os
import uuid
from fastapi.testclient import TestClient

# Use temporary test database
os.environ["DATABASE_PATH"] = "data/test_edgepulse.db"

from apps.cloud_api.main import app
from apps.cloud_api.database import init_db

@pytest.fixture(autouse=True)
def setup_db():
    if os.path.exists("data/test_edgepulse.db"):
        os.remove("data/test_edgepulse.db")
    init_db()
    yield
    if os.path.exists("data/test_edgepulse.db"):
        os.remove("data/test_edgepulse.db")

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "HEALTHY"
    assert data["service"] == "EdgePulse Cloud API"

def test_telemetry_ingestion_and_deduplication():
    event_id = str(uuid.uuid4())
    payload = {
        "event_id": event_id,
        "sensor_id": "sensor-env-01",
        "zone": "zone-a",
        "temperature": 27.5,
        "humidity": 60.0,
        "timestamp": "2026-11-17T12:00:00Z",
        "status": "NORMAL"
    }

    # First ingestion -> SUCCESS
    resp1 = client.post("/api/v1/telemetry", json=payload)
    assert resp1.status_code == 201
    assert resp1.json()["status"] == "SUCCESS"

    # Second ingestion with duplicate event_id -> DUPLICATE_IGNORED
    resp2 = client.post("/api/v1/telemetry", json=payload)
    assert resp2.status_code == 201
    assert resp2.json()["status"] == "DUPLICATE_IGNORED"

    # Fetch latest telemetry
    latest_resp = client.get("/api/v1/telemetry/latest?limit=10")
    assert latest_resp.status_code == 200
    records = latest_resp.json()
    assert len(records) == 1
    assert records[0]["event_id"] == event_id

def test_alerts_endpoint():
    alert_payload = {
        "alert_id": "alert-test-01",
        "event_id": str(uuid.uuid4()),
        "sensor_id": "sensor-env-03",
        "zone": "zone-b",
        "alert_type": "HIGH_TEMPERATURE",
        "severity": "CRITICAL",
        "message": "Overheating detected: 42.1°C",
        "metric_value": 42.1,
        "threshold": 35.0,
        "timestamp": "2026-11-17T12:05:00Z"
    }

    resp = client.post("/api/v1/alerts", json=alert_payload)
    assert resp.status_code == 201

    alerts_resp = client.get("/api/v1/alerts")
    assert alerts_resp.status_code == 200
    data = alerts_resp.json()
    assert len(data) == 1
    assert data[0]["alert_type"] == "HIGH_TEMPERATURE"

def test_node_heartbeat_and_summary():
    hb_payload = {
        "node_name": "k3d-edgepulse-agent-0",
        "pod_name": "edge-agent-daemonset-xyz",
        "device_type": "simulated-raspberry-pi",
        "zone": "zone-a",
        "status": "ONLINE",
        "cpu_percent": 24.5,
        "memory_mb": 512.0,
        "host_ip": "192.168.1.10",
        "timestamp": "2026-11-17T12:10:00Z"
    }

    hb_resp = client.post("/api/v1/nodes/heartbeat", json=hb_payload)
    assert hb_resp.status_code == 200

    nodes_resp = client.get("/api/v1/nodes")
    assert nodes_resp.status_code == 200
    nodes = nodes_resp.json()
    assert len(nodes) == 1
    assert nodes[0]["node_name"] == "k3d-edgepulse-agent-0"
    assert nodes[0]["status"] == "ONLINE"

    # Verify summary
    summary_resp = client.get("/api/v1/summary")
    assert summary_resp.status_code == 200
    summary = summary_resp.json()
    assert summary["active_nodes_count"] == 1
    assert summary["total_nodes_count"] == 1
