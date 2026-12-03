
from fastapi import APIRouter, HTTPException
from app.models import SignedPacket
from app.database import insert_telemetry
from app.simulator.sensor_simulator import SensorSimulator
from app.simulator.fault_injector import (
    trigger_access_fault,
    trigger_power_fault,
    trigger_temperature_fault,
    trigger_triple_fault_benchmark,
)

router = APIRouter(
    prefix="/api/simulation",
    tags=["Simulation"],
)

# One simulator instance for the API
simulator = SensorSimulator()


@router.post("/fault/{fault_type}")
async def trigger_fault(fault_type: str):
    try:
        if fault_type == "access":
            packet = trigger_access_fault(simulator)

        elif fault_type == "power":
            packet = trigger_power_fault(simulator)

        elif fault_type == "temperature":
            packet = trigger_temperature_fault(simulator)

        elif fault_type == "triple":

            def store_packet(packet):
                packet["signature"] = "SIMULATION-TEST"
                validated_packet = SignedPacket(**packet)
                insert_telemetry(validated_packet)

            result = await trigger_triple_fault_benchmark(
                simulator,
                packet_callback=store_packet
            )

            return {
                "status": "success",
                "message": "Triple fault benchmark completed.",
                "packets_stored": len(result["packets"]),
                "correlation_engine": "Not connected",
            }

        else:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Invalid fault type. Use access, power, "
                    "temperature, or triple."
                ),
            )

        # Convert simulator dictionary into SignedPacket
        packet["signature"] = "SIMULATION-TEST"
        validated_packet = SignedPacket(**packet)

        # Store the generated fault reading
        insert_telemetry(validated_packet)

        return {
            "status": "success",
            "fault_type": fault_type,
            "message": "Fault generated and telemetry stored",
            "packet": packet,
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        ) from error
