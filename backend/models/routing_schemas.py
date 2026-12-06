from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RouteDestination(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    shelter_id: Optional[str] = None
    shelter_name: Optional[str] = None


class RouteRequest(BaseModel):
    origin_latitude: float = Field(..., ge=-90, le=90)
    origin_longitude: float = Field(..., ge=-180, le=180)
    destination_latitude: float = Field(..., ge=-90, le=90)
    destination_longitude: float = Field(..., ge=-180, le=180)
    hazard_geometry: Optional[Dict[str, Any]] = None


class MultiRouteRequest(BaseModel):
    origin_latitude: float = Field(..., ge=-90, le=90)
    origin_longitude: float = Field(..., ge=-180, le=180)
    destinations: List[RouteDestination] = Field(..., min_length=1, max_length=20)
    hazard_geometry: Optional[Dict[str, Any]] = None
