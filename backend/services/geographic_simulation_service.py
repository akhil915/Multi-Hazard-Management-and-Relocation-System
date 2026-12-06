import json
import math
import os
import sqlite3
import uuid
from copy import deepcopy
from datetime import datetime, timezone
from contextlib import closing
from typing import Dict, Optional

import requests
from shapely.geometry import Polygon

from .terrain_service import terrain_provider


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
INDIA_DATABASE = os.path.join(
    ROOT, "backend", "data", "india_wide", "india.sqlite3"
)


class GeographicSimulationEngine:
    """Location-aware, geometry-first simulation engine.

    Flood and earthquake calculations are intentionally model-derived proxies,
    not official hazard forecasts. This module never relabels them as verified risk.
    """

    def __init__(self):
        self._scenarios: Dict[str, dict] = {}

    @staticmethod
    def _haversine_km(lat1, lon1, lat2, lon2):
        lat1, lon1, lat2, lon2 = map(
            math.radians,
            (float(lat1), float(lon1), float(lat2), float(lon2)),
        )
        delta_lat = lat2 - lat1
        delta_lon = lon2 - lon1
        value = (
            math.sin(delta_lat / 2) ** 2
            + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
        )
        return 6371.0 * 2 * math.asin(min(1.0, math.sqrt(value)))

    @staticmethod
    def _circle_polygon(latitude, longitude, radius_km, points=32):
        coordinates = []
        angular_radius = radius_km / 6371.0
        lat = math.radians(float(latitude))
        lon = math.radians(float(longitude))
        for index in range(points):
            bearing = 2 * math.pi * index / points
            lat2 = math.asin(
                math.sin(lat) * math.cos(angular_radius)
                + math.cos(lat) * math.sin(angular_radius) * math.cos(bearing)
            )
            lon2 = lon + math.atan2(
                math.sin(bearing) * math.sin(angular_radius) * math.cos(lat),
                math.cos(angular_radius) - math.sin(lat) * math.sin(lat2),
            )
            coordinates.append(
                [math.degrees(lon2), math.degrees(lat2)]
            )
        coordinates.append(coordinates[0])
        return {
            "type": "Polygon",
            "coordinates": [coordinates],
        }

    def discover_hazards(self, latitude, longitude):
        hazards = [
            {
                "hazard_type": "flood",
                "hazard_name": "Flood / extreme rainfall",
                "classification": "Scenario configurable",
                "simulation_available": True,
                "data_status": "demonstration-or-scenario",
                "data_source": "TRINETRA flood MVP",
                "confidence": "low",
                "geographic_relevance": (
                    "Available when a user configures a geographic scenario."
                ),
                "limitations": [
                    "No nationwide flood inundation geometry is integrated.",
                    "No terrain elevation data is imported.",
                    "A simple geographic proxy is not a hydraulic forecast.",
                ],
            },
            {
                "hazard_type": "earthquake",
                "hazard_name": "Earthquake",
                "classification": "Historical catalog proximity",
                "simulation_available": True,
                "data_status": "actual catalog + configurable scenario",
                "data_source": "USGS Earthquake Catalog",
                "confidence": "medium",
                "geographic_relevance": self._earthquake_relevance(
                    latitude, longitude
                ),
                "limitations": [
                    "Catalog proximity is not comprehensive seismic risk.",
                    "No official India seismic zoning geometry is integrated.",
                    "Structural damage cannot be calculated without vulnerability data.",
                ],
            },
            {
                "hazard_type": "cyclone",
                "hazard_name": "Cyclone",
                "classification": "Parametric scenario",
                "simulation_available": True,
                "data_status": "parametric-scenario",
                "data_source": "TRINETRA cyclonic wind-field approximation",
                "confidence": "low",
                "geographic_relevance": (
                    "Available only as a user-configured geographic scenario."
                ),
                "limitations": [
                    "No verified cyclone track or authoritative wind dataset imported.",
                    "Wind zones are a parametric approximation, not a forecast.",
                ],
            },
            {
                "hazard_type": "landslide",
                "hazard_name": "Landslide",
                "classification": "User-configured scenario",
                "simulation_available": False,
                "data_status": "unavailable",
                "data_source": "Not integrated",
                "confidence": "unknown",
                "geographic_relevance": (
                    "Terrain/slope-sensitive relevance requires elevation and "
                    "susceptibility data."
                ),
                "limitations": ["No terrain or landslide susceptibility dataset integrated."],
            },
            {
                "hazard_type": "wildfire",
                "hazard_name": "Wildfire",
                "classification": "User-configured scenario",
                "simulation_available": False,
                "data_status": "unavailable",
                "data_source": "Not integrated",
                "confidence": "unknown",
                "geographic_relevance": "Requires vegetation, fuel, and weather context.",
                "limitations": ["No verified wildfire/land-cover dataset integrated."],
            },
        ]
        return {
            "latitude": latitude,
            "longitude": longitude,
            "hazards": hazards,
            "data_notice": (
                "Hazard discovery reports actual availability and scenario support; "
                "it does not imply scientific completeness."
            ),
        }

    def _earthquake_relevance(self, latitude, longitude):
        if not os.path.isfile(INDIA_DATABASE):
            return "Earthquake catalog is unavailable."
        with closing(sqlite3.connect(INDIA_DATABASE)) as connection:
            rows = connection.execute(
                """
                SELECT geometry_json
                FROM hazard_exposures
                WHERE dataset_id='HAZ:earthquake:usgs-india-2020-2026'
                  AND geometry_json IS NOT NULL
                """
            ).fetchmany(1000)
        nearest = None
        for (geometry_json,) in rows:
            try:
                geometry = json.loads(geometry_json)
                longitude_event, latitude_event = geometry["coordinates"][:2]
                distance = self._haversine_km(
                    latitude, longitude, latitude_event, longitude_event
                )
                if nearest is None or distance < nearest:
                    nearest = distance
            except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                continue
        if nearest is None:
            return "No catalog epicentres sampled in this local query."
        if nearest <= 500:
            return (
                f"At least one catalog proximity geometry is within "
                f"approximately {nearest:.0f} km."
            )
        return "Catalog data exists regionally, but no nearby event was sampled."

    def _settlements_near(self, latitude, longitude, radius_km):
        if not os.path.isfile(INDIA_DATABASE):
            return []
        with closing(sqlite3.connect(INDIA_DATABASE)) as connection:
            rows = connection.execute(
                """
                SELECT location_id, village_name, latitude, longitude,
                       population, state_name, district_name
                FROM settlements
                WHERE latitude BETWEEN ? AND ?
                  AND longitude BETWEEN ? AND ?
                """,
                (
                    latitude - radius_km / 111.0,
                    latitude + radius_km / 111.0,
                    longitude - radius_km / (111.0 * max(0.1, math.cos(math.radians(latitude)))),
                    longitude + radius_km / (111.0 * max(0.1, math.cos(math.radians(latitude)))),
                ),
            ).fetchall()
        results = []
        for row in rows:
            distance = self._haversine_km(
                latitude, longitude, row[2], row[3]
            )
            if distance <= radius_km:
                results.append({
                    "location_id": row[0],
                    "name": row[1],
                    "latitude": row[2],
                    "longitude": row[3],
                    "population": row[4],
                    "population_status": (
                        "observation-or-estimate"
                        if row[4] is not None else "unavailable"
                    ),
                    "state_name": row[5],
                    "district_name": row[6],
                    "distance_km": round(distance, 2),
                })
        return sorted(results, key=lambda item: item["distance_km"])

    def create_simulation(self, request):
        scenario = request.model_dump() if hasattr(request, "model_dump") else dict(request)
        scenario["name"] = scenario.get("name") or (
            f"{scenario['hazard_type'].title()} geographic scenario"
        )
        scenario["created_at"] = datetime.now(timezone.utc).isoformat()
        result = self.execute(scenario)
        scenario_id = str(uuid.uuid4())
        result["scenario_id"] = scenario_id
        self._scenarios[scenario_id] = deepcopy(result)
        return result

    def execute(self, scenario):
        hazard_type = scenario["hazard_type"].strip().lower()
        if hazard_type not in (
            "flood", "earthquake", "cyclone", "landslide", "wildfire",
            "extreme_rainfall",
        ):
            raise ValueError("Unsupported hazard type.")
        latitude = float(scenario["latitude"])
        longitude = float(scenario["longitude"])
        severity = float(scenario["severity"])
        parameters = scenario.get("parameters") or {}

        if hazard_type == "flood":
            return self._execute_flood(
                scenario, latitude, longitude, severity, parameters
            )
        if hazard_type == "extreme_rainfall":
            return self._execute_flood(
                scenario, latitude, longitude, severity, parameters,
                rainfall=True,
            )
        if hazard_type == "earthquake":
            return self._execute_earthquake(
                scenario, latitude, longitude, severity, parameters
            )
        if hazard_type == "cyclone":
            return self._execute_cyclone(
                scenario, latitude, longitude, severity, parameters
            )
        if hazard_type == "landslide":
            return self._execute_visualization_only(
                scenario, latitude, longitude, severity, parameters
            )
        return self._execute_visualization_only(
            scenario, latitude, longitude, severity, parameters
        )

    def _execute_flood(
        self, scenario, latitude, longitude, severity, parameters, rainfall=False
    ):
        water_level_m = float(parameters.get("water_level_m", severity * 2.0))
        radius_km = float(parameters.get("radius_km", 25.0 * severity))
        radius_km = min(500.0, max(1.0, radius_km))
        try:
            terrain = terrain_provider.calculate_terrain_inundation(
                latitude,
                longitude,
                radius_km,
                water_level_m,
                grid_spacing_km=float(parameters.get("terrain_spacing_km", 10.0)),
            )
        except (ValueError, requests.RequestException) as error:
            terrain = {
                "status": "fallback",
                "low_lying_points": [],
                "terrain": None,
                "fallback_reason": (
                    "Simplified geographic scenario — terrain data unavailable."
                ),
                "error": str(error),
            }
        geometry = self._circle_polygon(latitude, longitude, radius_km)
        settlements = self._settlements_near(
            latitude, longitude, radius_km
        )
        known_population = sum(
            int(row["population"])
            for row in settlements
            if isinstance(row["population"], int)
        )
        affected_population = sum(
            int(row["population"])
            for row in settlements
            if isinstance(row["population"], int)
            and row["distance_km"] <= radius_km
        )
        evacuation_percentage = float(
            parameters.get("evacuation_percentage", 0.30)
        )
        evacuation_percentage = min(1.0, max(0.0, evacuation_percentage))
        return {
            "name": scenario["name"],
            "hazard_type": "extreme_rainfall" if rainfall else "flood",
            "severity": severity,
            "parameters": parameters,
            "created_at": scenario["created_at"],
            "impact_center": {"latitude": latitude, "longitude": longitude},
            "impact_geometry": geometry,
            "impact_geometry_type": "scenario_extent",
            "affected_settlements": settlements,
            "affected_settlement_count": len(settlements),
            "known_population": known_population,
            "affected_population": affected_population,
            "estimated_evacuation_demand": round(
                affected_population * evacuation_percentage
            ),
            "evacuation_percentage": evacuation_percentage,
            "building_exposure": {
                "status": "unavailable",
                "source": None,
                "count": None,
                "note": "No imported building-footprint dataset is available.",
            },
            "roads_exposure": {
                "status": "unavailable",
                "source": None,
                "count": None,
            },
            "infrastructure_exposure": {
                "status": "unavailable",
            },
            "data_status": "model-derived-scenario-proxy",
            "confidence": "low",
            "methodology": (
                "Geodesic distance buffer with configurable water level; "
                "this is not a terrain-derived hydraulic inundation model."
            ),
            "limitations": [
                "No DEM or flood-depth model is integrated.",
                "Settlements outside the configured buffer are not affected.",
                "Population values may be GeoNames estimates or unavailable.",
                "The geometry must not be interpreted as an official forecast.",
            ],
            "water_level_m": water_level_m,
            "terrain_assessment": terrain,
            "methodology": (
                "Terrain-assisted point elevation comparison where provider data "
                "is available, otherwise a geodesic distance buffer."
                if terrain["status"] == "available"
                else (
                    "Simplified geographic scenario — terrain data unavailable."
                )
            ),
            "limitations": [
                "No hydraulic flow routing or validated flood-depth model.",
                "Terrain provider elevations are point samples, not a scientific DEM.",
                "Settlements outside the configured buffer are not affected.",
            ],
        }

    def _execute_earthquake(
        self, scenario, latitude, longitude, severity, parameters
    ):
        magnitude = float(parameters.get("magnitude", 5.5))
        depth_km = float(parameters.get("depth_km", 10.0))
        magnitude = min(9.5, max(3.0, magnitude))
        radius_km = min(
            1000.0,
            max(10.0, 5.0 * 10 ** ((magnitude - 5.0) * 0.45) * severity),
        )
        zones = []
        for zone_number, fraction in enumerate((1.0, 0.67, 0.40), start=1):
            zones.append({
                "zone": zone_number,
                "radius_km": round(radius_km * fraction, 2),
                "geometry": self._circle_polygon(
                    latitude, longitude, radius_km * fraction
                ),
                "estimated_intensity": max(
                    1,
                    round(10 - zone_number * 2 + (magnitude - 5.0) * 2),
                ),
                "status": "schematic-model-derived",
            })
        settlements = self._settlements_near(latitude, longitude, radius_km)
        known_population = sum(
            int(row["population"])
            for row in settlements
            if isinstance(row["population"], int)
        )
        evacuation_percentage = float(
            parameters.get("evacuation_percentage", 0.10)
        )
        evacuation_percentage = min(1.0, max(0.0, evacuation_percentage))
        return {
            "name": scenario["name"],
            "hazard_type": "earthquake",
            "severity": severity,
            "parameters": parameters,
            "created_at": scenario["created_at"],
            "impact_center": {"latitude": latitude, "longitude": longitude},
            "epicentre": {
                "latitude": latitude,
                "longitude": longitude,
                "magnitude": magnitude,
                "depth_km": depth_km,
            },
            "intensity_zones": zones,
            "impact_geometry": zones[0]["geometry"],
            "affected_settlements": settlements,
            "affected_settlement_count": len(settlements),
            "known_population": known_population,
            "affected_population": known_population,
            "estimated_evacuation_demand": round(
                known_population * evacuation_percentage
            ),
            "evacuation_percentage": evacuation_percentage,
            "building_exposure": {
                "status": "unavailable",
                "count": None,
                "note": (
                    "No building footprint or structural-vulnerability dataset "
                    "is available."
                ),
            },
            "roads_exposure": {"status": "unavailable", "count": None},
            "data_status": "schematic-scenario-plus-USGS-catalog-context",
            "confidence": "low",
            "methodology": (
                "Schematic concentric intensity zones derived from user magnitude "
                "and depth; not a USGS ShakeMap or structural-damage model."
            ),
            "limitations": [
                "No ground-motion model or building vulnerability data.",
                "No damage categories should be inferred.",
                "USGS historical catalog context is separate from this scenario.",
            ],
        }

    def _execute_cyclone(
        self, scenario, latitude, longitude, severity, parameters
    ):
        max_wind_kph = float(parameters.get("max_wind_kph", 120.0))
        radius_max_wind_km = float(parameters.get("radius_max_wind_km", 35.0))
        wind_radius_km = float(parameters.get("wind_radius_km", 250.0))
        movement_direction_deg = float(
            parameters.get("movement_direction_deg", 315.0)
        )
        forward_speed_kph = float(parameters.get("forward_speed_kph", 20.0))
        duration_hours = float(parameters.get("duration_hours", 24.0))
        storm_surge_m = parameters.get("storm_surge_m")

        max_wind_kph = min(360.0, max(30.0, max_wind_kph))
        radius_max_wind_km = min(200.0, max(5.0, radius_max_wind_km))
        wind_radius_km = min(1000.0, max(
            radius_max_wind_km,
            wind_radius_km,
        ))
        movement_direction_deg %= 360.0
        forward_speed_kph = min(200.0, max(0.0, forward_speed_kph))
        duration_hours = min(240.0, max(1.0, duration_hours))

        track_points = []
        track_coordinates = []
        track_steps = max(2, min(24, int(duration_hours / 6)))
        motion_lat = math.cos(math.radians(movement_direction_deg))
        motion_lon = math.sin(math.radians(movement_direction_deg))
        for index in range(track_steps):
            fraction = index / max(1, track_steps - 1)
            hours = fraction * duration_hours
            distance_km = forward_speed_kph * hours
            lat = latitude + (distance_km * motion_lat) / 111.0
            lon = longitude + (
                distance_km * motion_lon
            ) / (
                111.0 * max(0.1, math.cos(math.radians(latitude)))
            )
            track_points.append({
                "latitude": round(lat, 5),
                "longitude": round(lon, 5),
                "elapsed_hours": round(hours, 1),
            })
            track_coordinates.append([round(lon, 5), round(lat, 5)])

        wind_zones = []
        fractions = (
            ("inner-core", 0.35, 0.75),
            ("high-wind", 0.67, 0.45),
            ("outer-wind", 1.0, 0.25),
        )
        for index, (zone_name, radius_fraction, wind_fraction) in enumerate(
            fractions, start=1
        ):
            zone_radius = wind_radius_km * radius_fraction
            geometry = self._ellipse_polygon(
                latitude,
                longitude,
                zone_radius,
                zone_radius * (1.15 - 0.05 * index),
                movement_direction_deg,
                points=32,
            )
            wind_zones.append({
                "zone": index,
                "name": zone_name,
                "radius_km": round(zone_radius, 2),
                "geometry": geometry,
                "estimated_wind_kph": round(
                    max_wind_kph * wind_fraction,
                    1,
                ),
                "status": "parametric-model-derived",
            })

        wind_vectors = []
        for fraction in (0.25, 0.50, 0.75):
            bearing = (movement_direction_deg + 90) % 360
            distance_km = wind_radius_km * fraction
            lat_delta = math.cos(math.radians(bearing)) * distance_km / 111.0
            lon_delta = math.sin(math.radians(bearing)) * distance_km / (
                111.0 * max(0.1, math.cos(math.radians(latitude)))
            )
            start_lat = latitude
            start_lon = longitude
            end_lat = latitude + lat_delta
            end_lon = longitude + lon_delta
            wind_vectors.append({
                "bearing_deg": round(bearing, 1),
                "speed_kph": round(max_wind_kph * (1 - fraction * 0.55), 1),
                "geometry": {
                    "type": "LineString",
                    "coordinates": [
                        [round(start_lon, 5), round(start_lat, 5)],
                        [round(end_lon, 5), round(end_lat, 5)],
                    ],
                },
            })

        outer_radius = wind_radius_km
        settlements = self._settlements_near(
            latitude, longitude, outer_radius
        )
        known_population = sum(
            int(row["population"])
            for row in settlements
            if isinstance(row["population"], int)
        )
        evacuation_percentage = float(
            parameters.get("evacuation_percentage", 0.30)
        )
        evacuation_percentage = min(1.0, max(0.0, evacuation_percentage))
        affected_population = known_population

        surge = None
        if storm_surge_m is not None:
            try:
                surge = {
                    "scenario_water_level_m": max(
                        0.0,
                        float(storm_surge_m),
                    ),
                    "status": "user-configured-scenario",
                    "methodology": (
                        "Simplified coastal water-level scenario; "
                        "not a hydrodynamic storm-surge forecast."
                    ),
                }
            except (TypeError, ValueError):
                surge = None

        impact_geometry = wind_zones[-1]["geometry"]
        return {
            "name": scenario["name"],
            "hazard_type": "cyclone",
            "severity": severity,
            "parameters": parameters,
            "created_at": scenario["created_at"],
            "impact_center": {"latitude": latitude, "longitude": longitude},
            "cyclone": {
                "center": {"latitude": latitude, "longitude": longitude},
                "maximum_sustained_wind_kph": max_wind_kph,
                "radius_maximum_wind_km": radius_max_wind_km,
                "wind_field_radius_km": wind_radius_km,
                "movement_direction_deg": movement_direction_deg,
                "forward_speed_kph": forward_speed_kph,
            },
            "track": {
                "type": "LineString",
                "coordinates": track_coordinates,
                "points": track_points,
            },
            "wind_zones": wind_zones,
            "wind_vectors": wind_vectors,
            "impact_geometry": impact_geometry,
            "impact_geometry_type": "parametric-wind-zone",
            "affected_settlements": settlements,
            "affected_settlement_count": len(settlements),
            "known_population": known_population,
            "affected_population": affected_population,
            "estimated_evacuation_demand": round(
                affected_population * evacuation_percentage
            ),
            "evacuation_percentage": evacuation_percentage,
            "building_exposure": {
                "status": "unavailable",
                "count": None,
                "note": "Building exposure requires a bounded footprint query.",
            },
            "roads_exposure": {"status": "unavailable", "count": None},
            "infrastructure_exposure": {"status": "unavailable"},
            "storm_surge": surge,
            "data_status": "parametric-cyclone-scenario",
            "confidence": "low",
            "methodology": (
                "Parametric radial wind-field approximation using maximum sustained "
                "wind, radius of maximum winds, outer wind radius, track direction, "
                "and forward speed. Wind zones vary by distance and the track vector."
                " This is a scenario model, not a forecast."
            ),
            "limitations": [
                "No verified track, wind observation, or ground-motion dataset.",
                "No structural-damage or storm-surge model.",
                "The track is a straight-line scenario projection.",
                "Settlement exposure is the outer wind-zone approximation.",
            ],
        }

    @staticmethod
    def _ellipse_polygon(
        latitude,
        longitude,
        radius_x_km,
        radius_y_km,
        rotation_deg,
        points=32,
    ):
        coordinates = []
        angle_rad = math.radians(rotation_deg)
        cos_angle = math.cos(angle_rad)
        sin_angle = math.sin(angle_rad)
        latitude_factor = 1.0
        longitude_factor = max(
            0.1,
            math.cos(math.radians(float(latitude))),
        )
        for index in range(points):
            bearing = 2 * math.pi * index / points
            dx = radius_x_km * math.cos(bearing)
            dy = radius_y_km * math.sin(bearing)
            x = dx * cos_angle - dy * sin_angle
            y = dx * sin_angle + dy * cos_angle
            lat = float(latitude) + y / (111.0 * latitude_factor)
            lon = float(longitude) + x / (
                111.0 * longitude_factor
            )
            coordinates.append([lon, lat])
        coordinates.append(coordinates[0])
        return {
            "type": "Polygon",
            "coordinates": [coordinates],
        }

    def _execute_visualization_only(
        self, scenario, latitude, longitude, severity, parameters
    ):
        hazard_type = scenario["hazard_type"]
        radius_km = float(parameters.get("radius_km", 25.0 * severity))
        radius_km = min(500.0, max(1.0, radius_km))
        geometry = self._circle_polygon(latitude, longitude, radius_km)
        settlements = self._settlements_near(
            latitude, longitude, radius_km
        )
        return {
            "name": scenario["name"],
            "hazard_type": hazard_type,
            "severity": severity,
            "parameters": parameters,
            "created_at": scenario["created_at"],
            "impact_center": {"latitude": latitude, "longitude": longitude},
            "impact_geometry": geometry,
            "affected_settlements": settlements,
            "affected_settlement_count": len(settlements),
            "known_population": None,
            "affected_population": None,
            "estimated_evacuation_demand": None,
            "building_exposure": {
                "status": "unavailable",
                "count": None,
            },
            "roads_exposure": {"status": "unavailable", "count": None},
            "data_status": "visualization-only-unvalidated",
            "confidence": "unknown",
            "methodology": (
                "No validated hazard-specific calculation is available for "
                f"{hazard_type}."
            ),
            "limitations": [
                "The returned extent is not a hazard forecast.",
                "No impact statistics are claimed.",
            ],
        }

    def get_simulation(self, scenario_id):
        return deepcopy(self._scenarios.get(scenario_id))

    def modify_simulation(self, scenario_id, severity=None, parameters=None):
        existing = self._scenarios.get(scenario_id)
        if existing is None:
            return None
        impact_center = existing.get("impact_center") or existing.get("epicentre")
        latitude = (
            impact_center.get("latitude")
            if isinstance(impact_center, dict)
            else None
        )
        longitude = (
            impact_center.get("longitude")
            if isinstance(impact_center, dict)
            else None
        )
        scenario = {
            "hazard_type": existing["hazard_type"],
            "name": existing["name"],
            "latitude": latitude,
            "longitude": longitude,
            "severity": severity if severity is not None else existing["severity"],
            "parameters": {
                **existing["parameters"],
                **(parameters or {}),
            },
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        if scenario["latitude"] is None:
            if "parameters" in existing:
                scenario["latitude"] = existing["parameters"].get(
                    "latitude", existing.get("latitude")
                )
        modified = self.execute(scenario)
        modified["base_scenario_id"] = scenario_id
        modified["scenario_id"] = str(uuid.uuid4())
        self._scenarios[modified["scenario_id"]] = deepcopy(modified)
        return modified

    def query_building_footprints(self, west, south, east, north):
        area_width = east - west
        area_height = north - south
        if area_width <= 0 or area_height <= 0:
            raise ValueError("Invalid bounding box.")
        if area_width * area_height > 25:
            raise ValueError("Bounding box is too large; use a smaller viewport.")

        overpass_url = "https://overpass-api.de/api/interpreter"
        query = (
            "[out:json][timeout:25];("
            "way[\"building\"]"
            f"({south},{west},{north},{east});"
            "relation[\"building\"]"
            f"({south},{west},{north},{east});"
            ");out tags geom;"
        )
        try:
            response = requests.post(
                overpass_url,
                data={"data": query},
                timeout=35,
                headers={"User-Agent": "Trinetra-Disaster-Management/1.0"},
            )
            response.raise_for_status()
            payload = response.json()
        except (requests.RequestException, ValueError) as error:
            return {
                "status": "unavailable",
                "source": "OpenStreetMap Overpass",
                "count": None,
                "features": [],
                "limitations": [f"Building service unavailable: {error}"],
            }

        features = []
        for element in payload.get("elements", []):
            geometry = element.get("geometry")
            if not geometry:
                continue
            ring = [[point["lon"], point["lat"]] for point in geometry]
            if len(ring) < 3:
                continue
            if ring[0] != ring[-1]:
                ring.append(ring[0])
            features.append({
                "type": "Feature",
                "id": f"osm:{element['type']}:{element['id']}",
                "properties": {
                    "osm_id": element["id"],
                    "osm_type": element["type"],
                    "building_type": (element.get("tags") or {}).get(
                        "building", "unknown"
                    ),
                    "occupancy": "unknown",
                    "source": "OpenStreetMap",
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [ring],
                },
            })
        return {
            "status": "available",
            "source": "OpenStreetMap Overpass",
            "license": "ODbL 1.0",
            "attribution": "© OpenStreetMap contributors",
            "count": len(features),
            "features": features,
            "limitations": [
                "Coverage and completeness are not guaranteed.",
                "Occupancy and structural characteristics are unavailable.",
            ],
        }


geographic_simulation_engine = GeographicSimulationEngine()
