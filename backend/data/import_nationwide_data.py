"""Repeatable CSV/GeoJSON import for sourced nationwide population and hazards."""

import argparse
import csv
import hashlib
import json
import sqlite3
import re
import math
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from shapely.geometry import Point
from shapely.strtree import STRtree


ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = ROOT / "backend" / "data" / "india_wide" / "india.sqlite3"


def now():
    return datetime.now(timezone.utc).isoformat()


def normalize_name(value):
    normalized = unicodedata.normalize("NFKD", value or "")
    ascii_name = normalized.encode("ascii", "ignore").decode("ascii").casefold()
    return re.sub(r"[^a-z0-9]+", "", ascii_name)


def import_census_xls(connection, path, source_name, source_url,
                      source_license="Government of India public census terms"):
    workbook = pd.ExcelFile(path)
    frame = pd.read_excel(path, sheet_name=workbook.sheet_names[0], header=0)
    required = {"LEVEL", "NAME", "TOT_P", "STATE", "DISTRICT", "SUB-DISTT"}
    if not required.issubset(set(frame.columns)):
        raise ValueError(
            "Census workbook does not contain the expected PCA columns."
        )

    settlement_rows = frame[
        frame["LEVEL"].astype(str).str.strip().str.casefold() == "village"
    ].copy()
    state_code = str(settlement_rows.iloc[0]["STATE"]).strip().zfill(2) if not settlement_rows.empty else None
    district_code = str(settlement_rows.iloc[0]["DISTRICT"]).strip().zfill(2) if not settlement_rows.empty else None
    census_state_names = {"33": "Tamil Nadu"}
    state_rows = connection.execute(
        "SELECT boundary_id, state_name, state_code FROM states"
    ).fetchall()
    census_state_name = census_state_names.get(state_code)
    state = next(
        (
            row for row in state_rows
            if census_state_name and normalize_name(row[1]) == normalize_name(census_state_name)
        ),
        None,
    )
    district_rows = connection.execute(
        "SELECT boundary_id, district_name, state_name FROM districts"
    ).fetchall()
    district_rows_in_frame = frame[
        frame["LEVEL"].astype(str).str.strip().str.casefold() == "district"
    ]
    district_hint = (
        str(district_rows_in_frame["NAME"].iloc[0]).strip()
        if not district_rows_in_frame.empty else None
    )
    district = None
    if state and district_code:
        district = next(
            (
                row for row in district_rows
                if row[2] == state[1]
                and district_hint
                and normalize_name(row[1]) == normalize_name(district_hint)
            ),
            None,
        )
    # Match against all settlements in the workbook state, then require exact
    # normalized village name and use district containment when available.
    settlement_names = {}
    with connection:
        matches = connection.execute(
            """
            SELECT location_id, village_name, district_name, state_name
            FROM settlements
            WHERE state_name IS NOT NULL
            """
        ).fetchall()
    for location_id, village_name, district_name, state_name in matches:
        if state is None or normalize_name(state_name) != normalize_name(state[1]):
            continue
        key = normalize_name(village_name)
        settlement_names.setdefault(key, []).append(
            (location_id, district_name)
        )

    count = 0
    matched = 0
    district_names = sorted(
        {str(row["NAME"]).strip() for row in []},
    )
    district_name = None
    if district:
        district_name = district[1]
    for _, row in settlement_rows.iterrows():
        village_name = str(row["NAME"]).strip()
        population = int(row["TOT_P"]) if pd.notna(row["TOT_P"]) else None
        if population is None or population < 0:
            continue
        candidates = settlement_names.get(normalize_name(village_name), [])
        location_id = None
        matching_status = "unmatched"
        if len(candidates) == 1:
            location_id = candidates[0][0]
            matching_status = "matched-exact-name"
        elif candidates:
            same_district = [
                candidate for candidate in candidates
                if district_name and normalize_name(candidate[1]) == normalize_name(district_name)
            ]
            if len(same_district) == 1:
                location_id = same_district[0][0]
                matching_status = "matched-exact-name-district"
        raw = json.dumps(row.where(pd.notna(row), None).to_dict(), sort_keys=True, default=str)
        record_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        record_id = f"POP:{record_hash[:24]}"
        connection.execute(
            """
            INSERT OR REPLACE INTO population_records (
                record_id, location_id, geography_level, geography_name,
                state_name, district_name, subdistrict_name, population,
                observation_year, source_name, source_url, source_license,
                confidence, verification_status, matching_status,
                source_row_hash, imported_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                record_id, location_id, "settlement", village_name,
                state[1] if state else None,
                district_name,
                str(row["SUB-DISTT"]).strip() if pd.notna(row["SUB-DISTT"]) else None,
                population, 2011, source_name, source_url, source_license,
                "verified-census-2011", "verified",
                matching_status, record_hash, now(),
            ),
        )
        if location_id:
            matched += 1
            connection.execute(
                """
                UPDATE settlements
                SET population=?, population_confidence='verified-census-2011',
                    data_year=2011
                WHERE location_id=?
                """,
                (population, location_id),
            )
        count += 1
    connection.commit()
    return {
        "records": count,
        "matched_settlements": matched,
        "unmatched_records": count - matched,
        "state": state[1] if state else None,
        "district": district_name,
    }


def import_population_csv(connection, path, source_name, source_url,
                          source_license, observation_year,
                          confidence="provisional", verification_status="unverified"):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        required = {"geography_level", "geography_name", "population"}
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise ValueError(
                "Population CSV requires geography_level, geography_name, and population."
            )
        count = 0
        for row in reader:
            try:
                population = int(float(row["population"]))
            except (TypeError, ValueError):
                continue
            raw = json.dumps(row, sort_keys=True, ensure_ascii=False)
            record_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
            record_id = f"POP:{record_hash[:24]}"
            location_id = row.get("location_id") or None
            geography_level = row["geography_level"].strip().lower()
            matching_status = "matched" if location_id else row.get("matching_status", "unmatched")
            connection.execute(
                """
                INSERT OR REPLACE INTO population_records (
                    record_id, location_id, geography_level, geography_name,
                    state_name, district_name, subdistrict_name, population,
                    observation_year, source_name, source_url, source_license,
                    confidence, verification_status, matching_status,
                    source_row_hash, imported_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    record_id, location_id, geography_level,
                    row["geography_name"].strip(),
                    row.get("state_name") or None,
                    row.get("district_name") or None,
                    row.get("subdistrict_name") or None,
                    population, observation_year, source_name, source_url,
                    source_license, confidence, verification_status,
                    matching_status, record_hash, now(),
                ),
            )
            count += 1
    connection.commit()
    return count


