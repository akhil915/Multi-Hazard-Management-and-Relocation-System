from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class DisasterScenarioRequest(BaseModel):
    disaster_type: str = Field(..., min_length=2, max_length=40)
    name: Optional[str] = None
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    radius_km: float = Field(default=100, gt=0, le=5000)
    severity: float = Field(default=1.0, ge=0.1, le=3.0)
    evacuation_percentage: float = Field(default=0.30, ge=0, le=1)
    shelter_availability: float = Field(default=1.0, ge=0, le=1)
    shelter_capacity_multiplier: float = Field(default=1.0, gt=0, le=10)
    include_road_fallback: bool = True


class ScenarioModificationRequest(BaseModel):
    modifications: Dict[str, Any]
