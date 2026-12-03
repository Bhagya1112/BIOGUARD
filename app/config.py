
"""
BIOGUARD - Project Configuration

This file stores common configuration settings
used throughout the application.
"""

from pathlib import Path

# Root directory of the project
BASE_DIR = Path(__file__).resolve().parent.parent

# Database configuration
DATABASE_DIR = BASE_DIR / "data"
DATABASE_PATH = DATABASE_DIR / "bioguard.db"

DATABASE_DIR.mkdir(parents=True, exist_ok=True)

# Sensor simulation settings
SIMULATION_TICK_RATE = 2      # Seconds
SIMULATION_INTERVAL = SIMULATION_TICK_RATE  # seconds

# Default sensor status
DEFAULT_SENSOR_STATUS = "ONLINE"

# API configuration
API_TITLE = "BIOGUARD API"
API_VERSION = "1.0.0"


# Server configuration
SERVER_PORT = 8000

# Default hardware device
DEFAULT_DEVICE_ID = "BIOGUARD-NODE-01"

# Normal sensor baseline values
BASELINE_TEMPERATURE = -20.0  # Celsius
BASELINE_HUMIDITY = 45.0      # Percentage RH
BASELINE_CURRENT = 1.8        # Amperes
BASELINE_VOLTAGE = 230.0      # Volts

# Simulation tick rate

    
