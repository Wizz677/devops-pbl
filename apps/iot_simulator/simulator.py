import os
import time
import json
import uuid
import random
import logging
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] [iot-simulator]: %(message)s")
logger = logging.getLogger("simulator")

MQTT_BROKER_HOST = os.getenv("MQTT_BROKER_HOST", "localhost")
MQTT_BROKER_PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "edgepulse/telemetry")
PUBLISH_INTERVAL_SEC = float(os.getenv("PUBLISH_INTERVAL_SEC", "2.5"))
ANOMALY_PROBABILITY = float(os.getenv("ANOMALY_PROBABILITY", "0.25"))

SENSORS = [
    {"sensor_id": "sensor-env-01", "zone": "zone-a", "base_temp": 24.0, "base_hum": 52.0, "location": "Factory Floor"},
    {"sensor_id": "sensor-env-02", "zone": "zone-a", "base_temp": 4.0, "base_hum": 80.0, "location": "Cold Storage"},
    {"sensor_id": "sensor-env-03", "zone": "zone-b", "base_temp": 22.0, "base_hum": 45.0, "location": "Server Room"},
    {"sensor_id": "sensor-env-04", "zone": "zone-b", "base_temp": 28.0, "base_hum": 60.0, "location": "Warehouse"},
]

def generate_reading(sensor_cfg: dict) -> dict:
    inject_anomaly = random.random() < ANOMALY_PROBABILITY
    
    if inject_anomaly:
        anomaly_choice = random.choice(["high_temp", "high_hum", "both"])
        if anomaly_choice == "high_temp":
            temp = round(random.uniform(36.5, 43.0), 2)
            hum = round(sensor_cfg["base_hum"] + random.uniform(-5.0, 5.0), 2)
        elif anomaly_choice == "high_hum":
            temp = round(sensor_cfg["base_temp"] + random.uniform(-2.0, 3.0), 2)
            hum = round(random.uniform(76.5, 95.0), 2)
        else:
            temp = round(random.uniform(36.0, 42.0), 2)
            hum = round(random.uniform(77.0, 92.0), 2)
        status = "ANOMALY"
    else:
        temp = round(sensor_cfg["base_temp"] + random.uniform(-2.0, 2.0), 2)
        hum = round(sensor_cfg["base_hum"] + random.uniform(-4.0, 4.0), 2)
        # Ensure normal readings don't cross thresholds
        if sensor_cfg["sensor_id"] == "sensor-env-02":
            hum = min(hum, 74.5)  # Cold storage normal humidity capped below alert threshold
        temp = min(temp, 34.5)
        hum = min(hum, 74.0)
        status = "NORMAL"

    payload = {
        "event_id": str(uuid.uuid4()),
        "sensor_id": sensor_cfg["sensor_id"],
        "zone": sensor_cfg["zone"],
        "location": sensor_cfg["location"],
        "temperature": temp,
        "humidity": hum,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": status,
    }
    return payload

def run_simulator():
    logger.info("Initializing EdgePulse IoT Sensor Simulator...")
    logger.info(f"Target MQTT Broker: {MQTT_BROKER_HOST}:{MQTT_BROKER_PORT}, Topic: {MQTT_TOPIC}")
    logger.info(f"Configured sensors: {[s['sensor_id'] for s in SENSORS]}")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"iot-sim-{uuid.uuid4().hex[:6]}")

    connected = False
    while not connected:
        try:
            client.connect(MQTT_BROKER_HOST, MQTT_BROKER_PORT, keepalive=60)
            client.loop_start()
            connected = True
            logger.info("Connected to MQTT Broker successfully.")
        except Exception as e:
            logger.warning(f"Connection failed ({e}). Retrying in 3 seconds...")
            time.sleep(3)

    cycle = 0
    try:
        while True:
            cycle += 1
            for sensor in SENSORS:
                data = generate_reading(sensor)
                payload_str = json.dumps(data)
                result = client.publish(MQTT_TOPIC, payload_str, qos=1)
                result.wait_for_publish(timeout=2.0)
                logger.info(
                    f"[Cycle {cycle}] Sent {data['sensor_id']} ({data['zone']}): "
                    f"T={data['temperature']}°C H={data['humidity']}% Status={data['status']}"
                )
            time.sleep(PUBLISH_INTERVAL_SEC)
    except KeyboardInterrupt:
        logger.info("Simulator stopping...")
    finally:
        client.loop_stop()
        client.disconnect()
        logger.info("Simulator stopped.")

if __name__ == "__main__":
    run_simulator()
