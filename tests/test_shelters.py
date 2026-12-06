import copy
import json
import os
import unittest
from unittest.mock import patch

from backend.models.schemas import LocationDetail, ShelterCapacitySummary
from backend.routes.locations import get_all_locations, get_location_by_id
from backend.routes.shelters import (
    get_shelter_capacity_summary,
    get_shelter_carrying_capacity,
)
from backend.services.relocation_service import relocation_engine


DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "backend", "data")


def load_json(filename):
    with open(os.path.join(DATA_DIR, filename), "r", encoding="utf-8") as file:
        return json.load(file)


class ShelterAccountingTests(unittest.TestCase):
    def test_settlement_references_only_verified_shelters_or_are_unassigned(self):
        settlements = load_json("settlements_demo.json")
        shelters = load_json("shelters_demo.json")
        verified_ids = {shelter["shelter_id"] for shelter in shelters}
        expected_reassignments = {
            "LOC-UK-014": "SH-UK-006",
            "LOC-UK-015": "SH-UK-001",
            "LOC-HP-038": "SH-HP-001",
            "LOC-SK-040": "SH-SK-001",
            "LOC-UK-042": "SH-UK-006",
            "LOC-AS-043": "SH-AS-001",
        }

        self.assertEqual(
            {loc["location_id"]: loc["nearest_shelter_id"] for loc in settlements
             if loc["location_id"] in expected_reassignments},
            expected_reassignments,
        )
        self.assertTrue(all(
            loc.get("nearest_shelter_id") is None
            or loc["nearest_shelter_id"] in verified_ids
            for loc in settlements
        ))

        unassigned = [loc for loc in settlements if loc.get("nearest_shelter_id") is None]
        self.assertEqual(len(unassigned), 16)
        self.assertTrue(all(loc.get("shelter_assignment_note") for loc in unassigned))
        for shelter in shelters:
            self.assertGreater(shelter["capacity"], 0)
            self.assertGreaterEqual(shelter["current_occupancy"], 0)
            self.assertLessEqual(shelter["current_occupancy"], shelter["capacity"])

        assignments = {s["shelter_id"]: set(s["assigned_villages"]) for s in shelters}
        actual_assignments = {
            shelter_id: {
                loc["location_id"] for loc in settlements
                if loc.get("nearest_shelter_id") == shelter_id
            }
            for shelter_id in verified_ids
        }
        self.assertEqual(assignments, actual_assignments)
        api_locations = get_all_locations(None, None)
        self.assertTrue(all(
            loc["nearest_shelter_id"] is None
            or loc["shelter_assignment_status"] == "Assigned"
            and loc["shelter_assignment_distance_km"] <= 50
            for loc in api_locations
        ))

    def test_invalid_shelter_reference_is_counted_as_unassigned(self):
        location = copy.deepcopy(get_all_locations(None, None)[0])
        location.update({
            "nearest_shelter_id": "SH-NOT-IN-DATA",
            "risk_level": "Critical",
        })

        result = relocation_engine.assess_capacity([location])
        expected_demand = int(location["population"] * 0.60)

        self.assertEqual(result["unassigned_population"], location["population"])
        self.assertEqual(result["unassigned_demand"], expected_demand)
        self.assertEqual(result["assigned_population"], 0)
        self.assertEqual(sum(s["assigned_population"] for s in result["shelters"]), 0)
        assignment = relocation_engine.get_location_shelter_assignment(location)
        self.assertEqual(assignment["shelter_assignment_status"], "Unassigned")
        self.assertIsNone(assignment["nearest_shelter_id"])
        self.assertIn("SH-NOT-IN-DATA", assignment["shelter_assignment_note"])

    def test_location_apis_show_assignment_and_overcapacity_status(self):
        locations = get_all_locations(None, None)
        unassigned = next(loc for loc in locations if loc["location_id"] == "LOC-KL-029")
        self.assertEqual(unassigned["shelter_assignment_status"], "Unassigned")
        self.assertIsNone(unassigned["nearest_shelter_id"])
        self.assertIn("50 km", unassigned["shelter_assignment_note"])

        weather_result = {
            "status": "success",
            "source": "Mock Open-Meteo",
            "current": {"rainfall_24h_mm": 80, "temperature_c": 20},
        }
        with patch(
            "backend.routes.locations.weather_service.get_live_weather",
            return_value=weather_result,
        ):
            assigned_detail = LocationDetail.model_validate(
                get_location_by_id("LOC-UK-001")
            )
            unassigned_detail = LocationDetail.model_validate(
                get_location_by_id("LOC-KL-029")
            )

        self.assertEqual(assigned_detail.nearest_shelter["status"], "Overloaded")
        self.assertLess(assigned_detail.nearest_shelter["available_capacity"], 0)
        self.assertIsNone(unassigned_detail.nearest_shelter)
        self.assertEqual(
            unassigned_detail.shelter_assignment_status,
            "Unassigned",
        )

    def test_capacity_summary_reconciles_all_population_and_relocation_demand(self):
        summary = ShelterCapacitySummary.model_validate(get_shelter_capacity_summary())
        shelter_list = get_shelter_carrying_capacity()

        self.assertEqual(summary.total_population, 304500)
        self.assertEqual(summary.assigned_population, 158800)
        self.assertEqual(summary.unassigned_population, 145700)
        self.assertEqual(summary.total_evacuation_demand, 137508)
        self.assertEqual(summary.assigned_evacuation_demand, 79154)
        self.assertEqual(summary.unassigned_demand, 58354)
        self.assertEqual(
            summary.total_evacuation_demand,
            summary.assigned_evacuation_demand + summary.unassigned_demand,
        )
        self.assertEqual(
            summary.total_population,
            summary.assigned_population + summary.unassigned_population,
        )
        self.assertEqual(summary.total_demand, 168608)
        self.assertEqual(summary.net_surplus_deficit, -119108)
        self.assertEqual(summary.unassigned_location_count, 16)
        self.assertEqual(len(summary.unassigned_settlements), 16)

        for shelter in shelter_list:
            self.assertEqual(
                shelter["required_capacity"],
                shelter["current_occupancy"] + shelter["evacuation_demand"],
            )
            self.assertEqual(
                shelter["available_capacity"],
                shelter["capacity"] - shelter["required_capacity"],
            )
            if shelter["required_capacity"] > shelter["capacity"]:
                self.assertEqual(shelter["status"], "Overloaded")

    def test_overcapacity_is_reported_for_a_valid_assignment(self):
        shelter = {
            "shelter_id": "SH-TEST-001",
            "shelter_name": "Test Shelter",
            "latitude": 10.0,
            "longitude": 76.0,
            "capacity": 20,
            "current_occupancy": 10,
        }
        location = {
            "location_id": "LOC-TEST-001",
            "village_name": "Test Settlement",
            "region": "Test Region",
            "latitude": 10.0,
            "longitude": 76.0,
            "nearest_shelter_id": shelter["shelter_id"],
            "population": 100,
            "risk_level": "Critical",
        }

        with patch.object(relocation_engine, "shelters", [shelter]):
            result = relocation_engine.assess_capacity([location])

        assessed = result["shelters"][0]
        self.assertEqual(assessed["evacuation_demand"], 60)
        self.assertEqual(assessed["required_capacity"], 70)
        self.assertEqual(assessed["available_capacity"], -50)
        self.assertEqual(assessed["status"], "Overloaded")
        self.assertEqual(result["overloaded_count"], 1)


if __name__ == "__main__":
    unittest.main()
