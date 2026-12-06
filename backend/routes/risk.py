"""
Risk Assessment & Prediction Router
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
from ..models.schemas import RiskPredictionResponse
from ..services.risk_service import risk_engine
from ..services.relocation_service import relocation_engine

router = APIRouter(prefix="/api/risk", tags=["Risk & Prediction"])

class CustomPredictionInput(BaseModel):
    rainfall: float = Field(..., ge=0, description="Rainfall in mm (24h)")
    river_level: float = Field(..., ge=0, description="River gauge level in meters")
    slope: float = Field(..., ge=0, le=90, description="Slope angle in degrees")
    distance_to_river: float = Field(..., ge=0, description="Distance to river in km")
    historical_flood_count: Optional[int] = Field(default=None, ge=0, description="Historical flood count")
    historical_landslide_count: Optional[int] = Field(default=None, ge=0, description="Historical landslide count")
    elevation: float = Field(default=1000.0, description="Elevation in meters")
    soil_saturation_index: Optional[float] = Field(default=None, ge=0, le=1, description="Soil saturation (0.0 - 1.0)")
    population: int = Field(default=3000, ge=0, description="Population at coordinate")
    road_access: str = Field(default="Moderate", description="Road access status")

@router.post("/predict", response_model=RiskPredictionResponse)
def predict_hazard_risk(input_data: CustomPredictionInput):
    loc_dict = input_data.model_dump()
    hazard_scores = risk_engine.calculate_hazard_scores(loc_dict)
    score = hazard_scores["overall"]
    if score is None:
        raise HTTPException(
            status_code=422,
            detail="Insufficient environmental data to calculate overall risk."
        )

    tier, color = risk_engine.get_risk_tier(score)
    p_num, p_lbl, reasons = relocation_engine.calculate_relocation_priority(loc_dict, score, tier)
    factors = risk_engine.get_main_risk_factors(loc_dict)
    actions = risk_engine.get_recommended_actions(tier, loc_dict)
    
    return {
        "risk_score": score,
        "risk_level": tier,
        "risk_color": color,
        "hazard_scores": hazard_scores,
        "relocation_priority": p_num,
        "relocation_priority_label": p_lbl,
        "relocation_reasons": reasons,
        "main_risk_factors": factors,
        "recommended_actions": actions,
        "scoring_method": risk_engine.meta["scoring_method"]
    }

@router.get("/factors")
def get_model_risk_factors():
    return {
        "model_name": risk_engine.meta["model_name"],
        "scoring_method": risk_engine.meta["scoring_method"],
        "description": risk_engine.meta["description"],
        "metrics": risk_engine.meta.get("metrics", {}),
        "feature_importances": risk_engine.meta.get("feature_importances", {}),
        "score_tiers": risk_engine.meta.get("score_tiers", {
            "Low": [0, 25],
            "Moderate": [26, 50],
            "High": [51, 75],
            "Critical": [76, 100]
        }),
        "features": risk_engine.meta.get("features", [])
    }
