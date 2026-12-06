import math
import sqlite3
import threading
from pathlib import Path
from typing import Dict, List, Optional

import requests


ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = ROOT / "backend" / "data" / "india_wide" / "india.sqlite3"


class TerrainProvider:
    SOURCE_NAME = "Open-Meteo Elevation API"
    SOURCE_URL = "https://open-meteo.com/en/docs/elevation-api"
    LICENSE = "Open-Meteo Terms; data-source attribution and dependency terms apply"

    def __init__(self, database_path: Path = DATABASE_PATH):
        self.database_path = Path(database_path)
        self._lock = threading.Lock()
        self._ensure_cache_table()

    def _connect(self):
        return sqlite3.connect(self.database_path)

    def _ensure_cache_table(self):
        with self._lock:
            with self._connect() as connection:
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS terrain_cache (
                        latitude_key TEXT NOT NULL,
                        longitude_key TEXT NOT NULL,
                        elevation_m REAL,
                        source_name TEXT NOT NULL,
                        source_url TEXT NOT NULL,
                        resolution_m REAL,
                        retrieved_at TEXT NOT NULL,
                        PRIMARY KEY (latitude_key, longitude_key)
                    )
                    """
                )
                connection.execute(
                    "CREATE INDEX IF NOT EXISTS idx_terrain_cache_keys "
                    "ON terrain_cache(latitude_key, longitude_key)"
                )

    @staticmethod
    def _key(value: float, precision: int = 4) -> str:
        return f"{round(float(value), precision):.{precision}f}"

    def get_elevation(self, latitude: float, longitude: float) -> Dict:
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ValueError("Latitude/longitude outside valid geographic bounds.")

        latitude_key = self._key(latitude)
        longitude_key = self._key(longitude)
        with self._lock:
            with self._connect() as connection:
                cached = connection.execute(
                    """
                    SELECT elevation_m, source_name, source_url,
                           resolution_m, retrieved_at
                    FROM terrain_cache
                    WHERE latitude_key=? AND longitude_key=?
                    """,
                    (latitude_key, longitude_key),
                ).fetchone()
        if cached:
            return {
                "elevation_m": cached[0],
                "status": "available" if cached[0] is not None else "no-data",
                "source": cached[1],
                "source_url": cached[2],
                "resolution_m": cached[3],
                "retrieved_at": cached[4],
                "cache": "hit",
            }

        try:
            response = requests.get(
                "https://api.open-meteo.com/v1/elevation",
                params={
                    "latitude": f"{float(latitude):.6f}",
                    "longitude": f"{float(longitude):.6f}",
                },
                timeout=12,
                headers={"User-Agent": "Trinetra-Disaster-Management/1.0"},
            )
            response.raise_for_status()
            payload = response.json()
            elevations = payload.get("elevation")
            if isinstance(elevations, list):
                elevation = elevations[0] if elevations else None
            else:
                elevation = elevations
            elevation = (
                float(elevation)
                if elevation is not None and math.isfinite(float(elevation))
                else None
            )
        except (requests.RequestException, ValueError, TypeError) as error:
            return {
                "elevation_m": None,
                "status": "unavailable",
                "source": self.SOURCE_NAME,
                "source_url": self.SOURCE_URL,
                "resolution_m": None,
                "retrieved_at": None,
                "cache": "miss",
                "error": str(error),
            }

        from datetime import datetime, timezone
        retrieved_at = datetime.now(timezone.utc).isoformat()
        with self._lock:
            with self._connect() as connection:
                connection.execute(
                    """
                    INSERT OR REPLACE INTO terrain_cache (
                        latitude_key, longitude_key, elevation_m,
                        source_name, source_url, resolution_m, retrieved_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        latitude_key,
                        longitude_key,
                        elevation,
                        self.SOURCE_NAME,
                        self.SOURCE_URL,
                        None,
                        retrieved_at,
                    ),
                )
        return {
            "elevation_m": elevation,
            "status": "available" if elevation is not None else "no-data",
            "source": self.SOURCE_NAME,
            "source_url": self.SOURCE_URL,
            "resolution_m": None,
            "retrieved_at": retrieved_at,
            "cache": "miss",
        }

    def get_bbox_terrain(
        self,
        west: float,
        south: float,
        east: float,
        north: float,
        grid_spacing_km: float = 10.0,
    ) -> Dict:
        if west >= east or south >= north:
            raise ValueError("Bounding box must have west < east and south < north.")
        if not (-180 <= west <= 180 and -180 <= east <= 180):
            raise ValueError("Longitude outside valid bounds.")
        if not (-90 <= south <= 90 and -90 <= north <= 90):
            raise ValueError("Latitude outside valid bounds.")

        area_width_km = (east - west) * 111.0 * max(
            0.1, math.cos(math.radians((south + north) / 2))
        )
        area_height_km = (north - south) * 111.0
        if area_width_km * area_height_km > 500000:
            raise ValueError("Terrain bounding box is too large.")
        if grid_spacing_km < 1 or grid_spacing_km > 100:
            raise ValueError("grid_spacing_km must be between 1 and 100.")

        lat_step = grid_spacing_km / 111.0
        lon_step = grid_spacing_km / (
            111.0 * max(0.1, math.cos(math.radians((south + north) / 2)))
        )
        points: List[tuple] = []
        latitude = south
        while latitude <= north:
            longitude = west
            while longitude <= east:
                points.append((latitude, longitude))
                longitude += lon_step
            latitude += lat_step
        if len(points) > 100:
            raise ValueError("Terrain query exceeds 100 sample points.")

        elevations = [
            self.get_elevation(latitude, longitude)
            for latitude, longitude in points
        ]
        valid = [
            float(item["elevation_m"])
            for item in elevations
            if item["status"] == "available"
            and item["elevation_m"] is not None
        ]
        available_count = len(valid)
        return {
            "status": "available" if valid else "unavailable",
            "source": self.SOURCE_NAME,
            "source_url": self.SOURCE_URL,
            "license": self.LICENSE,
            "resolution_m": None,
            "coverage": {
                "west": west,
                "south": south,
                "east": east,
                "north": north,
                "grid_spacing_km": grid_spacing_km,
                "requested_points": len(points),
                "available_points": available_count,
            },
            "points": [
                {
                    "latitude": latitude,
                    "longitude": longitude,
                    "elevation_m": elevation["elevation_m"],
                    "status": elevation["status"],
                }
                for (latitude, longitude), elevation in zip(points, elevations)
            ],
            "summary": (
                {
                    "minimum_elevation_m": round(min(valid), 1),
                    "maximum_elevation_m": round(max(valid), 1),
                    "relative_range_m": round(max(valid) - min(valid), 1),
                }
                if valid
                else None
            ),
            "limitations": [
                "Source elevation resolution is provider-dependent.",
                "Point retrieval does not provide a fully sampled scientific DEM.",
                "Slope and drainage derivatives are simplified.",
            ],
        }

    def calculate_terrain_inundation(
        self,
        center_latitude: float,
        center_longitude: float,
        radius_km: float,
        water_level_m: float,
        grid_spacing_km: float = 10.0,
    ) -> Dict:
        west = center_longitude - radius_km / (
            111.0 * max(0.1, math.cos(math.radians(center_latitude)))
        )
        east = center_longitude + radius_km / (
            111.0 * max(0.1, math.cos(math.radians(center_latitude)))
        )
        south = center_latitude - radius_km / 111.0
        north = center_latitude + radius_km / 111.0
        terrain = self.get_bbox_terrain(
            west, south, east, north, grid_spacing_km
        )
        center = self.get_elevation(center_latitude, center_longitude)
        low_lying = []
        if terrain["status"] == "available" and center["elevation_m"] is not None:
            center_elevation = float(center["elevation_m"])
            for point in terrain["points"]:
                elevation = point["elevation_m"]
                if elevation is None:
                    continue
                relative_depth = water_level_m - (
                    float(elevation) - center_elevation
                )
                if relative_depth > 0:
                    low_lying.append({
                        "latitude": point["latitude"],
                        "longitude": point["longitude"],
                        "elevation_m": elevation,
                        "relative_depth_m": round(relative_depth, 2),
                    })
        return {
            "status": "available" if low_lying else "fallback",
            "low_lying_points": low_lying,
            "terrain": terrain,
            "fallback_reason": (
                None
                if low_lying
                else "Simplified geographic scenario — terrain data unavailable."
            ),
        }


terrain_provider = TerrainProvider()
