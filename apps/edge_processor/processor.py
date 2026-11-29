import os
import time
import json
import uuid
import logging
from datetime import datetime, timezone
import requests
import paho.mqtt.client as mqtt

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] [edge-processor]: %(message)s")
logger = logging.getLogger("processor")

MQTT_BROKER_HOST = os.getenv("MQTT_BROKER_HOST", "localhost")
MQTT_BROKER_PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "edgepulse/telemetry")
CLOUD_API_URL = os.getenv("CLOUD_API_URL", "http://localhost:8000").rstrip("/")
TEMP_THRESHOLD = float(os.getenv("ALERT_TEMP_THRESHOLD", "35.0"))
HUM_THRESHOLD = float(os.getenv("ALERT_HUM_THRESHOLD", "75.0"))

session = requests.Session()

def forward_telemetry(payload: dict):
    url = f"{CLOUD_API_URL}/api/v1/telemetry"
    try:
        resp = session.post(url, json=payload, timeout=3.0)
        if resp.status_code in (200, 201):
            logger.info(f"Ingested telemetry for {payload['sensor_id']} ({payload['zone']}) [status: {resp.status_code}]")
        else:
            logger.warning(f"Telemetry API response {resp.status_code}: {resp.text}")
    except Exception as e:
        logger.error(f"Failed to forward telemetry to Cloud API: {e}")

def forward_alert(alert_payload: dict):
    url = f"{CLOUD_API_URL}/api/v1/alerts"
    try:
        resp = session.post(url, json=alert_payload, timeout=3.0)
        if resp.status_code in (200, 201):
            logger.info(f"Reported alert {alert_payload['alert_type']} for {alert_payload['sensor_id']} [{alert_payload['severity']}]")
        else:
            logger.warning(f"Alert API response {resp.status_code}: {resp.text}")
    except Exception as e:
        logger.error(f"Failed to forward alert to Cloud API: {e}")

def process_message(msg_payload: dict):
    # Validate payload
    required_keys = ["event_id", "sensor_id", "zone", "temperature", "humidity", "timestamp"]
    for k in required_keys:
        if k not in msg_payload:
            logger.warning(f"Discarding invalid message missing '{k}': {msg_payload}")
            return

    temp = float(msg_payload["temperature"])
    hum = float(msg_payload["humidity"])
    sensor_id = msg_payload["sensor_id"]
    zone = msg_payload["zone"]
    event_id = msg_payload["event_id"]
    now_iso = datetime.now(timezone.utc).isoformat()

    # Forward telemetry to cloud
    forward_telemetry(msg_payload)

    # Check Temperature Threshold
    if temp > TEMP_THRESHOLD:
        severity = "CRITICAL" if temp >= 40.0 else "WARNING"
        alert = {
            "alert_id": f"alert-temp-{uuid.uuid4().hex[:8]}",
            "event_id": event_id,
            "sensor_id": sensor_id,
            "zone": zone,
            "alert_type": "HIGH_TEMPERATURE",
            "severity": severity,
            "message": f"High temperature detected on {sensor_id} ({zone}): {temp}°C (Threshold: {TEMP_THRESHOLD}°C)",
            "metric_value": temp,
            "threshold": TEMP_THRESHOLD,
            "timestamp": now_iso
        }
        forward_alert(alert)

    # Check Humidity Threshold
    if hum > HUM_THRESHOLD:
        alert = {
            "alert_id": f"alert-hum-{uuid.uuid4().hex[:8]}",
            "event_id": event_id,
            "sensor_id": sensor_id,
            "zone": zone,
            "alert_type": "HIGH_HUMIDITY",
            "severity": "WARNING",
            "message": f"High humidity detected on {sensor_id} ({zone}): {hum}% (Threshold: {HUM_THRESHOLD}%)",
            "metric_value": hum,
            "threshold": HUM_THRESHOLD,
            "timestamp": now_iso
        }
        forward_alert(alert)

def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        logger.info(f"Connected to MQTT broker. Subscribing to '{MQTT_TOPIC}'...")
        client.subscribe(MQTT_TOPIC, qos=1)
    else:
        logger.error(f"Failed to connect to MQTT broker, return code: {rc}")

def on_message(client, userdata, msg):
    try:
        payload_raw = msg.payload.decode("utf-8")
        data = json.loads(payload_raw)
        process_message(data)
    except Exception as e:
        logger.error(f"Error handling message: {e}")

def run_processor():
    logger.info("Starting EdgePulse Edge Processor Service...")
    logger.info(f"MQTT Broker: {MQTT_BROKER_HOST}:{MQTT_BROKER_PORT}, Topic: {MQTT_TOPIC}")
    logger.info(f"Cloud API URL: {CLOUD_API_URL}")
    logger.info(f"Alert Thresholds: Temp > {TEMP_THRESHOLD}°C, Humidity > {HUM_THRESHOLD}%")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"edge-proc-{uuid.uuid4().hex[:6]}")
    client.on_connect = on_connect
    client.on_message = on_message

    connected = False
    while not connected:
        try:
            client.connect(MQTT_BROKER_HOST, MQTT_BROKER_PORT, keepalive=60)
            connected = True
        except Exception as e:
            logger.warning(f"Waiting for MQTT Broker ({e}). Retrying in 3 seconds...")
            time.sleep(3)

    logger.info("Edge Processor listening for IoT telemetry streams...")
    client.loop_forever()

if __name__ == "__main__":
    run_processor()
