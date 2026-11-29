from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class TelemetryPayload(BaseModel):
    event_id: str = Field(..., description="Unique UUID for idempotency and deduplication")
    sensor_id: str = Field(..., description="Unique sensor identifier (e.g. sensor-env-01)")
    zone: str = Field(..., description="Edge deployment zone (e.g. zone-a, zone-b)")
    temperature: float = Field(..., description="Temperature reading in Celsius")
    humidity: float = Field(..., description="Relative humidity reading in percentage")
    timestamp: str = Field(..., description="ISO 8601 UTC timestamp of creation")
    status: str = Field(default="NORMAL", description="Status flag: NORMAL or ANOMALY")

class AlertPayload(BaseModel):
    alert_id: str = Field(..., description="Unique alert identifier")
    event_id: str = Field(..., description="Source telemetry event ID")
    sensor_id: str = Field(..., description="Sensor reporting the anomaly")
    zone: str = Field(..., description="Physical or logical zone")
    alert_type: str = Field(..., description="TEMPERATURE_HIGH, HUMIDITY_HIGH, etc.")
    severity: str = Field(..., description="CRITICAL, WARNING, INFO")
    message: str = Field(..., description="Human-readable incident description")
    metric_value: float = Field(..., description="Triggering metric value")
    threshold: float = Field(..., description="Threshold exceeded")
    timestamp: str = Field(..., description="ISO 8601 UTC timestamp")

class NodeHeartbeatPayload(BaseModel):
    node_name: str = Field(..., description="Kubernetes node name")
    pod_name: str = Field(..., description="DaemonSet pod name")
    device_type: str = Field(default="simulated-raspberry-pi", description="Hardware classification")
    zone: str = Field(default="zone-a", description="Assigned zone")
    status: str = Field(default="ONLINE", description="Node status")
    cpu_percent: float = Field(default=0.0, description="CPU usage %")
    memory_mb: float = Field(default=0.0, description="Memory used in MB")
    host_ip: Optional[str] = Field(default=None, description="Host IP address")
    timestamp: str = Field(..., description="Heartbeat timestamp")

class DashboardSummary(BaseModel):
    total_readings: int
    active_sensors_count: int
    active_nodes_count: int
    total_nodes_count: int
    critical_alerts_count: int
    warning_alerts_count: int
    latest_telemetry: List[Dict[str, Any]]
    sensors: List[Dict[str, Any]]
    nodes: List[Dict[str, Any]]
    recent_alerts: List[Dict[str, Any]]
    recent_activity: List[Dict[str, Any]]
