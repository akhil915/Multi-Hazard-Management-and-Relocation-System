"""Nationwide gazetteer coverage and map-data endpoints."""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from ..models.schemas import IndiaSettlement, IndiaSettlementPage
from ..services.india_data_service import india_data_service

router = APIRouter(prefix="/api/india", tags=["India-wide Data"])


@router.get("/coverage")
def get_india_coverage():
    try:
        return india_data_service.get_coverage()
    except (FileNotFoundError, OSError) as error:
        raise HTTPException(status_code=503, detail=str(error))


@router.get("/settlements", response_model=IndiaSettlementPage)
def get_india_settlements(
    west: Optional[float] = Query(None, ge=-180, le=180),
    south: Optional[float] = Query(None, ge=-90, le=90),
    east: Optional[float] = Query(None, ge=-180, le=180),
    north: Optional[float] = Query(None, ge=-90, le=90),
    q: Optional[str] = Query(None, min_length=2, max_length=120),
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    bbox_values = (west, south, east, north)
    if any(value is not None for value in bbox_values) and any(
        value is None for value in bbox_values
    ):
        raise HTTPException(
            status_code=422,
            detail="west, south, east, and north must be provided together.",
        )
    bbox = None
    if west is not None:
        if west >= east or south >= north:
            raise HTTPException(
                status_code=422,
                detail="Bounding box must have west < east and south < north.",
            )
        bbox = (west, south, east, north)
    try:
        return india_data_service.list_settlements(
            limit=limit,
            offset=offset,
            bbox=bbox,
            query=q,
        )
    except (FileNotFoundError, OSError) as error:
        raise HTTPException(status_code=503, detail=str(error))


@router.get("/settlements/{location_id}", response_model=IndiaSettlement)
def get_india_settlement(location_id: str):
    try:
        settlement = india_data_service.get_settlement(location_id)
    except (FileNotFoundError, OSError) as error:
        raise HTTPException(status_code=503, detail=str(error))
    if settlement is None:
        raise HTTPException(status_code=404, detail="Settlement not found.")
    return settlement


@router.get("/boundaries")
def get_india_boundaries(
    level: str = Query("state", pattern="^(state|district)$"),
    state_boundary_id: Optional[str] = Query(None, min_length=1),
):
    if level == "district" and not state_boundary_id:
        raise HTTPException(
            status_code=422,
            detail="state_boundary_id is required for district boundaries.",
        )
    try:
        return india_data_service.get_boundaries(level, state_boundary_id)
    except (FileNotFoundError, OSError) as error:
        raise HTTPException(status_code=503, detail=str(error))
