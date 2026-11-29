import time
import requests
import pytest

BASE_URL = "http://localhost:8000"

def test_cloud_api_health():
    resp = requests.get(f"{BASE_URL}/api/v1/health", timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "HEALTHY"
    assert data["service"] == "EdgePulse Cloud API"

def test_live_telemetry_flow():
    resp = requests.get(f"{BASE_URL}/api/v1/summary", timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_readings"] > 0
    assert data["active_sensors_count"] >= 4

def test_edge_nodes_heartbeat():
    resp = requests.get(f"{BASE_URL}/api/v1/nodes", timeout=5)
    assert resp.status_code == 200
    nodes = resp.json()
    assert len(nodes) == 2
    for node in nodes:
        assert node["status"] == "ONLINE"
        assert node["device_type"] == "simulated-raspberry-pi"
        assert node["seconds_since_heartbeat"] < 15.0

def test_alerts_generated():
    resp = requests.get(f"{BASE_URL}/api/v1/alerts?limit=10", timeout=5)
    assert resp.status_code == 200
    alerts = resp.json()
    assert len(alerts) > 0
    for alert in alerts:
        assert alert["severity"] in ("CRITICAL", "WARNING")
        assert "alert_type" in alert
