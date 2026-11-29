import os
import sqlite3
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

DB_PATH = os.getenv("DATABASE_PATH", "data/edgepulse.db")

def get_connection():
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    with conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS telemetry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id TEXT UNIQUE NOT NULL,
            sensor_id TEXT NOT NULL,
            zone TEXT NOT NULL,
            temperature REAL NOT NULL,
            humidity REAL NOT NULL,
            timestamp TEXT NOT NULL,
            status TEXT NOT NULL,
            received_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_telemetry_sensor ON telemetry(sensor_id);
        CREATE INDEX IF NOT EXISTS idx_telemetry_recv ON telemetry(received_at DESC);

        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            alert_id TEXT UNIQUE NOT NULL,
            event_id TEXT,
            sensor_id TEXT NOT NULL,
            zone TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            severity TEXT NOT NULL,
            message TEXT NOT NULL,
            metric_value REAL NOT NULL,
            threshold REAL NOT NULL,
            timestamp TEXT NOT NULL,
            acknowledged INTEGER DEFAULT 0
        );

        CREATE INDEX IF NOT EXISTS idx_alerts_ts ON alerts(timestamp DESC);

        CREATE TABLE IF NOT EXISTS nodes (
            node_name TEXT PRIMARY KEY,
            pod_name TEXT NOT NULL,
            device_type TEXT NOT NULL,
            zone TEXT NOT NULL,
            status TEXT NOT NULL,
            cpu_percent REAL DEFAULT 0.0,
            memory_mb REAL DEFAULT 0.0,
            host_ip TEXT,
            last_heartbeat TEXT NOT NULL,
            heartbeat_count INTEGER DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            event_type TEXT NOT NULL,
            details TEXT NOT NULL
        );
        """)
    conn.close()

def log_activity(event_type: str, details: str):
    conn = get_connection()
    try:
        with conn:
            now_iso = datetime.now(timezone.utc).isoformat()
            conn.execute(
                "INSERT INTO activity_log (timestamp, event_type, details) VALUES (?, ?, ?)",
                (now_iso, event_type, details)
            )
    finally:
        conn.close()

def insert_telemetry(payload: Dict[str, Any]) -> bool:
    conn = get_connection()
    now_iso = datetime.now(timezone.utc).isoformat()
    try:
        with conn:
            cursor = conn.execute("""
                INSERT OR IGNORE INTO telemetry 
                (event_id, sensor_id, zone, temperature, humidity, timestamp, status, received_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                payload["event_id"],
                payload["sensor_id"],
                payload["zone"],
                float(payload["temperature"]),
                float(payload["humidity"]),
                payload["timestamp"],
                payload.get("status", "NORMAL"),
                now_iso
            ))
            inserted = (cursor.rowcount > 0)
        if inserted:
            log_activity("TELEMETRY_INGESTED", f"Sensor {payload['sensor_id']} ({payload['zone']}) T:{payload['temperature']}°C H:{payload['humidity']}%")
        return inserted
    finally:
        conn.close()

