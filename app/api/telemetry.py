
from fastapi import APIRouter, HTTPException, Query

from app.database import (
    insert_telemetry,
    get_latest_telemetry,
    get_telemetry_history,
)
from app.models import SignedPacket

router = APIRouter(
    prefix="/api/telemetry",
    tags=["Telemetry"],
)


@router.post("/ingest")
def ingest_telemetry(packet: SignedPacket):
    try:
        insert_telemetry(packet)

        return {
            "status": "success",
            "message": "Telemetry stored successfully",
            "device_id": packet.device_id,
            "sequence_num": packet.sequence_num,
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        ) from error


@router.get("/latest")
def latest_telemetry(
    device_id: str = Query(default="BIOGUARD-NODE-01")
):
    try:
        reading = get_latest_telemetry(device_id)

        if reading is None:
            raise HTTPException(
                status_code=404,
                detail="No telemetry found for this device",
            )

        return {
            "status": "success",
            "reading": reading,
        }

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        ) from error


@router.get("/history")
def telemetry_history(
    channel: str = Query(...),
    limit: int = Query(default=100, ge=1, le=1000),
):
    try:
        readings = get_telemetry_history(channel, limit)

        return {
            "status": "success",
            "count": len(readings),
            "readings": readings,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        ) from error
