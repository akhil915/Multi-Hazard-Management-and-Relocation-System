"""
Shelters & Carrying Capacity Router
"""

import os
import json
import requests
from fastapi import APIRouter, HTTPException, Query
from typing import List
from ..models.schemas import ShelterCapacity, ShelterCapacitySummary
from ..services.relocation_service import relocation_engine
from ..services.risk_service import risk_engine
from ..services.routing_service import routing_service

router = APIRouter(prefix="/api/shelters", tags=["Shelters & Carrying Capacity"])

DATA_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "settlements_demo.json"))

def get_evaluated_locations():
    if os.path.exists(DATA_PATH):
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            raw = json.load(f)
            evaluated = []
            for loc in raw:
                score = risk_engine.calculate_risk_score(loc)
                tier, color = risk_engine.get_risk_tier(score)
                loc_copy = dict(loc)
                loc_copy["risk_score"] = score
                loc_copy["risk_level"] = tier
                evaluated.append(loc_copy)
            return evaluated
    return []

@router.get("", response_model=List[ShelterCapacity])
@router.get("/capacity", response_model=List[ShelterCapacity])
def get_shelter_carrying_capacity():
    locations = get_evaluated_locations()
    shelters_assessed = relocation_engine.assess_all_shelters(locations)
    return shelters_assessed

@router.get("/summary", response_model=ShelterCapacitySummary)
def get_shelter_capacity_summary():
    locations = get_evaluated_locations()
    return relocation_engine.assess_capacity(locations)


@router.get("/provenance")
def get_shelter_provenance():
    return {
        "demo_inventory": {
            "status": "DEMONSTRATION/SYNTHETIC",
            "count": len(relocation_engine.shelters),
            "source": "Existing TRINETRA shelters_demo.json",
            "verified_shelter_status": False,
            "coordinates": "synthetic-demonstration",
            "capacities": "synthetic-demonstration",
            "suitable_for_demo": True,
            "nationwide_coverage": False,
        },
        "nationwide_verified_inventory": {
            "status": "Unavailable",
            "count": 0,
            "source": "No verified national shelter source imported",
            "limitations": [
                "Government/state datasets require source-by-source verification.",
                "Schools or community buildings are not operational shelters.",
                "No nationwide capacity or availability is assumed.",
            ],
        },
        "potential_osm_inventory": {
            "status": "Query-on-demand",
            "verification_status": "unverified",
            "license": "ODbL 1.0",
            "attribution": "© OpenStreetMap contributors",
        },
    }


@router.get("/demo")
def get_demo_shelter_inventory():
    items = []
    for shelter in relocation_engine.shelters:
        items.append({
            **shelter,
            "data_status": "DEMONSTRATION/SYNTHETIC",
            "verification_status": "synthetic-demo",
            "capacity_status": "synthetic",
            "availability_status": "synthetic",
            "source": "backend/data/shelters_demo.json",
            "coordinate_status": "synthetic-demonstration",
        })
    return {
        "status": "DEMONSTRATION/SYNTHETIC",
        "count": len(items),
        "items": items,
        "limitations": [
            "Not verified real Indian shelter data.",
            "Suitable only for demonstrating allocation and shortages.",
            "Operational availability and suitability are not confirmed.",
        ],
    }


