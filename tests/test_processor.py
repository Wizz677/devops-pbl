import pytest
from unittest.mock import patch, MagicMock
from apps.edge_processor.processor import process_message

def test_processor_normal_message():
    sample = {
        "event_id": "test-uuid-1",
        "sensor_id": "sensor-env-01",
        "zone": "zone-a",
        "temperature": 25.0,
        "humidity": 50.0,
        "timestamp": "2026-11-17T12:00:00Z"
    }

    with patch("apps.edge_processor.processor.forward_telemetry") as mock_telemetry, \
         patch("apps.edge_processor.processor.forward_alert") as mock_alert:
        process_message(sample)
        mock_telemetry.assert_called_once_with(sample)
        mock_alert.assert_not_called()

def test_processor_high_temp_alert():
    sample = {
        "event_id": "test-uuid-2",
        "sensor_id": "sensor-env-01",
        "zone": "zone-a",
        "temperature": 38.5,  # Exceeds 35.0
        "humidity": 50.0,
        "timestamp": "2026-11-17T12:00:00Z"
    }

    with patch("apps.edge_processor.processor.forward_telemetry") as mock_telemetry, \
         patch("apps.edge_processor.processor.forward_alert") as mock_alert:
        process_message(sample)
        mock_telemetry.assert_called_once_with(sample)
        assert mock_alert.call_count == 1
        alert = mock_alert.call_args[0][0]
        assert alert["alert_type"] == "HIGH_TEMPERATURE"
        assert alert["severity"] == "WARNING"
        assert alert["metric_value"] == 38.5

def test_processor_critical_temp_and_humidity_alert():
    sample = {
        "event_id": "test-uuid-3",
        "sensor_id": "sensor-env-03",
        "zone": "zone-b",
        "temperature": 42.0,  # Exceeds 40.0 -> CRITICAL
        "humidity": 82.0,     # Exceeds 75.0 -> WARNING
        "timestamp": "2026-11-17T12:00:00Z"
    }

    with patch("apps.edge_processor.processor.forward_telemetry") as mock_telemetry, \
         patch("apps.edge_processor.processor.forward_alert") as mock_alert:
        process_message(sample)
        mock_telemetry.assert_called_once_with(sample)
        assert mock_alert.call_count == 2
        types = [call[0][0]["alert_type"] for call in mock_alert.call_args_list]
        assert "HIGH_TEMPERATURE" in types
        assert "HIGH_HUMIDITY" in types