def import_hazard_geojson(connection, path, hazard_type, dataset_name,
                          source_name, source_url, license_name,
                          publication_date=None, spatial_resolution=None,
                          geographic_coverage="India",
                          limitations=None, verification_status="provisional"):
    collection = json.loads(Path(path).read_text(encoding="utf-8"))
    raw_hash = hashlib.sha256(
        Path(path).read_bytes()
    ).hexdigest()[:24]
    dataset_id = f"HAZ:{hazard_type}:{raw_hash}"
    connection.execute(
        """
        INSERT OR REPLACE INTO hazard_datasets (
            dataset_id, hazard_type, dataset_name, source_name, source_url,
            license, publication_date, observation_start, observation_end,
            spatial_resolution, geographic_coverage, update_frequency,
            limitations, verification_status, imported_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            dataset_id, hazard_type, dataset_name, source_name, source_url,
            license_name, publication_date, None, None,
            spatial_resolution, geographic_coverage, None,
            limitations, verification_status, now(),
        ),
    )
    count = 0
    for feature in collection.get("features", []):
        properties = feature.get("properties") or {}
        geometry = feature.get("geometry")
        exposure_id = hashlib.sha256(
            json.dumps(feature, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()[:24]
        location_id = properties.get("location_id")
        status = properties.get("exposure_status", "actual hazard extent")
        value = properties.get("exposure_value")
        try:
            value = float(value) if value is not None else None
        except (TypeError, ValueError):
            value = None
        connection.execute(
            """
            INSERT OR REPLACE INTO hazard_exposures (
                exposure_id, dataset_id, location_id, geography_level,
                geography_name, exposure_status, exposure_value, exposure_class,
                confidence, observation_date, geometry_json
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                f"EXP:{exposure_id}", dataset_id, location_id,
                properties.get("geography_level"),
                properties.get("geography_name"),
                status, value, properties.get("exposure_class"),
                properties.get("confidence", "provisional"),
                properties.get("observation_date"),
                json.dumps(geometry, ensure_ascii=False) if geometry else None,
            ),
        )
        count += 1
    connection.commit()
    return count


