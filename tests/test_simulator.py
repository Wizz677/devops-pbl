import pytest
from apps.iot_simulator.simulator import SENSORS, generate_reading

def test_simulator_sensors_configuration():
    assert len(SENSORS) >= 4
    sensor_ids = [s["sensor_id"] for s in SENSORS]
    assert "sensor-env-01" in sensor_ids
    assert "sensor-env-02" in sensor_ids
    assert "sensor-env-03" in sensor_ids
    assert "sensor-env-04" in sensor_ids

def test_simulator_generate_reading_fields():
    sensor = SENSORS[0]
    reading = generate_reading(sensor)
    assert "event_id" in reading
    assert "sensor_id" in reading
    assert reading["sensor_id"] == "sensor-env-01"
    assert "zone" in reading
    assert reading["zone"] == "zone-a"
    assert "temperature" in reading
    assert "humidity" in reading
    assert "timestamp" in reading
    assert reading["status"] in ("NORMAL", "ANOMALY")
