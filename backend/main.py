"""
SIH26191 FastAPI Main Application Server
Multi-Hazard Red Zone Identification, Carrying Capacity Assessment & Relocation System
"""

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from backend.services.disaster_service import (
    get_recent_disasters,
    get_imd_district_warnings
)
from .routes import (
    locations,
    risk,
    simulation,
    dashboard,
    shelters,
    alerts,
    glof,
    india,
    data_infrastructure,
    disaster_assessment,
    geographic_simulation,
    routing,
)
from fastapi import Query, HTTPException
load_dotenv()

app = FastAPI(
    title="SIH26191 Hazard Red Zone & Relocation Decision Support System",
    description="Intelligent Identification of Hazard-Based Red Zones, Carrying Capacity Assessment, and Immediate Relocation Needs for Vulnerable Habitations",
    version="1.0.0-prototype"
)

# Enable CORS for Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register Routers
app.include_router(dashboard.router)
app.include_router(locations.router)
app.include_router(risk.router)
app.include_router(simulation.router)
app.include_router(shelters.router)
app.include_router(alerts.router)
app.include_router(glof.router)
app.include_router(india.router)
app.include_router(data_infrastructure.router)
app.include_router(disaster_assessment.router)
app.include_router(geographic_simulation.router)
app.include_router(routing.router)

@app.get("/api/disasters/recent", tags=["Disaster Monitoring"])
def recent_disasters(days: int = Query(30, ge=1, le=90)):
    try:
        return get_recent_disasters(days)
    except RuntimeError as error:
        raise HTTPException(status_code=502, detail=str(error))


@app.get("/api/disasters/imd-warnings", tags=["Disaster Monitoring"])
def imd_warnings():
    try:
        return get_imd_district_warnings()
    except RuntimeError as error:
        raise HTTPException(status_code=502, detail=str(error))

@app.get("/", tags=["Root"])
def root_status():
    return {
        "system": "SIH26191 Multi-Hazard Risk & Relocation System",
        "status": "ONLINE",
        "version": "0.3.0-prototype",
        "endpoints": {
            "dashboard": "/api/dashboard",
            "locations": "/api/locations",
            "rivers": "/api/locations/gis/rivers",
            "risk_predict": "/api/risk/predict",
            "risk_factors": "/api/risk/factors",
            "simulate": "/api/simulate",
            "shelters_capacity": "/api/shelters/capacity",
            "shelters_capacity_summary": "/api/shelters/summary",
            "alerts": "/api/alerts",
            "glof_lakes": "/api/glof/lakes",
            "india_coverage": "/api/india/coverage",
            "india_settlements": "/api/india/settlements",
            "docs": "/docs"
        },
        "disclaimer": "DEMO DATA ONLY: For demonstration of SIH26191 decision-support architecture."
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
