import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.main import app

from backend.models.geographic_schemas import (
    GeographicSimulationRequest,
)
from backend.services.geographic_simulation_service import (
    geographic_simulation_engine,
)
from backend.services.terrain_service import terrain_provider
from backend.routes.geographic_simulation import (
    discover_location_hazards,
    get_simulation_impact,
)


class GeographicSimulationTests(unittest.TestCase):
    def setUp(self):
        geographic_simulation_engine._scenarios = {}

    def test_location_hazard_discovery_is_location_aware_and_gap_aware(self):
        result = discover_location_hazards(30.55, 79.55)
        hazard_types = {item["hazard_type"] for item in result["hazards"]}
        self.assertIn("flood", hazard_types)
        self.assertIn("earthquake", hazard_types)
        self.assertIn("cyclone", hazard_types)
        earthquake = next(
            item for item in result["hazards"]
            if item["hazard_type"] == "earthquake"
        )
        self.assertTrue(earthquake["simulation_available"])
        self.assertIn("not comprehensive", " ".join(earthquake["limitations"]).lower())

    def test_flood_mvp_generates_geometry_settlements_and_demand(self):
        result = geographic_simulation_engine.create_simulation(
            GeographicSimulationRequest(
                hazard_type="flood",
                name="Test flood",
                latitude=30.55,
                longitude=79.55,
                severity=1.5,
                parameters={
                    "radius_km": 200,
                    "water_level_m": 3,
                    "evacuation_percentage": 0.8,
                },
            )
        )
        self.assertEqual(result["data_status"], "model-derived-scenario-proxy")
        self.assertEqual(result["hazard_type"], "flood")
        self.assertEqual(result["impact_geometry"]["type"], "Polygon")
        self.assertGreater(result["affected_settlement_count"], 0)
        self.assertGreater(result["known_population"], 0)
        self.assertEqual(
            result["estimated_evacuation_demand"],
            round(result["affected_population"] * 0.8),
        )
        self.assertEqual(
            result["building_exposure"]["status"],
            "unavailable",
        )

    def test_earthquake_scenario_generates_schematic_zones(self):
        result = geographic_simulation_engine.create_simulation(
            GeographicSimulationRequest(
                hazard_type="earthquake",
                name="Test earthquake",
                latitude=30.55,
                longitude=79.55,
                severity=1.0,
                parameters={"magnitude": 6.5, "depth_km": 15},
            )
        )
        self.assertEqual(result["hazard_type"], "earthquake")
        self.assertEqual(result["epicentre"]["magnitude"], 6.5)
        self.assertEqual(len(result["intensity_zones"]), 3)
        for zone in result["intensity_zones"]:
            self.assertEqual(zone["geometry"]["type"], "Polygon")
            self.assertIn("schematic", zone["status"])

    def test_simulation_modification_returns_new_reproducible_scenario(self):
        original = geographic_simulation_engine.create_simulation(
            GeographicSimulationRequest(
                hazard_type="flood",
                latitude=30.55,
                longitude=79.55,
                severity=1.0,
                parameters={"radius_km": 100, "evacuation_percentage": 0.3},
            )
        )
        modified = geographic_simulation_engine.modify_simulation(
            original["scenario_id"],
            severity=2.0,
            parameters={"radius_km": 200},
        )
        self.assertIsNotNone(modified)
        self.assertNotEqual(modified["scenario_id"], original["scenario_id"])
        self.assertEqual(modified["severity"], 2.0)
        original_again = geographic_simulation_engine.get_simulation(
            original["scenario_id"]
        )
        self.assertEqual(original_again["severity"], 1.0)

    def test_visualization_only_hazards_are_not_reported_as_real_impact(self):
        result = geographic_simulation_engine.create_simulation(
            GeographicSimulationRequest(
                hazard_type="landslide",
                latitude=20.0,
                longitude=85.0,
                severity=1.0,
                parameters={"wind_speed_kph": 120},
            )
        )
        self.assertEqual(result["data_status"], "visualization-only-unvalidated")
        self.assertIsNone(result["affected_population"])
        self.assertIsNone(result["estimated_evacuation_demand"])

    def test_missing_buildings_is_explicit(self):
        result = geographic_simulation_engine.create_simulation(
            GeographicSimulationRequest(
                hazard_type="flood",
                latitude=30.55,
                longitude=79.55,
                severity=1.0,
            )
        )
        impact = get_simulation_impact(result["scenario_id"])
        self.assertEqual(
            impact["building_exposure"]["status"],
            "unavailable",
        )

    def test_all_geographic_api_endpoints_and_error_paths(self):
        client = TestClient(app)

        discovery = client.get(
            "/api/simulations/hazards/discover",
            params={"latitude": 30.55, "longitude": 79.55},
        )
        self.assertEqual(discovery.status_code, 200)

        missing_discovery = client.get(
            "/api/simulations/hazards/discover",
            params={"latitude": 30.55},
        )
        self.assertEqual(missing_discovery.status_code, 422)

        creation = client.post(
            "/api/simulations",
            json={
                "hazard_type": "flood",
                "latitude": 30.55,
                "longitude": 79.55,
                "severity": 1.5,
                "parameters": {
                    "radius_km": 100,
                    "evacuation_percentage": 0.30,
                },
            },
        )
        self.assertEqual(creation.status_code, 200)
        scenario = creation.json()
        scenario_id = scenario["scenario_id"]

        self.assertEqual(
            client.get(
                f"/api/simulations/{scenario_id}"
            ).status_code,
            200,
        )
        self.assertEqual(
            client.get(
                f"/api/simulations/{scenario_id}/impact"
            ).status_code,
            200,
        )

        modification = client.post(
            f"/api/simulations/{scenario_id}/modify",
            json={"severity": 2.0, "parameters": {"radius_km": 150}},
        )
        self.assertEqual(modification.status_code, 200)
        modified = modification.json()
        self.assertEqual(modified["severity"], 2.0)

        frames = client.get(
            f"/api/simulations/{scenario_id}/frames",
            params={"frames": 4},
        )
        self.assertEqual(frames.status_code, 200)
        self.assertEqual(frames.json()["status"], "available")
        self.assertEqual(len(frames.json()["frames"]), 4)

        evacuation = client.post(
            f"/api/simulations/{scenario_id}/evacuation",
            params={"evacuation_percentage": 0.30},
        )
        self.assertEqual(evacuation.status_code, 200)
        self.assertIn("allocation", evacuation.json())

        invalid_bbox = client.get(
            f"/api/simulations/{scenario_id}/buildings",
            params={
                "west": 80,
                "south": 30,
                "east": 79,
                "north": 31,
            },
        )
        self.assertEqual(invalid_bbox.status_code, 422)

        with patch.object(
            geographic_simulation_engine,
            "query_building_footprints",
            return_value={
                "status": "available",
                "source": "OpenStreetMap Overpass",
                "license": "ODbL 1.0",
                "count": 0,
                "features": [],
                "limitations": ["Coverage is not guaranteed."],
            },
        ):
            valid_bbox = client.get(
                f"/api/simulations/{scenario_id}/buildings",
                params={
                    "west": 79,
                    "south": 30,
                    "east": 80,
                    "north": 31,
                },
            )
        self.assertEqual(valid_bbox.status_code, 200)
        self.assertEqual(valid_bbox.json()["count"], 0)

        missing_bbox = client.get(
            f"/api/simulations/{scenario_id}/buildings"
        )
        self.assertEqual(missing_bbox.status_code, 422)

        for nonexistent_path in (
            "/api/simulations/not-a-scenario",
            "/api/simulations/not-a-scenario/impact",
            "/api/simulations/not-a-scenario/frames",
            "/api/simulations/not-a-scenario/buildings",
        ):
            params = (
                {"west": 79, "south": 30, "east": 80, "north": 31}
                if nonexistent_path.endswith("/buildings")
                else None
            )
            response = client.get(nonexistent_path, params=params)
            self.assertEqual(response.status_code, 404)

        nonexistent_modify = client.post(
            "/api/simulations/not-a-scenario/modify",
            json={"severity": 1.0, "parameters": {}},
        )
        self.assertEqual(nonexistent_modify.status_code, 404)

        nonexistent_evacuate = client.post(
            "/api/simulations/not-a-scenario/evacuation"
        )
        self.assertEqual(nonexistent_evacuate.status_code, 404)

        invalid_evacuate = client.post(
            f"/api/simulations/{scenario_id}/evacuation",
            params={"evacuation_percentage": 1.5},
        )
        self.assertEqual(invalid_evacuate.status_code, 422)

        invalid_frames = client.get(
            f"/api/simulations/{scenario_id}/frames",
            params={"frames": 1},
        )
        self.assertEqual(invalid_frames.status_code, 422)

        out_of_bounds = client.get(
            "/api/simulations/hazards/discover",
            params={"latitude": 91, "longitude": 79},
        )
        self.assertEqual(out_of_bounds.status_code, 422)

        invalid_creation = client.post(
            "/api/simulations",
            json={
                "hazard_type": "unknown",
                "latitude": 30.55,
                "longitude": 79.55,
            },
        )
        self.assertEqual(invalid_creation.status_code, 422)

    def test_cyclone_model_generates_track_zones_and_evacuates(self):
        result = geographic_simulation_engine.create_simulation(
            GeographicSimulationRequest(
                hazard_type="cyclone",
                name="Cyclone validation",
                latitude=12.0,
                longitude=80.0,
                severity=1.5,
                parameters={
                    "max_wind_kph": 180,
                    "radius_max_wind_km": 40,
                    "wind_radius_km": 300,
                    "movement_direction_deg": 315,
                    "forward_speed_kph": 25,
                    "duration_hours": 24,
                    "evacuation_percentage": 0.30,
                },
            )
        )
        self.assertEqual(result["hazard_type"], "cyclone")
        self.assertEqual(result["data_status"], "parametric-cyclone-scenario")
        self.assertEqual(len(result["wind_zones"]), 3)
        self.assertGreater(len(result["track"]["coordinates"]), 1)
        self.assertGreater(len(result["wind_vectors"]), 0)
        self.assertGreaterEqual(result["affected_settlement_count"], 0)
        self.assertIn("not a forecast", result["methodology"].lower())

        modified = geographic_simulation_engine.modify_simulation(
            result["scenario_id"],
            severity=2.0,
            parameters={
                "max_wind_kph": 220,
                "wind_radius_km": 400,
            },
        )
        self.assertNotEqual(modified["scenario_id"], result["scenario_id"])
        self.assertEqual(modified["cyclone"]["maximum_sustained_wind_kph"], 220)
        self.assertEqual(modified["cyclone"]["wind_field_radius_km"], 400)

    def test_cyclone_api_creation_frames_and_evacuation_handoff(self):
        client = TestClient(app)
        created = client.post(
            "/api/simulations",
            json={
                "hazard_type": "cyclone",
                "latitude": 12.0,
                "longitude": 80.0,
                "severity": 1.0,
                "parameters": {
                    "max_wind_kph": 160,
                    "radius_max_wind_km": 35,
                    "wind_radius_km": 250,
                    "movement_direction_deg": 315,
                    "forward_speed_kph": 20,
                    "duration_hours": 18,
                    "evacuation_percentage": 0.30,
                },
            },
        )
        self.assertEqual(created.status_code, 200)
        scenario_id = created.json()["scenario_id"]

        frames = client.get(
            f"/api/simulations/{scenario_id}/frames",
            params={"frames": 5},
        )
        self.assertEqual(frames.status_code, 200)
        self.assertEqual(len(frames.json()["frames"]), 5)

        evacuation = client.post(
            f"/api/simulations/{scenario_id}/evacuation",
            params={"evacuation_percentage": 0.30},
        )
        self.assertEqual(evacuation.status_code, 200)
        self.assertIn("geographic_simulation_id", evacuation.json())

    def test_terrain_bbox_validation_and_provider_fallback(self):
        with self.assertRaises(ValueError):
            terrain_provider.get_bbox_terrain(
                west=80,
                south=10,
                east=79,
                north=11,
                grid_spacing_km=10,
            )
        with self.assertRaises(ValueError):
            terrain_provider.get_elevation(91, 80)

        with patch.object(
            terrain_provider,
            "get_elevation",
            return_value={
                "elevation_m": None,
                "status": "unavailable",
                "source": "Open-Meteo Elevation API",
                "source_url": "https://open-meteo.com/en/docs/elevation-api",
                "resolution_m": None,
                "retrieved_at": None,
                "cache": "miss",
            },
        ):
            terrain = terrain_provider.calculate_terrain_inundation(
                center_latitude=12.0,
                center_longitude=80.0,
                radius_km=20,
                water_level_m=5,
                grid_spacing_km=10,
            )
        self.assertEqual(terrain["status"], "fallback")
        self.assertIn(
            "terrain data unavailable",
            terrain["fallback_reason"].lower(),
        )


if __name__ == "__main__":
    unittest.main()
