"""
Locations Router for SIH26191
"""

from copy import error
import os
import json
from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional

from requests.packages import target
from ..models.schemas import LocationScore, LocationDetail
from ..services.risk_service import risk_engine
from ..services.relocation_service import relocation_engine
from ..services.weather_service import weather_service
from ..services.geocoding_service import search_location

router = APIRouter(prefix="/api/locations", tags=["Locations"])

DATA_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "settlements_demo.json"))
RIVERS_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "rivers_demo.json"))

def load_settlements() -> list:
    if os.path.exists(DATA_PATH):
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def enrich_location(loc: dict) -> dict:
    hazard_scores = risk_engine.calculate_hazard_scores(loc)
    score = hazard_scores["overall"]
    if score is None:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Insufficient environmental data to assess location "
                f"'{loc.get('location_id', 'unknown')}'."
            )
        )

    tier, color = risk_engine.get_risk_tier(score)
    p_num, p_lbl, reasons = relocation_engine.calculate_relocation_priority(
        loc, score, tier
    )
    factors = risk_engine.get_main_risk_factors(loc)
    actions = risk_engine.get_recommended_actions(tier, loc)

    enriched = dict(loc)
    enriched.update({
        "risk_score": score,
        "risk_level": tier,
        "risk_color": color,
        "hazard_scores": hazard_scores,
        "relocation_priority": p_num,
        "relocation_priority_label": p_lbl,
        "relocation_reasons": reasons,
        "main_risk_factors": factors,
        "recommended_actions": actions
    })
    enriched.update(relocation_engine.get_location_shelter_assignment(loc))
    return enriched

@router.get("", response_model=List[LocationScore])
def get_all_locations(
    risk_level: Optional[str] = Query(None, description="Filter by risk tier (Low, Moderate, High, Critical)"),
    region: Optional[str] = Query(None, description="Filter by region")
):
    settlements = load_settlements()
    results = []
    for loc in settlements:
        enriched = enrich_location(loc)
        if risk_level and enriched["risk_level"].lower() != risk_level.lower():
            continue
        if region and region.lower() not in enriched.get("region", "").lower():
            continue
        results.append(enriched)
    return results


@router.get("/search")
def search_locations(
    q: str = Query(..., min_length=3, max_length=120)
):
    try:
        results = search_location(q)

        return {
            "query": q,
            "count": len(results),
            "source": "OpenStreetMap Nominatim",
            "attribution": "© OpenStreetMap contributors",
            "results": results
        }

    except RuntimeError as error:
        raise HTTPException(
            status_code=502,
            detail=str(error)
        )


@router.get("/weather")
def get_weather_for_coordinates(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180)
):
    try:
        return weather_service.get_live_weather(lat, lon)

    except (RuntimeError, ValueError) as error:
        raise HTTPException(
            status_code=502,
            detail=str(error)
        )


@router.get("/history/rainfall")
def get_historical_rainfall(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    start_date: str = Query(...),
    end_date: str = Query(...)
):
    try:
        return weather_service.get_historical_rainfall(
            lat, lon, start_date, end_date
        )
    except (RuntimeError, ValueError) as error:
        raise HTTPException(status_code=502, detail=str(error))


@router.get("/{location_id}", response_model=LocationDetail)
def get_location_by_id(location_id: str):

    settlements = load_settlements()

    target = next(
        (loc for loc in settlements
         if loc.get("location_id") == location_id),
        None
    )

    if not target:
        raise HTTPException(
            status_code=404,
            detail=f"Location with ID '{location_id}' not found"
        )

    # 1. Fetch live weather first
    try:
        weather = weather_service.get_live_weather(
            target["latitude"],
            target["longitude"]
        )
    except (RuntimeError, ValueError) as error:
        raise HTTPException(status_code=502, detail=str(error))

    # 2. Copy existing location data
    live_location = dict(target)

    # 3. Update with actual weather observations
    live_location["rainfall"] = (
        weather["current"]["rainfall_24h_mm"]
    )

    live_location["temperature"] = (
        weather["current"]["temperature_c"]
    )

    # 4. Calculate risk AFTER updating live weather
    enriched = enrich_location(live_location)

    # 5. Retrieve nearest shelter
    scored_locations = []
    for location in settlements:
        if location.get("location_id") == location_id:
            scored_locations.append(enriched)
            continue
        location_score = risk_engine.calculate_risk_score(location)
        location_tier, _ = risk_engine.get_risk_tier(location_score)
        scored_location = dict(location)
        scored_location.update({
            "risk_score": location_score,
            "risk_level": location_tier,
        })
        scored_locations.append(scored_location)

    shelter_assessments = {
        item["shelter_id"]: item
        for item in relocation_engine.assess_all_shelters(scored_locations)
    }
    shelter_id = enriched.get("nearest_shelter_id")
    shelter = relocation_engine.get_shelter_by_id(shelter_id)
    if shelter and shelter_id in shelter_assessments:
        shelter = {**shelter, **shelter_assessments[shelter_id]}

    enriched["nearest_shelter"] = shelter

    enriched["data_source_tag"] = (
        f"{weather['source']} | "
        "24-hour observed rainfall | Rule-Based Risk Engine"
    )

    return enriched

@router.get("/gis/rivers")
def get_river_network():
    """
    Returns GeoJSON layer of regional rivers for GIS visualization.
    """
    if os.path.exists(RIVERS_PATH):
        with open(RIVERS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"type": "FeatureCollection", "features": []}
