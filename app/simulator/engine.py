
"""
BIOGUARD Monitoring Engine
Analyzes sensor readings and detects abnormal conditions.
"""

from datetime import datetime, timezone


def analyze_reading(reading):
    """
    Analyze a sensor reading and generate security alerts.
    """

    alerts = []

    temperature = reading.get("temperature_c", 0)
    humidity = reading.get("humidity_rh", 0)
    door_open = reading.get("door_open", 0)
    door_duration = reading.get("door_open_duration_s", 0)
    badge_event = reading.get("badge_event", "NONE")

    # Temperature monitoring
    if temperature > -10:
        alerts.append({
            "type": "HIGH_TEMPERATURE",
            "severity": "WARNING",
            "message": "Temperature is above normal range"
        })

    # Humidity monitoring
    if humidity > 75:
        alerts.append({
            "type": "HIGH_HUMIDITY",
            "severity": "WARNING",
            "message": "Humidity is unusually high"
        })

    # Door monitoring
    if door_open and door_duration > 30:
        alerts.append({
            "type": "DOOR_OPEN_TOO_LONG",
            "severity": "WARNING",
            "message": "Door has remained open for too long"
        })

    # Badge monitoring
    if badge_event == "BADGE_FAILED":
        alerts.append({
            "type": "ACCESS_DENIED",
            "severity": "HIGH",
            "message": "Failed badge authentication detected"
        })

    return {
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
        "alert_count": len(alerts),
        "alerts": alerts,
        "status": "ALERT" if alerts else "NORMAL"
    }
