from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from ..models.geographic_schemas import (
    GeographicSimulationModification,
    GeographicSimulationRequest,
)
from ..services.geographic_simulation_service import geographic_simulation_engine
from ..models.disaster_schemas import DisasterScenarioRequest
from ..services.disaster_assessment_service import disaster_assessment_engine
from ..services.relocation_service import relocation_engine
from ..services.routing_service import routing_service


router = APIRouter(prefix="/api/simulations", tags=["Geographic Hazard Simulations"])


@router.get("/hazards/discover")
def discover_location_hazards(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
):
    return geographic_simulation_engine.discover_hazards(latitude, longitude)


@router.post("")
def create_geographic_simulation(request: GeographicSimulationRequest):
    try:
        return geographic_simulation_engine.create_simulation(request)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))


@router.get("/{scenario_id}")
def get_geographic_simulation(scenario_id: str):
    result = geographic_simulation_engine.get_simulation(scenario_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Simulation not found.")
    return result


@router.post("/{scenario_id}/modify")
def modify_geographic_simulation(
    scenario_id: str,
    request: GeographicSimulationModification,
):
    try:
        existing = geographic_simulation_engine.get_simulation(scenario_id)
        if existing is None:
            raise HTTPException(status_code=404, detail="Simulation not found.")
        modified = geographic_simulation_engine.modify_simulation(
            scenario_id,
            severity=request.severity,
            parameters=request.parameters,
        )
        if modified is None:
            raise HTTPException(status_code=404, detail="Simulation not found.")
        modified["created_at"] = existing["created_at"]
        return modified
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))


