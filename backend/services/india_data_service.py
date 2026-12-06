"""Read-only access to the imported India-wide gazetteer and boundaries."""

import json
import math
import sqlite3
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = ROOT / "backend" / "data" / "india_wide" / "india.sqlite3"

SETTLEMENT_COLUMNS = (
    "location_id",
    "geoname_id",
    "village_name",
    "ascii_name",
    "feature_code",
    "latitude",
    "longitude",
    "population",
    "state_code",
    "state_name",
    "state_boundary_id",
    "district_code",
    "district_name",
    "district_boundary_id",
    "record_updated_at",
    "source_name",
    "source_license",
    "verification_status",
    "coordinate_confidence",
    "population_confidence",
    "data_year",
    "rainfall",
    "temperature",
    "river_level",
    "elevation",
    "slope",
    "population_density",
    "distance_to_river",
    "road_access",
    "hospital_distance",
    "historical_flood_count",
    "historical_landslide_count",
    "soil_saturation_index",
    "hazard_type",
    "nearest_shelter_id",
)


class _ReadOnlyConnection(sqlite3.Connection):
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()


class IndiaDataService:
    def __init__(self, database_path: Path = DATABASE_PATH):
        self.database_path = Path(database_path)

    def _connect(self):
        if not self.database_path.is_file():
            raise FileNotFoundError(
                f"India-wide dataset is unavailable at {self.database_path}."
            )
        return sqlite3.connect(
            f"{self.database_path.resolve().as_uri()}?mode=ro",
            uri=True,
            factory=_ReadOnlyConnection,
        )

    def get_coverage(self):
        if getattr(self, "_coverage_cache", None) is not None:
            return self._coverage_cache
        with self._connect() as connection:
            metadata = {
                key: json.loads(value)
                for key, value in connection.execute(
                    "SELECT key, value FROM metadata"
                )
            }
            state_rows = connection.execute(
                """
                SELECT s.boundary_id, s.state_name, s.state_code,
                       COUNT(p.location_id),
                       SUM(CASE WHEN p.population IS NOT NULL THEN 1 ELSE 0 END)
                FROM states s
                LEFT JOIN settlements p ON p.state_boundary_id = s.boundary_id
                GROUP BY s.boundary_id, s.state_name, s.state_code
                ORDER BY s.state_name
                """
            ).fetchall()
            counts = connection.execute(
                """
                SELECT COUNT(*),
                       COUNT(latitude),
                       SUM(population IS NOT NULL),
                       COUNT(DISTINCT state_boundary_id),
                       COUNT(DISTINCT district_boundary_id),
                       SUM(state_boundary_id IS NULL),
                       SUM(district_boundary_id IS NULL),
                       SUM(nearest_shelter_id IS NOT NULL)
                FROM settlements
                """
            ).fetchone()
            population_import = connection.execute(
                """
                SELECT COUNT(*), COUNT(DISTINCT location_id),
                       SUM(CASE WHEN matching_status LIKE 'matched%' THEN 1 ELSE 0 END)
                FROM population_records
                """
            ).fetchone()
            hazard_import = connection.execute(
                "SELECT COUNT(*), COUNT(DISTINCT hazard_type) FROM hazard_datasets"
            ).fetchone()
            exposure_import = connection.execute(
                "SELECT COUNT(*), COUNT(DISTINCT location_id) "
                "FROM hazard_exposures"
            ).fetchone()
            shelter_import = connection.execute(
                "SELECT COUNT(*) FROM verified_shelters"
            ).fetchone()

        states = [
            {
                "boundary_id": row[0],
                "state_name": row[1],
                "state_code": row[2],
                "settlement_count": row[3],
                "settlements_with_population": row[4] or 0,
            }
            for row in state_rows
        ]
        (
            total,
            coordinates,
            population,
            state_count,
            district_count,
            no_state,
            no_district,
            assigned,
        ) = counts
        coverage_data = {
            "dataset": "GeoNames populated-place gazetteer and geoBoundaries",
            "settlements_imported": total,
            "settlements_with_coordinates": coordinates,
            "settlements_with_population": population or 0,
            "states_and_uts_total": len(state_rows),
            "states_and_uts_with_settlements": state_count,
            "districts_in_imported_boundary_file": metadata["districts_in_boundaries"],
            "districts_with_settlements": district_count,
            "settlements_without_state_assignment": no_state or 0,
            "settlements_without_district_assignment": no_district or 0,
            "verified_shelters": shelter_import[0],
            "settlements_assigned_to_verified_shelters": assigned or 0,
            "settlements_unassigned_to_verified_shelters": total - (assigned or 0),
            "overloaded_verified_shelters": None,
            "shelter_status_note": (
                "No verified nationwide shelter inventory was imported; overload "
                "cannot be assessed. Existing demo shelters are excluded."
            ),
            "population_status_note": metadata["population_limitations"],
            "district_boundary_note": (
                "Counts refer to the 735 features in the retrieved district file. "
                "The source metadata advertises 736; one feature is absent from "
                "the downloaded GeoJSON."
            ),
            "source_manifest": metadata["source_manifest"],
            "states": states,
            "settlement_counts_by_state_code": metadata[
                "settlement_counts_by_state_code"
            ],
            "population_record_counts_by_state_code": metadata[
                "population_record_counts_by_state_code"
            ],
            "population_integration_status": (
                "Partial - verified official 2011 records available"
                if population_import[0] else "Unavailable"
            ),
            "population_integration_note": (
                f"{population_import[0]} Census 2011 village records imported; "
                f"{population_import[2] or 0} matched a gazetteer settlement. "
                "GeoNames population values remain separate and unverified."
            ),
            "hazard_dataset_status": (
                "Available - earthquake catalog only"
                if hazard_import[0] else "Unavailable"
            ),
            "hazard_dataset_note": (
                f"{hazard_import[0]} hazard dataset(s) integrated; "
                f"{exposure_import[0]} settlement exposure rows covering "
                f"{exposure_import[1]} settlements."
            ),
            "evacuation_demand_status": "Scenario-only",
            "evacuation_demand_note": (
                "Evacuation demand can only be estimated from configurable proportions "
                "and available population observations; missing population is unknown."
            ),
        }
        self._coverage_cache = coverage_data
        return coverage_data

    def list_settlements(
        self,
        limit: int = 500,
        offset: int = 0,
        bbox: Optional[tuple[float, float, float, float]] = None,
        query: Optional[str] = None,
    ):
        conditions = []
        parameters = []
        if bbox is not None:
            west, south, east, north = bbox
            conditions.extend(
                ["longitude BETWEEN ? AND ?", "latitude BETWEEN ? AND ?"]
            )
            parameters.extend([west, east, south, north])
        if query:
            tokens = [t.strip() for t in query.replace(",", " ").split() if len(t.strip()) >= 2]
            if not tokens and query.strip():
                tokens = [query.strip()]
            for tok in tokens:
                escaped = tok.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
                conditions.append(
                    "(village_name LIKE ? ESCAPE '\\' OR ascii_name LIKE ? ESCAPE '\\' OR district_name LIKE ? ESCAPE '\\' OR state_name LIKE ? ESCAPE '\\')"
                )
                p = f"%{escaped}%"
                parameters.extend([p, p, p, p])
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        with self._connect() as connection:
            total = connection.execute(
                f"SELECT COUNT(*) FROM settlements {where}", parameters
            ).fetchone()[0]
            rows = connection.execute(
                f"""
                SELECT {", ".join(SETTLEMENT_COLUMNS)}
                FROM settlements
                {where}
                ORDER BY population IS NULL, population DESC, village_name COLLATE NOCASE
                LIMIT ? OFFSET ?
                """,
                [*parameters, limit, offset],
            ).fetchall()
        return {
            "items": [
                self._as_api_settlement(dict(zip(SETTLEMENT_COLUMNS, row)))
                for row in rows
            ],
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_more": offset + len(rows) < total,
        }

    def get_settlement(self, location_id: str):
        with self._connect() as connection:
            row = connection.execute(
                f"""
                SELECT {", ".join(SETTLEMENT_COLUMNS)}
                FROM settlements WHERE location_id = ?
                """,
                (location_id,),
            ).fetchone()
        return (
            self._as_api_settlement(dict(zip(SETTLEMENT_COLUMNS, row)))
            if row
            else None
        )

    def get_population_records(self, location_id: Optional[str] = None,
                               geography_level: Optional[str] = None,
                               limit: int = 500, offset: int = 0):
        conditions = []
        parameters = []
        if location_id:
            conditions.append("location_id = ?")
            parameters.append(location_id)
        if geography_level:
            conditions.append("geography_level = ?")
            parameters.append(geography_level)
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        with self._connect() as connection:
            table = connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name='population_records'"
            ).fetchone()
            if not table:
                return {"items": [], "total": 0, "limit": limit, "offset": offset, "has_more": False}
            columns = [
                "record_id", "location_id", "geography_level", "geography_name",
                "state_name", "district_name", "subdistrict_name", "population",
                "observation_year", "source_name", "source_url", "source_license",
                "confidence", "verification_status", "matching_status",
                "source_row_hash", "imported_at",
            ]
            total = connection.execute(
                f"SELECT COUNT(*) FROM population_records {where}", parameters
            ).fetchone()[0]
            rows = connection.execute(
                f"SELECT {', '.join(columns)} FROM population_records {where} "
                "ORDER BY observation_year DESC, geography_name "
                "LIMIT ? OFFSET ?",
                [*parameters, limit, offset],
            ).fetchall()
        items = [dict(zip(columns, row)) for row in rows]
        return {
            "items": items,
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_more": offset + len(items) < total,
        }

    def get_population_coverage(self):
        with self._connect() as connection:
            table = connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name='population_records'"
            ).fetchone()
            if not table:
                return {
                    "exact_population_records": 0,
                    "settlements_with_exact_population": 0,
                    "records_by_verification_status": {},
                    "observation_years": [],
                    "unmatched_records": 0,
                    "status": "Unavailable",
                    "note": "No sourced population records are available.",
                }
            exact = connection.execute(
                "SELECT COUNT(*), COUNT(DISTINCT location_id), "
                "SUM(CASE WHEN matching_status='unmatched' THEN 1 ELSE 0 END) "
                "FROM population_records"
            ).fetchone()
            years = connection.execute(
                "SELECT DISTINCT observation_year FROM population_records "
                "WHERE observation_year IS NOT NULL ORDER BY observation_year"
            ).fetchall()
            statuses = connection.execute(
                "SELECT verification_status, COUNT(*) FROM population_records "
                "GROUP BY verification_status"
            ).fetchall()
        return {
            "exact_population_records": exact[0],
            "settlements_with_exact_population": exact[1] or 0,
            "records_by_verification_status": dict(statuses),
            "observation_years": [row[0] for row in years],
            "unmatched_records": exact[2] or 0,
            "status": "Available" if exact[0] else "Unavailable",
            "note": (
                "GeoNames values remain separate and are not Census-verified. "
                "National totals must not combine incompatible observation years."
            ),
        }

    def get_hazard_datasets(self, hazard_type: Optional[str] = None):
        conditions = " WHERE hazard_type = ?" if hazard_type else ""
        parameters = [hazard_type] if hazard_type else []
        with self._connect() as connection:
            table = connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name='hazard_datasets'"
            ).fetchone()
            if not table:
                return {"items": [], "total": 0, "status": "Unavailable"}
            columns = [
                "dataset_id", "hazard_type", "dataset_name", "source_name",
                "source_url", "license", "publication_date", "observation_start",
                "observation_end", "spatial_resolution", "geographic_coverage",
                "update_frequency", "limitations", "verification_status", "imported_at",
            ]
            try:
                rows = connection.execute(
                    f"SELECT {', '.join(columns)} FROM hazard_datasets{conditions} "
                    "ORDER BY hazard_type, dataset_name",
                    parameters,
                ).fetchall()
            except sqlite3.OperationalError:
                rows = []
        items = [dict(zip(columns, row)) for row in rows]
        return {"items": items, "total": len(items),
                "status": "Available" if items else "Unavailable"}

    def get_hazard_exposures(self, location_id: Optional[str] = None,
                             hazard_type: Optional[str] = None,
                             limit: int = 500, offset: int = 0):
        conditions = []
        parameters = []
        if location_id:
            conditions.append("e.location_id = ?")
            parameters.append(location_id)
        if hazard_type:
            conditions.append("d.hazard_type = ?")
            parameters.append(hazard_type)
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        with self._connect() as connection:
            table = connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name='hazard_exposures'"
            ).fetchone()
            if not table:
                return {"items": [], "total": 0, "limit": limit, "offset": offset,
                        "has_more": False, "status": "Unavailable"}
            columns = [
                "exposure_id", "dataset_id", "location_id", "geography_level",
                "geography_name", "exposure_status", "exposure_value",
                "exposure_class", "confidence", "observation_date", "geometry_json",
            ]
            total = connection.execute(
                f"SELECT COUNT(*) FROM hazard_exposures e "
                f"JOIN hazard_datasets d ON d.dataset_id=e.dataset_id {where}",
                parameters,
            ).fetchone()[0]
            rows = connection.execute(
                f"SELECT e.{', e.'.join(columns)} FROM hazard_exposures e "
                f"JOIN hazard_datasets d ON d.dataset_id=e.dataset_id {where} "
                "ORDER BY e.location_id, e.exposure_id LIMIT ? OFFSET ?",
                [*parameters, limit, offset],
            ).fetchall()
        items = []
        for row in rows:
            item = dict(zip(columns, row))
            item["geometry"] = json.loads(item.pop("geometry_json")) if item["geometry_json"] else None
            items.append(item)
        return {"items": items, "total": total, "limit": limit, "offset": offset,
                "has_more": offset + len(items) < total,
                "status": "Available" if total else "Unavailable"}

    def get_verified_shelters(self, limit: int = 500, offset: int = 0):
        with self._connect() as connection:
            table = connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name='verified_shelters'"
            ).fetchone()
            if not table:
                return {"items": [], "total": 0, "limit": limit, "offset": offset,
                        "has_more": False, "status": "Unavailable",
                        "note": "No verified nationwide shelter inventory is available."}
            columns = [
                "shelter_id", "shelter_name", "facility_type", "latitude",
                "longitude", "capacity", "available_capacity", "accessibility",
                "availability_status", "verification_status",
                "responsible_authority", "source_name", "source_url",
                "last_verified_at", "geometry_json",
            ]
            total = connection.execute(
                "SELECT COUNT(*) FROM verified_shelters"
            ).fetchone()[0]
            rows = connection.execute(
                f"SELECT {', '.join(columns)} FROM verified_shelters "
                "ORDER BY shelter_name LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
        items = []
        for row in rows:
            item = dict(zip(columns, row))
            item["geometry"] = json.loads(item.pop("geometry_json")) if item["geometry_json"] else None
            items.append(item)
        return {"items": items, "total": total, "limit": limit, "offset": offset,
                "has_more": offset + len(items) < total,
                "status": "Available" if total else "Unavailable",
                "note": "Only records with verification_status=verified should be operational."}

    def get_nationwide_shelter_assignments(
        self,
        evacuation_proportion: float = 0.30,
        max_distance_km: float = 50.0,
    ):
        if not 0 <= evacuation_proportion <= 1:
            raise ValueError("evacuation_proportion must be between 0 and 1.")
        if max_distance_km < 0:
            raise ValueError("max_distance_km must be zero or greater.")

        with self._connect() as connection:
            shelters = connection.execute(
                """
                SELECT shelter_id, shelter_name, latitude, longitude,
                       capacity, available_capacity, verification_status,
                       availability_status
                FROM verified_shelters
                WHERE verification_status='verified'
                  AND availability_status NOT IN ('closed','unavailable')
                """,
            ).fetchall()
            settlements = connection.execute(
                """
                SELECT p.location_id, p.geography_name, p.population,
                       s.latitude, s.longitude
                FROM population_records p
                JOIN settlements s ON s.location_id=p.location_id
                WHERE p.location_id IS NOT NULL
                  AND p.matching_status LIKE 'matched%'
                  AND p.population IS NOT NULL
                ORDER BY p.population DESC
                """,
            ).fetchall()
            event_rows = connection.execute(
                "SELECT DISTINCT geometry_json FROM hazard_exposures "
                "WHERE geometry_json IS NOT NULL"
            ).fetchall()

        shelter_state = {
            row[0]: {
                "shelter_id": row[0],
                "shelter_name": row[1],
                "latitude": row[2],
                "longitude": row[3],
                "capacity": row[4],
                "available_capacity": (
                    row[5] if row[5] is not None else row[4]
                ),
                "remaining_capacity": (
                    row[5] if row[5] is not None else row[4]
                ),
                "assigned_population": 0,
                "assigned_locations": [],
            }
            for row in shelters
        }

        def haversine(lat1, lon1, lat2, lon2):
            lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
            delta_lat = lat2 - lat1
            delta_lon = lon2 - lon1
            value = (
                math.sin(delta_lat / 2) ** 2
                + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
            )
            return 6371.0 * 2 * math.asin(min(1.0, math.sqrt(value)))

        event_points = []
        for (geometry_json,) in event_rows:
            try:
                geometry = json.loads(geometry_json)
                coordinates = geometry.get("coordinates")
                if coordinates:
                    event_points.append({
                        "longitude": float(coordinates[0]),
                        "latitude": float(coordinates[1]),
                        "magnitude": geometry.get("event_magnitude"),
                        "radius_km": geometry.get("radius_km"),
                    })
            except (json.JSONDecodeError, TypeError, ValueError):
                continue

        unassigned = []
        assigned_demand = 0
        assigned_population = 0
        for location_id, settlement_name, population, latitude, longitude in settlements:
            population = max(0, int(population or 0))
            demand = round(population * evacuation_proportion)
            candidates = []
            for shelter_id, shelter in shelter_state.items():
                if shelter["remaining_capacity"] < demand:
                    continue
                distance = haversine(latitude, longitude, shelter["latitude"], shelter["longitude"])
                if distance <= max_distance_km:
                    candidates.append((distance, shelter_id))
            if not candidates:
                unassigned.append({
                    "location_id": location_id,
                    "settlement_name": settlement_name,
                    "population": population,
                    "estimated_evacuation_demand": demand,
                    "reason": (
                        "No verified available shelter has sufficient remaining capacity "
                        f"within {max_distance_km:.0f} km."
                    ),
                })
                continue
            distance, shelter_id = min(candidates)
            shelter = shelter_state[shelter_id]
            shelter["remaining_capacity"] -= demand
            shelter["assigned_population"] += population
            shelter["assigned_locations"].append(location_id)
            assigned_population += population
            assigned_demand += demand

        shelter_results = []
        for shelter in shelter_state.values():
            nearest_events = sorted(
                (
                    haversine(
                        shelter["latitude"], shelter["longitude"],
                        event["latitude"], event["longitude"],
                    )
                    for event in event_points
                ),
            )[:1]
            shelter_results.append({
                **shelter,
                "shelter_hazard_exposure": (
                    "Catalog-proximity not assessed"
                    if not nearest_events
                    else {
                        "status": "earthquake-catalog-proximity",
                        "nearest_event_distance_km": round(nearest_events[0], 3),
                        "data_status": "historical-catalog-proximity-only",
                    }
                ),
            })

        known_population = sum(max(0, int(row[2] or 0)) for row in settlements)
        estimated_demand = round(known_population * evacuation_proportion)
        return {
            "status": "Available" if shelters else "Unavailable",
            "evacuation_proportion": evacuation_proportion,
            "max_distance_km": max_distance_km,
            "distance_method": "Haversine straight-line distance; road routing unavailable",
            "verified_shelters": len(shelters),
            "shelters": shelter_results,
            "matched_population_records": len(settlements),
            "known_population": known_population,
            "estimated_evacuation_demand": estimated_demand,
            "assigned_population": assigned_population if shelters else 0,
            "assigned_evacuation_demand": assigned_demand,
            "unassigned_population": sum(row["population"] for row in unassigned),
            "unassigned_evacuation_demand": sum(
                row["estimated_evacuation_demand"] for row in unassigned
            ),
            "unassigned_settlements": unassigned,
            "unassigned_location_count": len(unassigned),
            "road_routing_status": "Unavailable",
            "note": (
                "No actual nationwide verified shelter dataset is imported. "
                "All assignments require a shelter record with "
                "verification_status='verified'."
            ),
        }

    def get_evacuation_demand(self, hazard_type: str = "flood",
                              evacuation_proportion: float = 0.30,
                              state_boundary_id: Optional[str] = None):
        if not 0 <= evacuation_proportion <= 1:
            raise ValueError("evacuation_proportion must be between 0 and 1.")
        with self._connect() as connection:
            conditions = ["location_id IS NOT NULL", "matching_status LIKE 'matched%'"]
            parameters = []
            if state_boundary_id:
                state_row = connection.execute(
                    "SELECT state_name FROM states WHERE boundary_id=?",
                    (state_boundary_id,),
                ).fetchone()
                if state_row:
                    conditions.append("state_name=?")
                    parameters.append(state_row[0])
            where = "WHERE " + " AND ".join(conditions)
            rows = connection.execute(
                "SELECT location_id, geography_name, population, observation_year "
                "FROM population_records " + where,
                parameters,
            ).fetchall()
        known = sum(max(0, row[2] or 0) for row in rows)
        settlements_without_population = 0
        demand = round(known * evacuation_proportion)
        return {
            "hazard_type": hazard_type,
            "scenario": "configurable evacuation proportion",
            "evacuation_proportion": evacuation_proportion,
            "known_population": known,
            "estimated_evacuation_demand": demand,
            "settlements_with_population": len(rows),
            "settlements_without_population": settlements_without_population,
            "population_source": "Census of India 2011 PCA matched village records",
            "observation_year": 2011,
            "matching_status": "exact gazetteer name and district where available",
            "national_coverage_note": (
                "The imported census workbook covers Thiruvarur district, Tamil Nadu only."
            ),
            "uncertainty": (
                "This is an exact matched subset of one 2011 district, not a "
                "nationwide verified population total. Missing nationwide Census "
                "matching means evacuation demand remains incomplete."
            ),
            "state_boundary_id": state_boundary_id,
        }

    def get_boundaries(self, level: str, state_boundary_id: Optional[str] = None):
        table = "states" if level == "state" else "districts"
        id_column = "boundary_id"
        parent_filter = ""
        parameters = []
        if level == "district":
            if not state_boundary_id:
                raise ValueError("state_boundary_id is required for district boundaries.")
            parent_filter = "WHERE state_boundary_id = ?"
            parameters.append(state_boundary_id)
        with self._connect() as connection:
            fields = (
                "boundary_id, state_name, state_code, geometry_json"
                if level == "state"
                else "boundary_id, district_name, state_name, geometry_json"
            )
            rows = connection.execute(
                f"SELECT {fields} FROM {table} "
                f"{parent_filter} ORDER BY boundary_id",
                parameters,
            ).fetchall()
        features = []
        for row in rows:
            boundary_id = row[0]
            geometry_json = row[-1]
            geometry = json.loads(geometry_json)
            properties = (
                {
                    "boundary_id": boundary_id,
                    "state_name": row[1],
                    "state_code": row[2],
                }
                if level == "state"
                else {
                    "boundary_id": boundary_id,
                    "district_name": row[1],
                    "state_name": row[2],
                    "state_boundary_id": state_boundary_id,
                }
            )
            features.append({
                "type": "Feature",
                "id": boundary_id,
                "properties": properties,
                "geometry": geometry,
            })
        return {"type": "FeatureCollection", "features": features}

    @staticmethod
    def _as_api_settlement(location):
        location.update({
            "risk_score": None,
            "risk_level": "Unknown",
            "risk_color": "#64748b",
            "hazard_scores": {
                "flood": None,
                "landslide": None,
                "heavy_rainfall": None,
                "overall": None,
            },
            "shelter_assignment_status": "Unassigned",
            "shelter_assignment_note": (
                "No verified nationwide shelter inventory or settlement assignment "
                "is available."
            ),
            "risk_data_status": "Unavailable",
        })
        return location


india_data_service = IndiaDataService()
