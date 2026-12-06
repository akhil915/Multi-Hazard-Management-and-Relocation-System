"""
Emergency Alerts Router
"""

import os
import json
from datetime import datetime
from fastapi import APIRouter
from typing import List
from ..models.schemas import AlertItem
from ..services.risk_service import risk_engine

router = APIRouter(prefix="/api/alerts", tags=["Emergency Alerts"])

DATA_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "settlements_demo.json"))

@router.get("", response_model=List[AlertItem])
def get_recent_alerts():
    alerts = []
    if os.path.exists(DATA_PATH):
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            settlements = json.load(f)
            
        for loc in settlements:
            score = risk_engine.calculate_risk_score(loc)
            tier, _ = risk_engine.get_risk_tier(score)
            
            if tier == "Critical":
                rf = loc.get("rainfall", 0)
                rl = loc.get("river_level", 0)
                sat = loc.get("soil_saturation_index", 0.5)
                road = loc.get("road_access", "")
                
                alerts.append(AlertItem(
                    id=f"ALT-{loc['location_id']}",
                    timestamp="Active Now",
                    severity="critical",
                    location_id=loc["location_id"],
                    village_name=loc["village_name"],
                    region=loc["region"],
                    title=f"DEMO CRITICAL RISK: {loc['village_name']}",
                    message=f"Demo heuristic risk score {score:.0f}/100. Sample rainfall: {rf}mm and river level: {rl}m. Road access: {road}. Not a verified live warning.",
                    trigger_factor="Demo threshold from sample flood and landslide inputs"
                ))
            elif tier == "High":
                alerts.append(AlertItem(
                    id=f"ALT-{loc['location_id']}",
                    timestamp="Active Warning",
                    severity="warning",
                    location_id=loc["location_id"],
                    village_name=loc["village_name"],
                    region=loc["region"],
                    title=f"DEMO HIGH-RISK ADVISORY: {loc['village_name']}",
                    message=f"Demo heuristic risk score {score:.0f}/100. Sample catchment conditions only; this is not a verified live warning.",
                    trigger_factor="Demo threshold from sample rainfall and river inputs"
                ))

    # Sort critical first
    alerts.sort(key=lambda x: 0 if x.severity == "critical" else 1)
    return alerts
