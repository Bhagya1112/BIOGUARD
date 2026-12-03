
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import telemetry as telemetry_api
from app.models import SignedPacket
from app import database


# Create a small test application using the telemetry router
app = FastAPI()
app.include_router(telemetry_api.router)

client = TestClient(app)


def create_packet():
    return SignedPacket(
        device_id="BIOGUARD-TEST-01",
        timestamp=1730000000,
        readings={
            "temperature_c": -20.0,
            "humidity_rh": 45.0,
            "door_open": False,
            "door_open_duration_s": 0,
            "current_a": 1.8,
            "voltage_v": 230.0,
            "badge_event": "NONE",
        },
        sequence_num=1,
        signature="TEST-SIGNATURE",
    )


# -----------------------------------------
# API INGESTION TESTS
# -----------------------------------------

def test_ingest_telemetry_success(monkeypatch):
    packet = create_packet()
    called = {}

    def fake_insert(received_packet):
        called["packet"] = received_packet

    monkeypatch.setattr(
        telemetry_api,
        "insert_telemetry",
        fake_insert,
    )

    response = client.post(
        "/api/telemetry/ingest",
        json=packet.model_dump(),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert response.json()["device_id"] == "BIOGUARD-TEST-01"
    assert called["packet"].sequence_num == 1


def test_ingest_invalid_packet():
    response = client.post(
        "/api/telemetry/ingest",
        json={"device_id": "BIOGUARD-TEST-01"},
    )

    assert response.status_code == 422


# -----------------------------------------
# LATEST TELEMETRY TESTS
# -----------------------------------------

def test_latest_telemetry_success(monkeypatch):
    expected_reading = {
        "device_id": "BIOGUARD-TEST-01",
        "timestamp": 1730000000,
        "temperature_c": -20.0,
    }

    monkeypatch.setattr(
        telemetry_api,
        "get_latest_telemetry",
        lambda device_id: expected_reading,
    )

    response = client.get(
        "/api/telemetry/latest",
        params={"device_id": "BIOGUARD-TEST-01"},
    )

    assert response.status_code == 200
    assert response.json()["reading"] == expected_reading


def test_latest_telemetry_not_found(monkeypatch):
    monkeypatch.setattr(
        telemetry_api,
        "get_latest_telemetry",
        lambda device_id: None,
    )

    response = client.get(
        "/api/telemetry/latest",
        params={"device_id": "UNKNOWN-DEVICE"},
    )

    assert response.status_code == 404


# -----------------------------------------
# HISTORY TESTS
# -----------------------------------------

def test_telemetry_history_success(monkeypatch):
    expected_history = [
        {
            "device_id": "BIOGUARD-TEST-01",
            "timestamp": 1730000000,
            "temperature_c": -20.0,
        }
    ]

    monkeypatch.setattr(
        telemetry_api,
        "get_telemetry_history",
        lambda channel, limit: expected_history,
    )

    response = client.get(
        "/api/telemetry/history",
        params={"channel": "temperature_c", "limit": 10},
    )

    assert response.status_code == 200
    assert response.json()["count"] == 1
    assert response.json()["readings"] == expected_history


def test_telemetry_history_invalid_channel(monkeypatch):
    def fake_history(channel, limit):
        raise ValueError("Invalid telemetry channel")

    monkeypatch.setattr(
        telemetry_api,
        "get_telemetry_history",
        fake_history,
    )

    response = client.get(
        "/api/telemetry/history",
        params={"channel": "invalid_channel"},
    )

    assert response.status_code == 400


# -----------------------------------------
# DATABASE STORAGE TEST
# -----------------------------------------

def test_database_insert_and_retrieve(tmp_path, monkeypatch):
    test_database = tmp_path / "test_bioguard.db"

    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        test_database,
    )

    database.initialize_database()

    packet = create_packet()
    database.insert_telemetry(packet)

    latest = database.get_latest_telemetry(
        "BIOGUARD-TEST-01"
    )

    assert latest is not None
    assert latest["temperature_c"] == -20.0
    assert latest["current_a"] == 1.8

    history = database.get_telemetry_history(
        "temperature_c",
        10,
    )

    assert len(history) == 1
    assert history[0]["temperature_c"] == -20.0
