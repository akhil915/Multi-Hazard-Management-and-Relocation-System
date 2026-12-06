from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class GeographicSimulationRequest(BaseModel):
    hazard_type: str = Field(..., min_length=2, max_length=40)
    name: Optional[str] = None
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    severity: float = Field(default=1.0, ge=0.1, le=3.0)
    parameters: Dict[str, Any] = Field(default_factory=dict)


class GeographicSimulationModification(BaseModel):
    severity: Optional[float] = Field(default=None, ge=0.1, le=3.0)
    parameters: Dict[str, Any] = Field(default_factory=dict)
