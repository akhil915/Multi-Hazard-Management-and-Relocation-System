"""Download and normalize GeoNames settlements and geoBoundaries for India."""

import argparse
import json
import os
import re
import sqlite3
import unicodedata
import urllib.request
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "backend" / "data" / "india_wide"
SOURCE_DIR = DATA_DIR / "source"
DATABASE_PATH = DATA_DIR / "india.sqlite3"

SOURCES = {
    "geonames_india": {
        "url": "https://download.geonames.org/export/dump/IN.zip",
        "file": "IN.zip",
        "license": "CC BY 4.0",
    },
    "geonames_admin1": {
        "url": "https://download.geonames.org/export/dump/admin1CodesASCII.txt",
        "file": "admin1CodesASCII.txt",
        "license": "CC BY 4.0",
    },
    "geonames_admin2": {
        "url": "https://download.geonames.org/export/dump/admin2Codes.txt",
        "file": "admin2Codes.txt",
        "license": "CC BY 4.0",
    },
    "geoboundaries_districts": {
        "url": (
            "https://github.com/wmgeolab/geoBoundaries/raw/9469f09/"
            "releaseData/gbOpen/IND/ADM2/"
            "geoBoundaries-IND-ADM2_simplified.geojson"
        ),
        "file": "districts.geojson",
        "license": "ODbL 1.0",
        "boundary_year": "2021",
    },
    "geoboundaries_states": {
        "url": (
            "https://github.com/wmgeolab/geoBoundaries/raw/9469f09/"
            "releaseData/gbOpen/IND/ADM1/"
            "geoBoundaries-IND-ADM1_simplified.geojson"
        ),
        "file": "states.geojson",
        "license": "CC BY 2.5 IN",
        "boundary_year": "2011",
    },
}

SETTLEMENT_CODES = {
    "PPL",
    "PPLC",
    "PPLA",
    "PPLA2",
    "PPLA3",
    "PPLA4",
    "PPLA5",
    "PPLS",
    "PPLR",
}


def normalize_name(value):
    normalized = unicodedata.normalize("NFKD", value or "")
    ascii_name = normalized.encode("ascii", "ignore").decode("ascii").casefold()
    return re.sub(r"[^a-z0-9]+", "", ascii_name)


def download_sources():
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    for source in SOURCES.values():
        target = SOURCE_DIR / source["file"]
        if target.exists() and target.stat().st_size:
            continue
        request = urllib.request.Request(
            source["url"],
            headers={"User-Agent": "TRINETRA-data-import/1.0"},
        )
        temporary = target.with_suffix(target.suffix + ".part")
        with urllib.request.urlopen(request, timeout=120) as response:
            with temporary.open("wb") as output:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    output.write(chunk)
        os.replace(temporary, target)


def read_code_file(path, prefix):
    result = {}
    with path.open(encoding="utf-8") as source_file:
        for line in source_file:
            fields = line.rstrip("\n").split("\t")
            if fields[0].startswith(prefix):
                result[fields[0]] = fields
    return result


def make_tree(filename):
    collection = json.loads((SOURCE_DIR / filename).read_text(encoding="utf-8"))
    features = collection["features"]
    geometries = [shape(feature["geometry"]) for feature in features]
    return features, geometries, STRtree(geometries)


def assign_district_states(district_features, district_geometries, state_features,
                           state_geometries, state_tree):
    assignments = {}
    for index, (feature, geometry) in enumerate(
        zip(district_features, district_geometries)
    ):
        matches = state_tree.query(geometry, predicate="intersects")
        if len(matches):
            state_index = max(
                (int(match) for match in matches),
                key=lambda match: geometry.intersection(
                    state_geometries[match]
                ).area,
            )
            assignments[index] = state_features[state_index]["properties"]
    return assignments


