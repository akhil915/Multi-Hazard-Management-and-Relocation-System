"""Nationwide population, hazard, shelter, and evacuation data endpoints."""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from ..services.india_data_service import india_data_service


router = APIRouter(prefix="/api/india", tags=["India-wide Data Infrastructure"])


@router.get("/population")
def get_population_records(
    location_id: Optional[str] = None,
    geography_level: Optional[str] = None,
    limit: int = 500,
    offset: int = 0,
):
    return india_data_service.get_population_records(
        location_id=location_id,
        geography_level=geography_level,
        limit=limit,
        offset=offset,
    )


@router.get("/population/coverage")
def get_population_coverage():
    return india_data_service.get_population_coverage()


@router.get("/hazards/datasets")
def get_hazard_datasets(
    hazard_type: Optional[str] = None,
):
    return india_data_service.get_hazard_datasets(hazard_type)


@router.get("/hazards/exposure")
def get_hazard_exposure(
    location_id: Optional[str] = None,
    hazard_type: Optional[str] = None,
    limit: int = 500,
    offset: int = 0,
):
    return india_data_service.get_hazard_exposures(
        location_id=location_id,
        hazard_type=hazard_type,
        limit=limit,
        offset=offset,
    )


@router.get("/shelters")
def get_verified_shelter_inventory(
    limit: int = 500,
    offset: int = 0,
):
    return india_data_service.get_verified_shelters(limit=limit, offset=offset)


@router.get("/shelters/assignments")
def get_nationwide_shelter_assignments(
    evacuation_proportion: float = 0.30,
    max_distance_km: float = 50.0,
):
    try:
        return india_data_service.get_nationwide_shelter_assignments(
            evacuation_proportion=evacuation_proportion,
            max_distance_km=max_distance_km,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))


@router.get("/evacuation/demand")
def get_evacuation_demand(
    hazard_type: str = "flood",
    evacuation_proportion: float = 0.30,
    state_boundary_id: Optional[str] = None,
):
    try:
        return india_data_service.get_evacuation_demand(
            hazard_type=hazard_type,
            evacuation_proportion=evacuation_proportion,
            state_boundary_id=state_boundary_id,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
