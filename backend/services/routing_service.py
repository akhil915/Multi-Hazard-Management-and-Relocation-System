import math
import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

import requests
ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = ROOT / "backend" / "data" / "india_wide" / "india.sqlite3"


class RoutingService:
    def __init__(self, database_path: Path = DATABASE_PATH):
        self.database_path = Path(database_path)
        self.base_url = os.getenv(
            "OSRM_BASE_URL",
            "https://router.project-osrm.org",
        ).rstrip("/")
        self._lock = threading.Lock()
        self._ensure_cache()

    def _connect(self):
        connection = sqlite3.connect(self.database_path, timeout=30)
        connection.execute("PRAGMA busy_timeout=30000")
        return connection

    def _ensure_cache(self):
        with self._lock:
            try:
                with self._connect() as connection:
                    connection.execute(
                        """
                        CREATE TABLE IF NOT EXISTS routing_cache (
                            route_key TEXT PRIMARY KEY,
                            origin_lat REAL NOT NULL,
                            origin_lon REAL NOT NULL,
                            destination_lat REAL NOT NULL,
                            destination_lon REAL NOT NULL,
                            route_json TEXT NOT NULL,
                            retrieved_at TEXT NOT NULL
                        )
                        """
                    )
            except sqlite3.OperationalError:
                # Cache creation must not prevent API startup; route caching is optional.
                return

    @staticmethod
    def _validate_coordinate(latitude: float, longitude: float):
        try:
            latitude = float(latitude)
            longitude = float(longitude)
        except (TypeError, ValueError):
            raise ValueError("Latitude and longitude must be numeric.")
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ValueError("Latitude/longitude outside valid geographic bounds.")
        return latitude, longitude

    @staticmethod
    def _route_key(origin_lat, origin_lon, destination_lat, destination_lon):
        return (
            f"{origin_lat:.5f},{origin_lon:.5f}>"
            f"{destination_lat:.5f},{destination_lon:.5f}"
        )

    def get_route(
        self,
        origin_latitude: float,
        origin_longitude: float,
        destination_latitude: float,
        destination_longitude: float,
        hazard_geometry: Optional[Dict] = None,
        use_cache: bool = True,
    ) -> Dict:
        origin_latitude, origin_longitude = self._validate_coordinate(
            origin_latitude, origin_longitude
        )
        destination_latitude, destination_longitude = self._validate_coordinate(
            destination_latitude, destination_longitude
        )
        route_key = self._route_key(
            origin_latitude,
            origin_longitude,
            destination_latitude,
            destination_longitude,
        )

        route = None
        if use_cache:
            with self._lock:
                try:
                    with self._connect() as connection:
                        row = connection.execute(
                            "SELECT route_json FROM routing_cache WHERE route_key=?",
                            (route_key,),
                        ).fetchone()
                except sqlite3.OperationalError:
                    row = None
            if row:
                import json
                route = json.loads(row[0])
                route["cache"] = "hit"

        if route is None:
            url = (
                f"{self.base_url}/route/v1/driving/"
                f"{origin_longitude:.6f},{origin_latitude:.6f};"
                f"{destination_longitude:.6f},{destination_latitude:.6f}"
            )
            try:
                response = requests.get(
                    url,
                    params={
                        "overview": "full",
                        "steps": "false",
                        "geometries": "geojson",
                    },
                    timeout=12,
                    headers={"User-Agent": "Trinetra-Disaster-Management/1.0"},
                )
                response.raise_for_status()
                payload = response.json()
            except (requests.RequestException, ValueError) as error:
                return {
                    "status": "unavailable",
                    "reason": f"Road routing service unavailable: {error}",
                    "route_type": "road-network-unavailable",
                    "origin": {
                        "latitude": origin_latitude,
                        "longitude": origin_longitude,
                    },
                    "destination": {
                        "latitude": destination_latitude,
                        "longitude": destination_longitude,
                    },
                    "distance_km": None,
                    "duration_minutes": None,
                    "geometry": None,
                    "hazard_validation": {
                        "status": "not-performed",
                        "note": "No hazard-aware route analysis was available.",
                    },
                    "limitations": [
                        "No road route was returned.",
                        "Hazard conditions were not validated.",
                        "Ordinary road routing requires external availability.",
                    ],
                }

            if payload.get("code") != "Ok" or not payload.get("routes"):
                return {
                    "status": "unavailable",
                    "reason": payload.get("message") or "No road route found.",
                    "route_type": "road-network-unavailable",
                    "origin": {
                        "latitude": origin_latitude,
                        "longitude": origin_longitude,
                    },
                    "destination": {
                        "latitude": destination_latitude,
                        "longitude": destination_longitude,
                    },
                    "distance_km": None,
                    "duration_minutes": None,
                    "geometry": None,
                    "hazard_validation": {
                        "status": "not-performed",
                        "note": "No hazard-aware route analysis was available.",
                    },
                    "limitations": [
                        "No road route was returned.",
                        "Hazard conditions were not validated.",
                    ],
                }

            selected = payload["routes"][0]
            distance_m = float(selected.get("distance", 0))
            duration_s = float(selected.get("duration", 0))
            route = {
                "status": "available",
                "reason": None,
                "route_type": "ordinary-road-network",
                "source": "OSRM public demonstration routing",
                "source_url": f"{self.base_url}",
                "origin": {
                    "latitude": origin_latitude,
                    "longitude": origin_longitude,
                },
                "destination": {
                    "latitude": destination_latitude,
                    "longitude": destination_longitude,
                },
                "distance_km": round(distance_m / 1000.0, 3),
                "duration_minutes": (
                    round(duration_s / 60.0, 1)
                    if duration_s >= 0
                    else None
                ),
                "geometry": selected.get("geometry"),
                "cache": "miss",
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
                "limitations": [
                    "Ordinary road route; no flood, cyclone, landslide, or closure data were used.",
                    "Travel time is OSRM-estimated and not disaster-validated.",
                ],
            }
            import json
            with self._lock:
                try:
                    with self._connect() as connection:
                        connection.execute(
                            """
                            INSERT OR REPLACE INTO routing_cache (
                                route_key, origin_lat, origin_lon,
                                destination_lat, destination_lon,
                                route_json, retrieved_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                route_key,
                                origin_latitude,
                                origin_longitude,
                                destination_latitude,
                                destination_longitude,
                                json.dumps(route, ensure_ascii=False),
                                route["retrieved_at"],
                            ),
                        )
                except sqlite3.OperationalError:
                    pass

        hazard_validation = {
            "status": "not-performed",
            "note": "No hazard geometry was supplied.",
            "intersects_hazard": None,
        }
        if hazard_geometry:
            try:
                route_geometry = route.get("geometry")
                if route_geometry:
                    from shapely.geometry import shape

                    route_line = shape(route_geometry)
                    hazard_shape = shape(hazard_geometry)
                    intersects = route_line.intersects(hazard_shape)
                    hazard_validation = {
                        "status": "intersection-check-performed",
                        "note": (
                            "Roads intersecting hazard geometry are identified, "
                            "but routes are not automatically excluded or rerouted."
                        ),
                        "intersects_hazard": bool(intersects),
                    }
                else:
                    hazard_validation = {
                        "status": "not-performed",
                        "note": "No route geometry was available for intersection analysis.",
                        "intersects_hazard": None,
                    }
            except (TypeError, ValueError):
                hazard_validation = {
                    "status": "invalid-hazard-geometry",
                    "note": "Hazard geometry could not be validated.",
                    "intersects_hazard": None,
                }

        route["hazard_validation"] = hazard_validation
        if route["status"] == "available":
            route["limitations"] = [
                *route["limitations"],
                (
                    "Route may intersect a supplied hazard geometry."
                    if hazard_validation.get("intersects_hazard")
                    else "Hazard intersection was not avoided."
                ),
            ]
        return route

    def get_routes(
        self,
        origin_latitude: float,
        origin_longitude: float,
        destinations: List[Dict],
        hazard_geometry: Optional[Dict] = None,
    ) -> Dict:
        routes = []
        for destination in destinations:
            destination_latitude = destination.get("latitude")
            destination_longitude = destination.get("longitude")
            try:
                route = self.get_route(
                    origin_latitude,
                    origin_longitude,
                    destination_latitude,
                    destination_longitude,
                    hazard_geometry=hazard_geometry,
                )
            except ValueError as error:
                route = {
                    "status": "invalid",
                    "reason": str(error),
                    "destination": destination,
                    "distance_km": None,
                    "duration_minutes": None,
                    "geometry": None,
                }
            routes.append({
                "destination": destination,
                **route,
            })
        available = [route for route in routes if route["status"] == "available"]
        return {
            "status": "available" if available else "unavailable",
            "origin": {
                "latitude": origin_latitude,
                "longitude": origin_longitude,
            },
            "routes": routes,
            "route_count": len(routes),
            "available_route_count": len(available),
            "methodology": "Ordinary OSRM road-network routing",
            "limitations": [
                "No disaster-road closures or hazard-avoidance routing.",
                "External routing availability is not guaranteed.",
            ],
        }


routing_service = RoutingService()