def import_usgs_earthquakes(connection, path, source_url):
    collection = json.loads(Path(path).read_text(encoding="utf-8"))
    dataset_id = "HAZ:earthquake:usgs-india-2020-2026"
    connection.execute(
        """
        INSERT OR REPLACE INTO hazard_datasets (
            dataset_id, hazard_type, dataset_name, source_name, source_url,
            license, publication_date, observation_start, observation_end,
            spatial_resolution, geographic_coverage, update_frequency,
            limitations, verification_status, imported_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            dataset_id, "earthquake", "USGS Earthquake Catalog - India region",
            "U.S. Geological Survey", source_url,
            "USGS public domain / public data terms",
            None, "2020-01-01", "2026-11-20",
            "Epicenter point; catalog-dependent location uncertainty",
            "India region bounding box: 5N-38N, 68E-98E",
            "Live API; imported snapshot",
            "Historical catalog exposure only; not an official India seismic zoning map.",
            "authoritative-external",
            now(),
        ),
    )

    settlement_rows = connection.execute(
        "SELECT location_id, latitude, longitude FROM settlements"
    ).fetchall()
    points = [Point(longitude, latitude) for _, latitude, longitude in settlement_rows]
    tree = STRtree(points)

    import_count = 0
    exposure_count = 0
    for feature in collection.get("features", []):
        properties = feature.get("properties") or {}
        geometry = feature.get("geometry") or {}
        coordinates = geometry.get("coordinates") or []
        if len(coordinates) < 2:
            continue
        longitude, latitude = float(coordinates[0]), float(coordinates[1])
        magnitude = float(properties.get("mag")) if properties.get("mag") is not None else None
        if magnitude is None:
            continue
        # Explicit scenario radius for catalog proximity. This is exposure,
        # not a physical ground-shaking or risk model.
        radius_km = min(500.0, max(50.0, 100.0 * (2 ** ((magnitude - 4.5) / 1.5))))
        degree_buffer = radius_km / 111.0
        matches = tree.query(Point(longitude, latitude).buffer(degree_buffer))
        for point_index in matches:
            location_id, settlement_lat, settlement_lon = settlement_rows[int(point_index)]
            lat1 = __import__("math").radians(settlement_lat)
            lat2 = __import__("math").radians(latitude)
            delta_lat = lat2 - lat1
            delta_lon = __import__("math").radians(longitude - settlement_lon)
            haversine = (
                math.sin(delta_lat / 2) ** 2
                + math.cos(lat1) * math.cos(lat2)
                * math.sin(delta_lon / 2) ** 2
            )
            distance_km = 6371.0 * 2 * math.asin(
                min(1.0, math.sqrt(haversine))
            )
            if distance_km > radius_km:
                continue
            exposure_id = (
                f"EXP:earthquake:{properties.get('code') or feature.get('id')}"
                f":{location_id}"
            )
            observation_time = properties.get("time")
            observation_date = None
            if observation_time:
                try:
                    from datetime import datetime as dt, timezone
                    observation_date = dt.fromtimestamp(
                        int(observation_time) / 1000,
                        tz=timezone.utc,
                    ).isoformat()
                except (TypeError, ValueError, OverflowError):
                    pass
            connection.execute(
                """
                INSERT OR REPLACE INTO hazard_exposures (
                    exposure_id, dataset_id, location_id, geography_level,
                    geography_name, exposure_status, exposure_value, exposure_class,
                    confidence, observation_date, geometry_json
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    exposure_id, dataset_id, location_id, "settlement",
                    None, "catalog-proximity",
                    round(distance_km, 3), "within-scenario-radius",
                    "medium-event-location; settlement-point",
                    observation_date,
                    json.dumps({
                        "type": "Point",
                        "coordinates": [longitude, latitude],
                        "event_magnitude": magnitude,
                        "radius_km": round(radius_km, 3),
                    }),
                ),
            )
            exposure_count += 1
        import_count += 1
    connection.commit()
    return {"events": import_count, "settlement_exposures": exposure_count}


