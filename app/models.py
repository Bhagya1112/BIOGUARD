
from pydantic import BaseModel
from typing import Optional, Literal


# ==========================================
# 1. SENSOR READINGS
# ==========================================

class SensorReadings(BaseModel):
    temperature_c: float
    humidity_rh: float
    door_open: bool
    door_open_duration_s: int
    current_a: float
    voltage_v: float

    badge_event: Literal[
        'NONE',
        'BADGE_SUCCESS',
        'BADGE_FAILED',
        'DOOR_FORCED'
    ] = 'NONE'


# ==========================================
# 2. SIGNED PACKET
# ==========================================

class SignedPacket(BaseModel):
    device_id: str
    timestamp: int
    readings: SensorReadings
    buffered: bool = False
    sequence_num: int
    signature: str


# ==========================================
# 3. CORRELATED INCIDENT
# ==========================================

class CorrelatedIncident(BaseModel):
    incident_id: str
    timestamp: int

    severity: Literal[
        'LOW',
        'MEDIUM',
        'HIGH',
        'CRITICAL'
    ]

    rule_id: str
    title: str
    description: str
    domains_triggered: list[str]
    evidence_snapshot: dict

    status: Literal[
        'ACTIVE',
        'ACKNOWLEDGED',
        'RESOLVED'
    ] = 'ACTIVE'

    acknowledged_by: Optional[str] = None