def insert_alert(payload: Dict[str, Any]) -> bool:
    conn = get_connection()
    try:
        with conn:
            cursor = conn.execute("""
                INSERT OR IGNORE INTO alerts
                (alert_id, event_id, sensor_id, zone, alert_type, severity, message, metric_value, threshold, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                payload["alert_id"],
                payload.get("event_id"),
                payload["sensor_id"],
                payload["zone"],
                payload["alert_type"],
                payload["severity"],
                payload["message"],
                float(payload["metric_value"]),
                float(payload["threshold"]),
                payload["timestamp"]
            ))
            inserted = (cursor.rowcount > 0)
        if inserted:
            log_activity("ALERT_TRIGGERED", f"[{payload['severity']}] {payload['message']}")
        return inserted
    finally:
        conn.close()

def record_node_heartbeat(payload: Dict[str, Any]):
    conn = get_connection()
    now_iso = datetime.now(timezone.utc).isoformat()
    try:
        with conn:
            conn.execute("""
                INSERT INTO nodes (node_name, pod_name, device_type, zone, status, cpu_percent, memory_mb, host_ip, last_heartbeat, heartbeat_count)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                ON CONFLICT(node_name) DO UPDATE SET
                    pod_name = excluded.pod_name,
                    device_type = excluded.device_type,
                    zone = excluded.zone,
                    status = excluded.status,
                    cpu_percent = excluded.cpu_percent,
                    memory_mb = excluded.memory_mb,
                    host_ip = excluded.host_ip,
                    last_heartbeat = excluded.last_heartbeat,
                    heartbeat_count = nodes.heartbeat_count + 1
            """, (
                payload["node_name"],
                payload["pod_name"],
                payload.get("device_type", "simulated-raspberry-pi"),
                payload.get("zone", "zone-a"),
                payload.get("status", "ONLINE"),
                float(payload.get("cpu_percent", 0.0)),
                float(payload.get("memory_mb", 0.0)),
                payload.get("host_ip"),
                now_iso
            ))
    finally:
        conn.close()

def get_latest_telemetry(limit: int = 50) -> List[Dict[str, Any]]:
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT event_id, sensor_id, zone, temperature, humidity, timestamp, status, received_at FROM telemetry ORDER BY id DESC LIMIT ?",
            (limit,)
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()

def get_latest_sensor_states() -> List[Dict[str, Any]]:
    """Returns the most recent reading for each distinct sensor."""
    conn = get_connection()
    try:
        cursor = conn.execute("""
            SELECT t.sensor_id, t.zone, t.temperature, t.humidity, t.status, t.timestamp, t.received_at
            FROM telemetry t
            INNER JOIN (
                SELECT sensor_id, MAX(id) as max_id
                FROM telemetry
                GROUP BY sensor_id
            ) latest ON t.id = latest.max_id
            ORDER BY t.sensor_id ASC
        """)
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()

def get_alerts(limit: int = 50) -> List[Dict[str, Any]]:
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT alert_id, event_id, sensor_id, zone, alert_type, severity, message, metric_value, threshold, timestamp, acknowledged FROM alerts ORDER BY id DESC LIMIT ?",
            (limit,)
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()

def get_nodes() -> List[Dict[str, Any]]:
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT node_name, pod_name, device_type, zone, status, cpu_percent, memory_mb, host_ip, last_heartbeat, heartbeat_count FROM nodes ORDER BY node_name ASC"
        )
        nodes = []
        now = datetime.now(timezone.utc)
        for row in cursor.fetchall():
            node = dict(row)
            try:
                lh = datetime.fromisoformat(node["last_heartbeat"])
                seconds_ago = (now - lh).total_seconds()
            except Exception:
                seconds_ago = 999.0

            node["seconds_since_heartbeat"] = round(seconds_ago, 1)
            # If heartbeat is older than 20 seconds, flag as OFFLINE
            if seconds_ago > 20:
                node["status"] = "OFFLINE"
            nodes.append(node)
        return nodes
    finally:
        conn.close()

def get_recent_activity(limit: int = 15) -> List[Dict[str, Any]]:
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT id, timestamp, event_type, details FROM activity_log ORDER BY id DESC LIMIT ?",
            (limit,)
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()

def get_summary() -> Dict[str, Any]:
    conn = get_connection()
    try:
        total_readings = conn.execute("SELECT COUNT(*) FROM telemetry").fetchone()[0]
        crit_count = conn.execute("SELECT COUNT(*) FROM alerts WHERE severity = 'CRITICAL'").fetchone()[0]
        warn_count = conn.execute("SELECT COUNT(*) FROM alerts WHERE severity = 'WARNING'").fetchone()[0]
    finally:
        conn.close()

    sensors = get_latest_sensor_states()
    nodes = get_nodes()
    active_nodes = [n for n in nodes if n["status"] == "ONLINE"]

    return {
        "total_readings": total_readings,
        "active_sensors_count": len(sensors),
        "active_nodes_count": len(active_nodes),
        "total_nodes_count": len(nodes),
        "critical_alerts_count": crit_count,
        "warning_alerts_count": warn_count,
        "latest_telemetry": get_latest_telemetry(10),
        "sensors": sensors,
        "nodes": nodes,
        "recent_alerts": get_alerts(10),
        "recent_activity": get_recent_activity(10),
    }
