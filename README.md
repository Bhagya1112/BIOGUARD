
# BIOGUARD

## Smart Laboratory Safety Monitoring System

BIOGUARD is a smart laboratory monitoring system designed to monitor important environmental and electrical parameters and identify potential safety incidents.

## Project Overview

The system monitors five important parameters:

1. Temperature
2. Humidity
3. Door Status
4. Electrical Current
5. Voltage

It collects sensor readings, stores the data and helps identify abnormal conditions through event correlation.

## Technology Stack

- Python
- SQLite
- Pydantic
- REST API
- Git and GitHub

## Project Structure

```text
BIOGUARD/
│
├── app/
│   ├── api/
│   └── simulator/
│
├── data/
├── docs/
├── firmware/
├── tests/
├── .gitignore
└── README.md
```

## Development Team

The project development is divided between two CSE developers.

### Developer 1
- Backend data ingestion
- Database management
- Virtual sensor simulation
- Fault injection
- Telemetry and simulation APIs

### Developer 2
- Correlation engine
- Incident management
- Biotechnology profiles
- Dashboard development

## Project Status

Currently under development.

## Repository

This repository contains the source code, documentation and testing components of BIOGUARD.
