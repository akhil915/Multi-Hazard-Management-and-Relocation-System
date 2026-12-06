from fastapi import APIRouter, HTTPException

from ..models.disaster_schemas import (
    DisasterScenarioRequest,
    ScenarioModificationRequest,
)
from ..services.disaster_assessment_service import disaster_assessment_engine


router = APIRouter(prefix="/api/disaster", tags=["Disaster Assessment"])


@router.post("/scenarios")
def create_disaster_scenario(request: DisasterScenarioRequest):
    return disaster_assessment_engine.create_scenario(request)


@router.get("/scenarios/{scenario_id}")
def get_disaster_scenario(scenario_id: str):
    scenario = disaster_assessment_engine.get_scenario(scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    return scenario


@router.post("/scenarios/{scenario_id}/modify")
def modify_disaster_scenario(
    scenario_id: str,
    request: ScenarioModificationRequest,
):
    if disaster_assessment_engine.get_scenario(scenario_id) is None:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    result = disaster_assessment_engine.modify_scenario(
        scenario_id,
        request.modifications,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    return result


@router.post("/scenarios/{scenario_id}/what-if")
def run_disaster_what_if(
    scenario_id: str,
    request: ScenarioModificationRequest,
):
    if disaster_assessment_engine.get_scenario(scenario_id) is None:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    result = disaster_assessment_engine.modify_scenario(
        scenario_id,
        request.modifications,
    )
    return {
        "base_scenario_id": scenario_id,
        "what_if_result": result,
    }


@router.get("/scenarios/{scenario_id}/affected-settlements")
def get_affected_settlements(scenario_id: str):
    scenario = disaster_assessment_engine.get_scenario(scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    return {
        "scenario_id": scenario_id,
        "affected_settlement_count": scenario["affected_settlement_count"],
        "items": scenario["affected_settlements"],
    }


@router.get("/scenarios/{scenario_id}/evacuation-demand")
def get_scenario_evacuation_demand(scenario_id: str):
    scenario = disaster_assessment_engine.get_scenario(scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    return {
        "scenario_id": scenario_id,
        "known_population": scenario["known_population"],
        "estimated_evacuation_demand": scenario["estimated_evacuation_demand"],
        "evacuation_percentage": scenario["evacuation_percentage"],
        "items": [
            {
                "location_id": row["location_id"],
                "settlement_name": row["settlement_name"],
                "known_population": row["known_population"],
                "estimated_exposed_population": row["estimated_exposed_population"],
                "evacuation_percentage": row["evacuation_percentage"],
                "estimated_evacuation_demand": row["estimated_evacuation_demand"],
                "remaining_population": row["remaining_population"],
                "priority": row["priority"],
                "data_confidence": row["data_confidence"],
            }
            for row in scenario["affected_settlements"]
        ],
    }


@router.get("/scenarios/{scenario_id}/shelter-suitability")
def get_shelter_suitability(scenario_id: str):
    scenario = disaster_assessment_engine.get_scenario(scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    return {
        "scenario_id": scenario_id,
        "items": scenario["allocation"]["shelters"],
        "data_status": "DEMONSTRATION/SYNTHETIC",
    }


@router.get("/scenarios/{scenario_id}/allocation")
def get_scenario_allocation(scenario_id: str):
    scenario = disaster_assessment_engine.get_scenario(scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    return {
        "scenario_id": scenario_id,
        "allocation": scenario["allocation"],
    }


@router.get("/scenarios/{scenario_id}/relocation")
def get_relocation_assignments(scenario_id: str):
    scenario = disaster_assessment_engine.get_scenario(scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    return {
        "scenario_id": scenario_id,
        "assignments": scenario["allocation"]["assignments"],
        "unassigned": scenario["allocation"]["unassigned"],
    }


@router.get("/scenarios/{scenario_id}/capacity")
def get_capacity_shortages(scenario_id: str):
    scenario = disaster_assessment_engine.get_scenario(scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    allocation = scenario["allocation"]
    return {
        "scenario_id": scenario_id,
        "additional_shelter_capacity_required": allocation[
            "additional_shelter_capacity_required"
        ],
        "unassigned_evacuees": allocation["unassigned_evacuees"],
        "overloaded_shelters": allocation["overloaded_shelters"],
    }


@router.get("/scenarios/{scenario_id}/alternatives")
def get_alternative_shelters(scenario_id: str):
    scenario = disaster_assessment_engine.get_scenario(scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    return {
        "scenario_id": scenario_id,
        "items": [
            {
                "origin_location_id": row["origin_location_id"],
                "alternatives": row["alternative_shelters"],
            }
            for row in scenario["allocation"]["assignments"]
        ],
    }


@router.get("/scenarios/{scenario_id}/routes")
def get_relocation_routes(scenario_id: str):
    scenario = disaster_assessment_engine.get_scenario(scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    routes = []
    for assignment in scenario["allocation"]["assignments"]:
        routes.extend([
            {
                "origin_location_id": assignment["origin_location_id"],
                "destination_shelter_id": destination["shelter_id"],
                "destination_shelter_name": destination["shelter_name"],
                "distance_km": destination["distance_km"],
                "route_type": destination["route_type"],
                "estimated_travel_time_minutes": destination[
                    "estimated_travel_time_minutes"
                ],
                "assignment_status": destination["assignment_status"],
                "limitations": destination["limitations"],
            }
            for destination in assignment["destinations"]
        ])
    return {
        "scenario_id": scenario_id,
        "route_type": "straight-line-provisional",
        "items": routes,
    }


@router.get("/scenarios/{scenario_id}/recommendations")
def get_scenario_recommendations(scenario_id: str):
    scenario = disaster_assessment_engine.get_scenario(scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    return {
        "scenario_id": scenario_id,
        "items": scenario["recommendations"],
    }