@router.get("/potential")
def get_potential_osm_shelters(
    west: float = Query(..., ge=-180, le=180),
    south: float = Query(..., ge=-90, le=90),
    east: float = Query(..., ge=-180, le=180),
    north: float = Query(..., ge=-90, le=90),
):
    if west >= east or south >= north:
        raise HTTPException(
            status_code=422,
            detail="Bounding box must have west < east and south < north.",
        )
    width = east - west
    height = north - south
    if width * height > 25:
        raise HTTPException(
            status_code=422,
            detail="Bounding box is too large; use a smaller viewport.",
        )
    query = (
        "[out:json][timeout:25];("
        "node[\"amenity\"=\"shelter\"]"
        f"({south},{west},{north},{east});"
        "way[\"amenity\"=\"shelter\"]"
        f"({south},{west},{north},{east});"
        "relation[\"amenity\"=\"shelter\"]"
        f"({south},{west},{north},{east});"
        "node[\"emergency\"=\"shelter\"]"
        f"({south},{west},{north},{east});"
        "way[\"emergency\"=\"shelter\"]"
        f"({south},{west},{north},{east});"
        "node[\"social_facility\"=\"shelter\"]"
        f"({south},{west},{north},{east});"
        "way[\"social_facility\"=\"shelter\"]"
        f"({south},{west},{north},{east});"
        ");out center tags;"
    )
    try:
        response = requests.post(
            "https://overpass-api.de/api/interpreter",
            data={"data": query},
            timeout=35,
            headers={"User-Agent": "Trinetra-Disaster-Management/1.0"},
        )
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as error:
        return {
            "status": "unavailable",
            "count": None,
            "items": [],
            "verification_status": "unverified",
            "reason": f"Potential shelter service unavailable: {error}",
            "limitations": [
                "Potential facilities are not verified operational shelters.",
                "Capacity, availability, accessibility, and authority are unknown.",
            ],
        }

    items = []
    for element in payload.get("elements", []):
        latitude = element.get("lat")
        longitude = element.get("lon")
        center = element.get("center")
        if center:
            latitude = center.get("lat")
            longitude = center.get("lon")
        if latitude is None or longitude is None:
            continue
        tags = element.get("tags") or {}
        items.append({
            "osm_id": element["id"],
            "osm_type": element["type"],
            "name": tags.get("name") or "Unnamed potential shelter",
            "facility_type": (
                tags.get("amenity")
                or tags.get("emergency")
                or tags.get("social_facility")
                or "unknown"
            ),
            "latitude": latitude,
            "longitude": longitude,
            "capacity": None,
            "available_capacity": None,
            "accessibility": tags.get("wheelchair"),
            "availability_status": "unknown",
            "verification_status": "unverified",
            "responsible_authority": tags.get("operator"),
            "source": "OpenStreetMap Overpass",
            "source_url": "https://overpass-api.de/",
            "license": "ODbL 1.0",
            "attribution": "© OpenStreetMap contributors",
            "data_status": "potential-facility-not-verified",
        })
    return {
        "status": "available",
        "count": len(items),
        "items": items,
        "verification_status": "unverified",
        "source": "OpenStreetMap Overpass",
        "license": "ODbL 1.0",
        "attribution": "© OpenStreetMap contributors",
        "limitations": [
            "Potential facilities are not confirmed operational evacuation shelters.",
            "Capacity and current availability are unknown.",
            "Suitability and responsible authority require local verification.",
        ],
    }


@router.get("/{location_id}/route")
def get_assigned_shelter_route(location_id: str):
    location = next(
        (
            loc for loc in get_evaluated_locations()
            if loc.get("location_id") == location_id
        ),
        None,
    )
    if location is None:
        raise HTTPException(status_code=404, detail="Settlement not found.")
    assignment = relocation_engine.get_location_shelter_assignment(location)
    shelter_id = assignment["nearest_shelter_id"]
    if shelter_id is None:
        return {
            "status": "unavailable",
            "location_id": location_id,
            "assignment_status": "unassigned",
            "route": None,
            "reason": "No existing demo shelter is assigned to this settlement.",
        }
    shelter = relocation_engine.get_shelter_by_id(shelter_id)
    if shelter is None:
        raise HTTPException(status_code=404, detail="Assigned shelter not found.")
    try:
        route = routing_service.get_route(
            location["latitude"],
            location["longitude"],
            shelter["latitude"],
            shelter["longitude"],
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
    return {
        "status": route["status"],
        "location_id": location_id,
        "assignment_status": assignment["shelter_assignment_status"],
        "shelter": {
            "shelter_id": shelter_id,
            "shelter_name": shelter["shelter_name"],
            "data_status": "DEMONSTRATION/SYNTHETIC",
        },
        "route": route,
    }