def create_database(path):
    admin1_codes = read_code_file(SOURCE_DIR / "admin1CodesASCII.txt", "IN.")
    admin2_codes = read_code_file(SOURCE_DIR / "admin2Codes.txt", "IN.")
    state_features, state_geometries, state_tree = make_tree("states.geojson")
    district_features, district_geometries, district_tree = make_tree("districts.geojson")
    district_states = assign_district_states(
        district_features,
        district_geometries,
        state_features,
        state_geometries,
        state_tree,
    )
    state_by_name = {
        normalize_name(feature["properties"].get("shapeName")): feature["properties"]
        for feature in state_features
    }

    if path.exists():
        path.unlink()
    connection = sqlite3.connect(path)
    connection.execute("PRAGMA journal_mode=OFF")
    connection.execute("PRAGMA synchronous=OFF")
    connection.execute("PRAGMA temp_store=MEMORY")
    connection.executescript(
        """
        CREATE TABLE states (
            boundary_id TEXT PRIMARY KEY,
            state_name TEXT NOT NULL,
            state_code TEXT,
            geometry_json TEXT NOT NULL
        );
        CREATE TABLE districts (
            boundary_id TEXT PRIMARY KEY,
            district_name TEXT NOT NULL,
            state_boundary_id TEXT,
            state_name TEXT,
            geometry_json TEXT NOT NULL
        );
        CREATE TABLE settlements (
            location_id TEXT PRIMARY KEY,
            geoname_id INTEGER NOT NULL,
            village_name TEXT NOT NULL,
            ascii_name TEXT NOT NULL,
            feature_code TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            population INTEGER,
            state_code TEXT,
            state_name TEXT,
            state_boundary_id TEXT,
            district_code TEXT,
            district_name TEXT,
            district_boundary_id TEXT,
            record_updated_at TEXT,
            source_name TEXT NOT NULL,
            source_license TEXT NOT NULL,
            verification_status TEXT NOT NULL,
            coordinate_confidence TEXT NOT NULL,
            population_confidence TEXT,
            data_year INTEGER,
            rainfall REAL,
            temperature REAL,
            river_level REAL,
            elevation REAL,
            slope REAL,
            population_density REAL,
            distance_to_river REAL,
            road_access TEXT,
            hospital_distance REAL,
            historical_flood_count INTEGER,
            historical_landslide_count INTEGER,
            soil_saturation_index REAL,
            hazard_type TEXT,
            nearest_shelter_id TEXT
        );
        CREATE TABLE population_records (
            record_id TEXT PRIMARY KEY,
            location_id TEXT,
            geography_level TEXT NOT NULL,
            geography_name TEXT NOT NULL,
            state_name TEXT,
            district_name TEXT,
            subdistrict_name TEXT,
            population INTEGER,
            observation_year INTEGER,
            source_name TEXT NOT NULL,
            source_url TEXT,
            source_license TEXT,
            confidence TEXT NOT NULL,
            verification_status TEXT NOT NULL,
            matching_status TEXT NOT NULL,
            source_row_hash TEXT,
            imported_at TEXT NOT NULL
        );
        CREATE TABLE hazard_datasets (
            dataset_id TEXT PRIMARY KEY,
            hazard_type TEXT NOT NULL,
            dataset_name TEXT NOT NULL,
            source_name TEXT,
            source_url TEXT,
            license TEXT,
            publication_date TEXT,
            observation_start TEXT,
            observation_end TEXT,
            spatial_resolution TEXT,
            geographic_coverage TEXT,
            update_frequency TEXT,
            limitations TEXT,
            verification_status TEXT NOT NULL,
            imported_at TEXT NOT NULL
        );
        CREATE TABLE hazard_exposures (
            exposure_id TEXT PRIMARY KEY,
            dataset_id TEXT NOT NULL,
            location_id TEXT,
            geography_level TEXT,
            geography_name TEXT,
            exposure_status TEXT NOT NULL,
            exposure_value REAL,
            exposure_class TEXT,
            confidence TEXT,
            observation_date TEXT,
            geometry_json TEXT,
            FOREIGN KEY(dataset_id) REFERENCES hazard_datasets(dataset_id)
        );
        CREATE TABLE verified_shelters (
            shelter_id TEXT PRIMARY KEY,
            shelter_name TEXT NOT NULL,
            facility_type TEXT,
            latitude REAL,
            longitude REAL,
            capacity INTEGER,
            available_capacity INTEGER,
            accessibility TEXT,
            availability_status TEXT NOT NULL,
            verification_status TEXT NOT NULL,
            responsible_authority TEXT,
            source_name TEXT,
            source_url TEXT,
            last_verified_at TEXT,
            geometry_json TEXT
        );
        CREATE TABLE evacuation_scenarios (
            scenario_id TEXT PRIMARY KEY,
            hazard_type TEXT NOT NULL,
            scenario_name TEXT NOT NULL,
            evacuation_proportion REAL NOT NULL,
            assumptions TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        """
    )

    for feature in state_features:
        properties = feature["properties"]
        connection.execute(
            "INSERT INTO states VALUES (?, ?, ?, ?)",
            (
                properties.get("shapeID"),
                properties.get("shapeName"),
                properties.get("shapeISO"),
                json.dumps(feature["geometry"], separators=(",", ":")),
            ),
        )
    for index, feature in enumerate(district_features):
        properties = feature["properties"]
        parent = district_states.get(index, {})
        connection.execute(
            "INSERT INTO districts VALUES (?, ?, ?, ?, ?)",
            (
                properties.get("shapeID"),
                properties.get("shapeName"),
                parent.get("shapeID"),
                parent.get("shapeName"),
                json.dumps(feature["geometry"], separators=(",", ":")),
            ),
        )

    state_counts = Counter()
    district_counts = Counter()
    population_counts = Counter()
    batch_size = 10000
    batch = []

    with zipfile.ZipFile(SOURCE_DIR / "IN.zip") as archive:
        with archive.open("IN.txt") as source_file:
            for raw_line in source_file:
                fields = raw_line.decode("utf-8").rstrip("\n").split("\t")
                if (
                    len(fields) < 19
                    or fields[8] != "IN"
                    or fields[6] != "P"
                    or fields[7] not in SETTLEMENT_CODES
                ):
                    continue
                try:
                    latitude = float(fields[4])
                    longitude = float(fields[5])
                    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
                        continue
                    geoname_id = int(fields[0])
                except (TypeError, ValueError):
                    continue

                geonames_state_code = f"IN.{fields[10]}" if fields[10] else None
                state_record = admin1_codes.get(geonames_state_code, [])
                geonames_state_name = (
                    state_record[1] if len(state_record) > 1 else None
                )
                state_boundary = state_by_name.get(
                    normalize_name(geonames_state_name)
                )
                if state_boundary is None:
                    state_matches = state_tree.query(
                        Point(longitude, latitude),
                        predicate="within",
                    )
                    if len(state_matches):
                        state_boundary = state_features[int(state_matches[0])][
                            "properties"
                        ]
                state_code = (
                    state_boundary.get("shapeISO")
                    or state_boundary.get("shapeID")
                    if state_boundary
                    else None
                )
                state_name = (
                    state_boundary.get("shapeName") if state_boundary else None
                )
                state_boundary_id = (
                    state_boundary.get("shapeID") if state_boundary else None
                )
                district_code = (
                    f"IN.{fields[10]}.{fields[11]}"
                    if fields[10] and fields[11]
                    else None
                )
                district_record = admin2_codes.get(district_code, [])
                district_code_name = district_record[2] if len(district_record) > 2 else None
                population_value = 0
                try:
                    population_value = int(fields[14] or 0)
                except ValueError:
                    pass
                population = population_value if population_value > 0 else None

                batch.append({
                    "location_id": f"GN:{geoname_id}",
                    "geoname_id": geoname_id,
                    "village_name": fields[1],
                    "ascii_name": fields[2],
                    "feature_code": fields[7],
                    "latitude": latitude,
                    "longitude": longitude,
                    "population": population,
                    "state_code": state_code,
                    "state_name": state_name,
                    "state_boundary_id": state_boundary_id,
                    "geonames_state_name": geonames_state_name,
                    "district_code": district_code,
                    "district_code_name": district_code_name,
                    "record_updated_at": fields[18] or None,
                })

                if len(batch) >= batch_size:
                    batch = insert_spatial_batch(
                        connection,
                        batch,
                        state_tree,
                        state_features,
                        district_tree,
                        district_features,
                        district_states,
                        state_counts,
                        district_counts,
                        population_counts,
                    )

            if batch:
                insert_spatial_batch(
                    connection,
                    batch,
                    state_tree,
                    state_features,
                    district_tree,
                    district_features,
                    district_states,
                    state_counts,
                    district_counts,
                    population_counts,
                )

    connection.executescript(
        """
        CREATE INDEX idx_settlements_state ON settlements(state_code);
        CREATE INDEX idx_settlements_district ON settlements(district_boundary_id);
        CREATE INDEX idx_settlements_lat_lon ON settlements(latitude, longitude);
        CREATE INDEX idx_settlements_population ON settlements(population DESC);
        CREATE INDEX idx_settlements_name ON settlements(village_name COLLATE NOCASE);
        """
    )

    counts = connection.execute(
        """
        SELECT COUNT(*),
               SUM(CASE WHEN population IS NOT NULL THEN 1 ELSE 0 END),
               COUNT(DISTINCT state_boundary_id),
               COUNT(DISTINCT district_boundary_id)
        FROM settlements
        """
    ).fetchone()
    metadata = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "settlements_imported": counts[0],
        "settlements_with_coordinates": counts[0],
        "settlements_with_population": counts[1] or 0,
        "states_and_uts_in_boundaries": len(state_features),
        "states_and_uts_with_settlements": counts[2] or 0,
        "districts_in_boundaries": len(district_features),
        "districts_with_settlements": counts[3] or 0,
        "settlements_with_district_assignment": connection.execute(
            "SELECT COUNT(*) FROM settlements WHERE district_boundary_id IS NOT NULL"
        ).fetchone()[0],
        "settlements_without_district_assignment": connection.execute(
            "SELECT COUNT(*) FROM settlements WHERE district_boundary_id IS NULL"
        ).fetchone()[0],
        "settlement_counts_by_state_code": dict(state_counts),
        "population_record_counts_by_state_code": dict(population_counts),
        "district_counts_by_boundary_id": dict(district_counts),
        "verified_shelters": 0,
        "source_manifest": [
            {
                "name": name,
                "url": source["url"],
                "license": source["license"],
                "boundary_year": source.get("boundary_year"),
                "file": source["file"],
            }
            for name, source in SOURCES.items()
        ],
        "population_limitations": (
            "GeoNames population values are estimates with unknown observation years; "
            "they are not Census-verified and may overlap across settlement records."
        ),
        "shelter_limitations": (
            "No nationwide shelter capacity dataset was imported. Existing demo shelters "
            "are synthetic and are not counted as verified."
        ),
    }
    connection.executemany(
        "INSERT INTO metadata(key, value) VALUES (?, ?)",
        [(key, json.dumps(value, ensure_ascii=False)) for key, value in metadata.items()],
    )
    connection.commit()
    connection.close()
    return metadata