def import_shelter_csv(connection, path):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        required = {
            "shelter_id", "shelter_name", "latitude", "longitude", "capacity",
        }
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise ValueError(
                "Shelter CSV requires shelter_id, shelter_name, latitude, "
                "longitude, and capacity."
            )
        count = 0
        for row in reader:
            try:
                latitude = float(row["latitude"])
                longitude = float(row["longitude"])
                capacity = int(float(row["capacity"]))
            except (TypeError, ValueError):
                continue
            available = row.get("available_capacity")
            try:
                available_capacity = int(float(available)) if available else capacity
            except (TypeError, ValueError):
                available_capacity = capacity
            verification_status = row.get("verification_status", "unverified").strip().lower()
            geometry = json.dumps({
                "type": "Point",
                "coordinates": [longitude, latitude],
            })
            connection.execute(
                """
                INSERT OR REPLACE INTO verified_shelters (
                    shelter_id, shelter_name, facility_type, latitude, longitude,
                    capacity, available_capacity, accessibility,
                    availability_status, verification_status,
                    responsible_authority, source_name, source_url,
                    last_verified_at, geometry_json
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    row["shelter_id"].strip(),
                    row["shelter_name"].strip(),
                    row.get("facility_type") or None,
                    latitude, longitude, capacity, available_capacity,
                    row.get("accessibility") or None,
                    row.get("availability_status", "unknown").strip(),
                    verification_status,
                    row.get("responsible_authority") or None,
                    row.get("source_name") or None,
                    row.get("source_url") or None,
                    row.get("last_verified_at") or None,
                    geometry,
                ),
            )
            count += 1
        connection.commit()
        return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE_PATH)
    parser.add_argument("--population-csv")
    parser.add_argument("--population-source")
    parser.add_argument("--population-url")
    parser.add_argument("--population-license")
    parser.add_argument("--observation-year", type=int)
    parser.add_argument("--hazard-geojson")
    parser.add_argument("--hazard-type")
    parser.add_argument("--hazard-name")
    parser.add_argument("--hazard-source")
    parser.add_argument("--hazard-url")
    parser.add_argument("--hazard-license")
    parser.add_argument("--census-xls")
    parser.add_argument("--census-source")
    parser.add_argument("--census-url")
    parser.add_argument("--usgs-geojson")
    parser.add_argument("--shelter-csv")
    arguments = parser.parse_args()

    connection = sqlite3.connect(arguments.database)
    connection.execute("PRAGMA foreign_keys=ON")
    total = 0
    if arguments.population_csv:
        if not arguments.population_source or not arguments.observation_year:
            raise ValueError("--population-source and --observation-year are required")
        total += import_population_csv(
            connection,
            arguments.population_csv,
            arguments.population_source,
            arguments.population_url,
            arguments.population_license,
            arguments.observation_year,
        )
    if arguments.hazard_geojson:
        if not arguments.hazard_type or not arguments.hazard_name:
            raise ValueError("--hazard-type and --hazard-name are required")
        total += import_hazard_geojson(
            connection,
            arguments.hazard_geojson,
            arguments.hazard_type,
            arguments.hazard_name,
            arguments.hazard_source,
            arguments.hazard_url,
            arguments.hazard_license,
        )
    if arguments.census_xls:
        if not arguments.census_source or not arguments.census_url:
            raise ValueError("--census-source and --census-url are required")
        result = import_census_xls(
            connection,
            arguments.census_xls,
            arguments.census_source,
            arguments.census_url,
        )
        total += result["records"]
    if arguments.usgs_geojson:
        result = import_usgs_earthquakes(
            connection,
            arguments.usgs_geojson,
            "https://earthquake.usgs.gov/fdsnws/event/1/",
        )
        total += result["events"]
    if arguments.shelter_csv:
        total += import_shelter_csv(connection, arguments.shelter_csv)
    connection.close()
    print(json.dumps({"imported_records": total, "database": str(arguments.database)}, indent=2))


if __name__ == "__main__":
    main()
