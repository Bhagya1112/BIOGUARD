
from fastapi import FastAPI

from app.api.telemetry import router as telemetry_router
from app.api.simulation import router as simulation_router

app = FastAPI(
    title="BIOGUARD API",
    version="1.0.0",
    description="Smart Laboratory Safety and Monitoring System"
)

app.include_router(telemetry_router)
app.include_router(simulation_router)


@app.get("/")
def home():
    return {"message": "BIOGUARD API is running successfully"}


@app.get("/health")
def health():
    return {"status": "healthy"}