@router.get("/{scenario_id}/impact")
def get_simulation_impact(scenario_id: str):
    result = geographic_simulation_engine.get_simulation(scenario_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Simulation not found.")
    return {
        "scenario_id": scenario_id,
        "hazard_type": result["hazard_type"],
        "data_status": result["data_status"],
        "impact_geometry": result["impact_geometry"],
        "affected_settlements": result["affected_settlements"],
        "affected_settlement_count": result["affected_settlement_count"],
        "known_population": result["known_population"],
        "affected_population": result["affected_population"],
        "estimated_evacuation_demand": result["estimated_evacuation_demand"],
        "building_exposure": result["building_exposure"],
        "roads_exposure": result["roads_exposure"],
        "limitations": result["limitations"],
    }


@router.post("/{scenario_id}/evacuation")
def continue_simulation_to_evacuation(
    scenario_id: str,
    evacuation_percentage: float = Query(0.30, ge=0, le=1),
):
    result = geographic_simulation_engine.get_simulation(scenario_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Simulation not found.")
    center = result["impact_center"]
    disaster_request = DisasterScenarioRequest(
        disaster_type=result["hazard_type"],
        name=f"Evacuation from {result['name']}",
        latitude=center["latitude"],
        longitude=center["longitude"],
        radius_km=float(
            result["parameters"].get(
                "wind_radius_km",
                result["parameters"].get(
                    "radius_km",
                    25.0 * result["severity"],
                ),
            )
        ),
        severity=result["severity"],
        evacuation_percentage=evacuation_percentage,
    )
    assessment = disaster_assessment_engine.create_scenario(disaster_request)
    assessment["geographic_simulation_id"] = scenario_id
    assessment["source_data_status"] = result["data_status"]
    affected_by_id = {
        row["location_id"]: row
        for row in assessment["affected_settlements"]
    }
    enriched_routes = []
    for assignment in assessment["allocation"]["assignments"]:
        origin = affected_by_id.get(assignment["origin_location_id"])
        if not origin:
            continue
        for destination in assignment["destinations"]:
            shelter = relocation_engine.get_shelter_by_id(
                destination["shelter_id"]
            )
            if shelter is None:
                continue
            route = routing_service.get_route(
                origin["latitude"],
                origin["longitude"],
                shelter["latitude"],
                shelter["longitude"],
                hazard_geometry=result["impact_geometry"],
            )
            enriched_routes.append({
                "origin_location_id": assignment["origin_location_id"],
                "destination_shelter_id": destination["shelter_id"],
                "route": route,
            })
    assessment["evacuation_routes"] = enriched_routes
    assessment["routing_status"] = (
        "available" if any(
            item["route"]["status"] == "available"
            for item in enriched_routes
        )
        else "unavailable"
    )
    assessment["routing_methodology"] = "Ordinary OSRM road-network routing"
    assessment["routing_limitations"] = [
        "No disaster road closures or hazard avoidance data are integrated.",
        "Hazard intersection is reported, not avoided.",
        "Synthetic shelter and evacuation data remain demonstration-only.",
    ]
    return assessment


@router.get("/{scenario_id}/buildings")
def get_simulation_buildings(
    scenario_id: str,
    west: float = Query(..., ge=-180, le=180),
    south: float = Query(..., ge=-90, le=90),
    east: float = Query(..., ge=-180, le=180),
    north: float = Query(..., ge=-90, le=90),
):
    result = geographic_simulation_engine.get_simulation(scenario_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Simulation not found.")
    if west >= east or south >= north:
        raise HTTPException(
            status_code=422,
            detail="Bounding box must have west < east and south < north.",
        )
    try:
        buildings = geographic_simulation_engine.query_building_footprints(
            west, south, east, north
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
    if buildings["status"] != "available":
        return buildings

    from shapely.geometry import shape

    hazard_geometry = shape(result["impact_geometry"])
    exposed = []
    for feature in buildings["features"]:
        building_geometry = shape(feature["geometry"])
        if hazard_geometry.intersects(building_geometry):
            intersection = hazard_geometry.intersection(building_geometry)
            feature = dict(feature)
            feature["properties"] = {
                **feature["properties"],
                "exposure_status": "intersects-model-geometry",
                "impact_category": "exposed",
                "confidence": "low-geographic-proximity",
                "occupancy": "unknown",
            }
            exposed.append(feature)

    return {
        "status": "available",
        "source": "OpenStreetMap Overpass",
        "license": "ODbL 1.0",
        "attribution": "© OpenStreetMap contributors",
        "count": len(exposed),
        "features": exposed,
        "limitations": [
            "Intersection with a model geometry is exposure, not confirmed damage.",
            "Building occupancy and structural vulnerability are unknown.",
        ],
    }


@router.get("/{scenario_id}/frames")
def get_simulation_frames(
    scenario_id: str,
    frames: int = Query(6, ge=2, le=12),
):
    result = geographic_simulation_engine.get_simulation(scenario_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Simulation not found.")
    if result["hazard_type"] not in (
        "flood",
        "extreme_rainfall",
        "earthquake",
        "cyclone",
    ):
        return {
            "scenario_id": scenario_id,
            "status": "unavailable",
            "frames": [],
            "note": "Progression is not implemented for this hazard.",
        }

    if result["hazard_type"] == "earthquake":
        geometries = [
            zone["geometry"]
            for zone in result.get("intensity_zones", [])
        ]
    elif result["hazard_type"] == "cyclone":
        geometries = []
        for index in range(frames):
            fraction = (index + 1) / frames
            zone_radius = (
                float(result["cyclone"]["wind_field_radius_km"]) * fraction
            )
            geometries.append(
                geographic_simulation_engine._ellipse_polygon(
                    result["impact_center"]["latitude"],
                    result["impact_center"]["longitude"],
                    zone_radius,
                    zone_radius * (1.10 - 0.05 * fraction),
                    result["cyclone"]["movement_direction_deg"],
                    points=32,
                )
            )
    else:
        from shapely.geometry import shape

        final_geometry = shape(result["impact_geometry"])
        center = result["impact_center"]
        final_area = final_geometry.area
        geometries = []
        for index in range(frames):
            fraction = (index + 1) / frames
            parameters = dict(result["parameters"])
            parameters["radius_km"] = (
                float(parameters.get("radius_km", 25.0 * result["severity"]))
                * fraction
            )
            temporary = geographic_simulation_engine._execute_flood(
                {
                    "name": result["name"],
                    "hazard_type": result["hazard_type"],
                    "severity": result["severity"],
                    "parameters": parameters,
                    "created_at": result["created_at"],
                },
                center["latitude"],
                center["longitude"],
                result["severity"],
                parameters,
            )
            geometries.append(temporary["impact_geometry"])

    return {
        "scenario_id": scenario_id,
        "status": "available",
        "frames": [
            {"frame": index + 1, "impact_geometry": geometry}
            for index, geometry in enumerate(geometries)
        ],
        "limitations": [
            "Earthquake frames represent schematic intensity zones.",
            "Flood frames represent a simplified spatial proxy, not hydraulic spread.",
        ],
    }
