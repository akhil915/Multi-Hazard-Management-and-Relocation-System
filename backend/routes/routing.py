from fastapi import APIRouter, HTTPException, Query

from ..models.routing_schemas import RouteRequest, MultiRouteRequest
from ..services.routing_service import routing_service


router = APIRouter(prefix="/api/routing", tags=["Evacuation Routing"])


@router.post("/route")
def get_evacuation_route(request: RouteRequest):
    try:
        return routing_service.get_route(
            request.origin_latitude,
            request.origin_longitude,
            request.destination_latitude,
            request.destination_longitude,
            hazard_geometry=request.hazard_geometry,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))


@router.post("/routes")
def get_multiple_evacuation_routes(request: MultiRouteRequest):
    try:
        destinations = [
            destination.model_dump()
            for destination in request.destinations
        ]
        return routing_service.get_routes(
            request.origin_latitude,
            request.origin_longitude,
            destinations,
            hazard_geometry=request.hazard_geometry,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))


@router.get("/status")
def get_routing_status():
    return {
        "status": "available-with-fallback",
        "provider": "OSRM public demonstration routing",
        "base_url": routing_service.base_url,
        "route_types": ["ordinary-road-network"],
        "hazard_aware_routing": False,
        "hazard_intersection_check": True,
        "limitations": [
            "Public OSRM availability and rate limits are external.",
            "No road closures or hazard avoidance data are integrated.",
            "Routes are ordinary road-network routes, not disaster-validated routes.",
        ],
    }
