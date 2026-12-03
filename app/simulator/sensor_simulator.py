
"""
BIOGUARD Virtual ESP32 Sensor Simulator
Simulates five sensor channels and asynchronously transmits
readings to the BIOGUARD FastAPI ingestion endpoint.
"""

import asyncio
import random
import time

import httpx


class SensorSimulator:

    def __init__(self, device_id="BIOGUARD-NODE-01"):
        self.device_id = device_id
        self.sequence_num = 0

        # Normal sensor baselines
        self.temperature = -20.0
        self.humidity = 45.0
        self.voltage = 230.0

        # Door state
        self.door_open = False
        self.door_open_duration = 0

        # Compressor state
        self.compressor_running = True
        self.compressor_start_time = time.time()
        self.compressor_state_since = time.time()
        self.inrush_duration = 2.0

        # Automatic compressor duty cycle
        self.compressor_on_duration = 30.0
        self.compressor_off_duration = 10.0

        self.last_update = time.time()
        self.ambient_temperature = 22.0
        self.cooling_constant = 0.015

        self.badge_event = "NONE"

        # Fault injection overrides
        self.fault_overrides = {}

        # Local BIOGUARD API endpoint
        self.ingestion_url = (
            "http://127.0.0.1:8000/api/telemetry/ingest"
        )

    def set_door(self, is_open):
        """Manually control the virtual door."""
        self.door_open = bool(is_open)

        if not self.door_open:
            self.door_open_duration = 0

    def set_badge_event(self, event):
        """Set the latest badge event."""
        allowed = [
            "NONE",
            "BADGE_SUCCESS",
            "BADGE_FAILED",
            "DOOR_FORCED"
        ]

        if event not in allowed:
            raise ValueError("Invalid badge event")

        self.badge_event = event

    def set_compressor(self, is_running):
        """Manually control the virtual compressor."""
        is_running = bool(is_running)

        if is_running != self.compressor_running:
            self.compressor_running = is_running
            self.compressor_state_since = time.time()

            if is_running:
                self.compressor_start_time = time.time()

    def update_compressor_cycle(self):
        """Automatically switch compressor between ON and OFF."""
        current_time = time.time()

        if self.compressor_running:
            duration = self.compressor_on_duration
        else:
            duration = self.compressor_off_duration

        elapsed = current_time - self.compressor_state_since

        if elapsed >= duration:
            self.set_compressor(not self.compressor_running)

    def update_temperature(self, elapsed):
        """Apply Newton's law of heating when the door is open."""
        if self.door_open:
            temperature_change = (
                self.cooling_constant
                * (self.ambient_temperature - self.temperature)
                * elapsed
            )
            self.temperature += temperature_change
        else:
            temperature_change = (
                self.cooling_constant
                * (-20.0 - self.temperature)
                * elapsed
            )
            self.temperature += temperature_change

        self.temperature += random.gauss(0, 0.15)

    def update_humidity(self, elapsed):
        """Simulate humidity drift."""
        if self.door_open:
            self.humidity += 0.08 * elapsed
        else:
            self.humidity += (
                (45.0 - self.humidity) * 0.02 * elapsed
            )

        self.humidity += random.gauss(0, 0.3)
        self.humidity = max(0.0, min(100.0, self.humidity))

    def get_current(self):
        """Simulate compressor current and startup inrush."""
        if not self.compressor_running:
            return 0.2

        elapsed_since_start = (
            time.time() - self.compressor_start_time
        )

        if elapsed_since_start <= self.inrush_duration:
            return 3.2

        return 1.8

    def generate_reading(self):
        """Generate one complete sensor packet."""
        current_time = time.time()
        elapsed = max(0.1, current_time - self.last_update)
        self.last_update = current_time

        self.sequence_num += 1

        self.update_temperature(elapsed)
        self.update_humidity(elapsed)

        if self.door_open:
            self.door_open_duration += round(elapsed)
        else:
            self.door_open_duration = 0

        self.update_compressor_cycle()

        voltage = 230.0 + random.uniform(-2.5, 2.5)

        readings = {
            "temperature_c": round(self.temperature, 2),
            "humidity_rh": round(self.humidity, 2),
            "door_open": self.door_open,
            "door_open_duration_s": self.door_open_duration,
            "current_a": round(self.get_current(), 2),
            "voltage_v": round(voltage, 2),
            "badge_event": self.badge_event
        }

        if self.fault_overrides:
            readings.update(self.fault_overrides)
            self.fault_overrides.clear()

        self.badge_event = "NONE"

        return {
            "device_id": self.device_id,
            "timestamp": int(current_time),
            "readings": readings,
            "buffered": False,
            "sequence_num": self.sequence_num
        }

    async def transmit_packet(self, packet, client):
        """Send one packet to the BIOGUARD ingestion API."""

        payload = {
            **packet,
            # TEMPORARY: replace with the cybersecurity
            # developer's actual HMAC signing implementation.
            "signature": "SIMULATION-TEST"
        }

        response = await client.post(
            self.ingestion_url,
            json=payload
        )

        response.raise_for_status()

        print(
            f"[TRANSMITTED] Sequence {packet['sequence_num']} "
            f"| Status: {response.status_code}"
        )

        return response.json()

    async def run(self, transmit_callback=None, interval=2):
        """
        Run the simulator continuously.

        If a callback is supplied, use it.
        Otherwise, transmit directly to the local API.
        """

        print("BIOGUARD Sensor Simulator started.")

        if transmit_callback is not None:
            while True:
                packet = self.generate_reading()

                try:
                    result = transmit_callback(packet)

                    if asyncio.iscoroutine(result):
                        await result

                    print(
                        f"[CALLBACK] Sequence "
                        f"{packet['sequence_num']} processed."
                    )

                except Exception as error:
                    print(f"[TRANSMISSION ERROR] {error}")

                await asyncio.sleep(interval)

        else:
            async with httpx.AsyncClient(timeout=5.0) as client:
                while True:
                    packet = self.generate_reading()

                    try:
                        await self.transmit_packet(packet, client)

                    except httpx.HTTPError as error:
                        print(
                            f"[TRANSMISSION ERROR] {error}"
                        )

                    await asyncio.sleep(interval)


if __name__ == "__main__":

    simulator = SensorSimulator()

    try:
        asyncio.run(simulator.run(interval=2))

    except KeyboardInterrupt:
        print("\nBIOGUARD Simulator stopped.")
