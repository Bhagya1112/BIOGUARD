
"""
BIOGUARD Fault Injection Suite
Simulates access, power and temperature faults.
"""

import asyncio
import time


def trigger_access_fault(simulator):
    """Trigger a forced door access event."""

    simulator.set_door(True)
    simulator.set_badge_event("DOOR_FORCED")

    simulator.fault_overrides = {
        "door_open": True,
        "badge_event": "DOOR_FORCED"
    }

    print("[FAULT] Access fault triggered.")
    return simulator.generate_reading()


def trigger_power_fault(simulator):
    """Trigger a power fault."""

    simulator.fault_overrides = {
        "current_a": 5.4,
        "voltage_v": 212.0
    }

    print("[FAULT] Power fault triggered.")
    return simulator.generate_reading()


def trigger_temperature_fault(simulator):
    """Trigger a temperature breach above -10 degrees C."""

    simulator.temperature = -9.0

    simulator.fault_overrides = {
        "temperature_c": -9.0
    }

    print("[FAULT] Temperature fault triggered.")
    return simulator.generate_reading()


async def trigger_triple_fault_benchmark(
    simulator,
    correlation_check=None,
    packet_callback=None
):
    """
    Trigger three faults at five-second intervals.

    Schedule:
    ACCESS       -> 0 seconds
    POWER        -> 5 seconds
    TEMPERATURE  -> 10 seconds

    Benchmark window ends at 15 seconds.

    Each packet can be stored using packet_callback.
    Correlation can be checked using correlation_check.
    """

    print("\nStarting 15-second triple-fault benchmark...")

    start_time = time.monotonic()

    faults = [
        ("ACCESS", trigger_access_fault),
        ("POWER", trigger_power_fault),
        ("TEMPERATURE", trigger_temperature_fault)
    ]

    packets = []
    alert_detected = False
    alert_details = None
    latency = None

    for index, (name, trigger) in enumerate(faults):

        packet = trigger(simulator)
        packets.append(packet)

        print(f"\n{name} reading:")
        print(packet)

        # Store packet first
        if packet_callback is not None:
            result = packet_callback(packet)

            if asyncio.iscoroutine(result):
                await result

        # Check correlation engine
        if correlation_check is not None:
            result = correlation_check(packet)

            if asyncio.iscoroutine(result):
                result = await result

            if result:
                alert_detected = True
                alert_details = result
                latency = time.monotonic() - start_time

                print(
                    f"\n[CORRELATED ALERT] Detected after "
                    f"{latency:.2f} seconds."
                )

                # Stop once the alert is detected.
                break

        # Wait five seconds before the next fault.
        if index < len(faults) - 1:
            await asyncio.sleep(5)

    # Complete the 15-second benchmark window if no alert
    # has been detected before the end of the fault sequence.
    elapsed = time.monotonic() - start_time

    if not alert_detected and elapsed < 15:
        await asyncio.sleep(15 - elapsed)

    total_duration = time.monotonic() - start_time

    print("\nTriple-fault benchmark completed.")
    print(f"Packets generated: {len(packets)}")
    print(f"Total duration: {total_duration:.2f} seconds")

    if correlation_check is None:
        print("[INFO] Correlation engine is not connected.")
    elif alert_detected:
        print("[SUCCESS] Correlated alert detected.")
    else:
        print("[WARNING] No correlated alert detected.")

    return {
        "latency": latency,
        "packets": packets,
        "alert_detected": alert_detected,
        "alert_details": alert_details,
        "total_duration": total_duration
    }