def insert_spatial_batch(connection, rows, state_tree, state_features,
                         district_tree, district_features, district_states,
                         state_counts, district_counts, population_counts):
    points = [Point(row["longitude"], row["latitude"]) for row in rows]
    point_array = np.asarray(points, dtype=object)
    state_matches = state_tree.query(point_array, predicate="within")
    state_by_row = {}
    for row_index, state_index in zip(state_matches[0], state_matches[1]):
        state_by_row.setdefault(int(row_index), []).append(int(state_index))

    district_matches = district_tree.query(point_array, predicate="within")
    districts_by_row = {}
    for row_index, district_index in zip(
        district_matches[0], district_matches[1]
    ):
        districts_by_row.setdefault(int(row_index), []).append(int(district_index))

    values = []
    for row_index, row in enumerate(rows):
        state_candidates = state_by_row.get(row_index, [])
        preferred_state = row["state_boundary_id"]
        state_index = next(
            (
                index for index in state_candidates
                if state_features[index]["properties"].get("shapeID") == preferred_state
            ),
            state_candidates[0] if state_candidates else None,
        )
        if state_index is not None:
            state = state_features[state_index]["properties"]
            row["state_code"] = state.get("shapeISO") or state.get("shapeID")
            row["state_name"] = state.get("shapeName")
            row["state_boundary_id"] = state.get("shapeID")

        district_index = next(
            (
                index for index in districts_by_row.get(row_index, [])
                if district_states.get(index, {}).get("shapeID")
                == row["state_boundary_id"]
            ),
            None,
        )
        feature = (
            district_features[district_index]
            if district_index is not None
            else None
        )
        properties = feature["properties"] if feature else {}
        district_id = properties.get("shapeID")
        district_name = properties.get("shapeName") or row["district_code_name"]
        values.append((
            row["location_id"],
            row["geoname_id"],
            row["village_name"],
            row["ascii_name"],
            row["feature_code"],
            row["latitude"],
            row["longitude"],
            row["population"],
            row["state_code"],
            row["state_name"],
            row["state_boundary_id"],
            row["district_code"],
            district_name,
            district_id,
            row["record_updated_at"],
            "GeoNames India Gazetteer",
            "CC BY 4.0",
            "unverified",
            "medium",
            "low" if row["population"] is not None else None,
            *([None] * 15),
        ))
        if row["population"] is not None:
            population_counts[row["state_code"]] += 1
        if row["state_boundary_id"]:
            state_counts[row["state_code"]] += 1
        if district_id:
            district_counts[district_id] += 1

    connection.executemany(
        """
        INSERT INTO settlements (
            location_id, geoname_id, village_name, ascii_name, feature_code,
            latitude, longitude, population, state_code, state_name,
            state_boundary_id, district_code, district_name, district_boundary_id,
            record_updated_at, source_name, source_license, verification_status,
            coordinate_confidence, population_confidence, data_year,
            rainfall, temperature, river_level, elevation, slope,
            population_density, distance_to_river, road_access, hospital_distance,
            historical_flood_count, historical_landslide_count, soil_saturation_index,
            hazard_type, nearest_shelter_id
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        values,
    )
    connection.commit()
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--download",
        action="store_true",
        help="download source files that are not already present",
    )
    arguments = parser.parse_args()
    if arguments.download:
        download_sources()
    for source in SOURCES.values():
        if not (SOURCE_DIR / source["file"]).exists():
            raise FileNotFoundError(
                f"Missing {SOURCE_DIR / source['file']}; run with --download first."
            )
    metadata = create_database(DATABASE_PATH)
    print(json.dumps(metadata, ensure_ascii=False, indent=2))
    print(f"SQLite dataset written to {DATABASE_PATH}")


if __name__ == "__main__":
    main()
