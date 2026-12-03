
import sqlite3
import json
from app.config import DATABASE_PATH
from app.models import SignedPacket


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_connection():
    connection = sqlite3.connect(DATABASE_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    return connection


# ==========================================
# DATABASE INITIALIZATION
# ==========================================


def initialize_database():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Enable Write-Ahead Logging
        cursor.execute("PRAGMA journal_mode=WAL")

        # Official raw telemetry table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS telemetry (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                timestamp INTEGER NOT NULL,
                temperature_c REAL,
                humidity_rh REAL,
                door_open BOOLEAN,
                door_open_duration_s INTEGER,
                current_a REAL,
                voltage_v REAL,
                badge_event TEXT,
                sequence_num INTEGER
            )
        """)

        # Required compound index
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_device_ts
            ON telemetry(device_id, timestamp DESC)
        """)

        # Incident storage
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                timestamp INTEGER,
                severity TEXT,
                rule_id TEXT,
                title TEXT,
                description TEXT,
                domains TEXT,
                evidence_json TEXT,
                status TEXT,
                acknowledged_by TEXT,
                acknowledged_at INTEGER
            )
        """)

        # Existing security alerts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS security_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                alert_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                message TEXT NOT NULL,
                analyzed_at TEXT NOT NULL,
                sequence_num INTEGER
            )
        """)

        # Track completed migrations
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                migration_name TEXT PRIMARY KEY
            )
        """)

        migration_name = "sensor_readings_to_telemetry_v1"

        cursor.execute("""
            SELECT 1 FROM schema_migrations
            WHERE migration_name = ?
        """, (migration_name,))

        migration_done = cursor.fetchone()

        if not migration_done:
            cursor.execute("""
                SELECT name FROM sqlite_master
                WHERE type='table' AND name='sensor_readings'
            """)

            if cursor.fetchone():
                cursor.execute("""
                    INSERT INTO telemetry (
                        device_id, timestamp, temperature_c,
                        humidity_rh, door_open,
                        door_open_duration_s, current_a,
                        voltage_v, badge_event, sequence_num
                    )
                    SELECT
                        s.device_id, s.timestamp,
                        s.temperature_c, s.humidity_rh,
                        s.door_open, s.door_open_duration_s,
                        s.current_a, s.voltage_v,
                        s.badge_event, s.sequence_num
                    FROM sensor_readings AS s
                    WHERE NOT EXISTS (
                        SELECT 1 FROM telemetry AS t
                        WHERE t.device_id = s.device_id
                        AND t.timestamp = s.timestamp
                        AND t.temperature_c IS s.temperature_c
                        AND t.humidity_rh IS s.humidity_rh
                        AND t.door_open IS s.door_open
                        AND t.door_open_duration_s IS s.door_open_duration_s
                        AND t.current_a IS s.current_a
                        AND t.voltage_v IS s.voltage_v
                        AND t.badge_event IS s.badge_event
                        AND t.sequence_num IS s.sequence_num
                    )
                """)

            cursor.execute("""
                INSERT INTO schema_migrations (migration_name)
                VALUES (?)
            """, (migration_name,))

        connection.commit()

        print("BIOGUARD database initialized successfully!")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def insert_telemetry(packet: SignedPacket):
    readings = packet.readings

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO telemetry (
            device_id, timestamp, temperature_c, humidity_rh,
            door_open, door_open_duration_s, current_a,
            voltage_v, badge_event, sequence_num
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        packet.device_id,
        packet.timestamp,
        readings.temperature_c,
        readings.humidity_rh,
        readings.door_open,
        readings.door_open_duration_s,
        readings.current_a,
        readings.voltage_v,
        readings.badge_event,
        packet.sequence_num
    ))

    connection.commit()
    connection.close()


# Compatibility with your existing telemetry API
def save_sensor_reading(packet: SignedPacket):
    insert_telemetry(packet)


# ==========================================
# GET LATEST TELEMETRY
# ==========================================

def get_latest_telemetry(device_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM telemetry
        WHERE device_id = ?
        ORDER BY timestamp DESC, id DESC
        LIMIT 1
    """, (device_id,))

    row = cursor.fetchone()
    connection.close()

    return dict(row) if row else None


# ==========================================
# GET TELEMETRY HISTORY BY CHANNEL
# ==========================================

def get_telemetry_history(channel, limit=100):

    allowed_channels = {
        "temperature_c",
        "humidity_rh",
        "door_open",
        "door_open_duration_s",
        "current_a",
        "voltage_v"
    }

    if channel not in allowed_channels:
        raise ValueError("Invalid telemetry channel")

    limit = max(1, min(int(limit), 1000))

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(f"""
        SELECT device_id, timestamp, {channel}
        FROM telemetry
        ORDER BY timestamp DESC
        LIMIT ?
    """, (limit,))

    history = [dict(row) for row in cursor.fetchall()]
    connection.close()

    return history


# Compatibility with your existing API
def get_recent_readings(limit=50):
    limit = max(1, min(int(limit), 1000))

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM telemetry
        ORDER BY timestamp DESC, id DESC
        LIMIT ?
    """, (limit,))

    readings = [dict(row) for row in cursor.fetchall()]
    connection.close()

    return readings


# ==========================================
# INSERT INCIDENT
# ==========================================

def insert_incident(incident):

    def get_value(name, default=None):
        if isinstance(incident, dict):
            return incident.get(name, default)
        return getattr(incident, name, default)

    domains = get_value("domains", get_value("domains_triggered", []))
    evidence = get_value("evidence_json", get_value("evidence_snapshot", {}))

    if not isinstance(domains, str):
        domains = json.dumps(domains)

    if not isinstance(evidence, str):
        evidence = json.dumps(evidence)

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT OR REPLACE INTO incidents (
            incident_id, timestamp, severity, rule_id,
            title, description, domains, evidence_json,
            status, acknowledged_by, acknowledged_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        get_value("incident_id"),
        get_value("timestamp"),
        get_value("severity"),
        get_value("rule_id"),
        get_value("title"),
        get_value("description"),
        domains,
        evidence,
        get_value("status", "ACTIVE"),
        get_value("acknowledged_by"),
        get_value("acknowledged_at")
    ))

    connection.commit()
    connection.close()


# ==========================================
# STORE SECURITY ALERTS (EXISTING)
# ==========================================

def save_alerts(analysis, device_id, sequence_num):
    connection = get_connection()
    cursor = connection.cursor()

    analyzed_at = analysis["analyzed_at"]

    for alert in analysis["alerts"]:
        cursor.execute("""
            INSERT INTO security_alerts (
                device_id, alert_type, severity,
                message, analyzed_at, sequence_num
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            device_id,
            alert["type"],
            alert["severity"],
            alert["message"],
            analyzed_at,
            sequence_num
        ))

    connection.commit()
    connection.close()


# ==========================================
# RETRIEVE SECURITY ALERTS (EXISTING)
# ==========================================

def get_recent_alerts(limit=50):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM security_alerts
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))

    alerts = [dict(row) for row in cursor.fetchall()]
    connection.close()

    return alerts
