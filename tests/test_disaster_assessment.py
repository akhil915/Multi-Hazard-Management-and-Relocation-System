import unittest

from backend.models.disaster_schemas import DisasterScenarioRequest
from backend.routes.disaster_assessment import (
    create_disaster_scenario,
    get_scenario_evacuation_demand,
    get_relocation_assignments,
    get_capacity_shortages,
    get_scenario_recommendations,
    get_relocation_routes,
)
from backend.services.disaster_assessment_service import disaster_assessment_engine


class DisasterAssessmentTests(unittest.TestCase):
    def setUp(self):
        disaster_assessment_engine._scenarios = {}

    def make_scenario(self, **overrides):
        values = {
            "disaster_type": "flood",
            "name": "Judges flood demonstration",
            "latitude": 30.55,
            "longitude": 79.55,
            "radius_km": 200,
            "severity": 1.5,
            "evacuation_percentage": 0.8,
            "shelter_availability": 1.0,
            "shelter_capacity_multiplier": 1.0,
            "include_road_fallback": True,
        }
        values.update(overrides)
        return create_disaster_scenario(
            DisasterScenarioRequest(**values)
        )

    def test_synthetic_scenario_assesses_and_calculates_demand(self):
        scenario = self.make_scenario()

        self.assertIn("DEMONSTRATION", scenario["data_status"])
        self.assertGreater(scenario["affected_settlement_count"], 0)
        self.assertGreater(scenario["known_population"], 0)
        self.assertGreater(scenario["estimated_evacuation_demand"], 0)
        for settlement in scenario["affected_settlements"]:
            self.assertEqual(
                settlement["estimated_evacuation_demand"],
                round(
                    settlement["known_population"]
                    * settlement["evacuation_percentage"]
                    * scenario["severity"]
                ),
            )
            self.assertEqual(
                settlement["remaining_population"],
                settlement["known_population"]
                - settlement["estimated_evacuation_demand"],
            )

    def test_capacity_allocation_does_not_exceed_shelter_capacity(self):
        scenario = self.make_scenario()
        allocation = scenario["allocation"]

        for shelter in allocation["shelters"]:
            self.assertGreaterEqual(shelter["remaining_capacity"], 0)
            self.assertEqual(
                shelter["projected_occupancy"],
                shelter["current_occupancy"] + shelter["assigned_evacuees"],
            )
            self.assertGreaterEqual(shelter["overload"], 0)

        assigned = sum(
            row["allocated_evacuees"]
            for row in allocation["assignments"]
        )
        self.assertEqual(
            assigned + allocation["unassigned_evacuees"],
            sum(
                row["required_evacuation_demand"]
                for row in allocation["assignments"]
            ),
        )

    def test_split_assignments_alternatives_and_unserved_demand(self):
        scenario = self.make_scenario()
        allocation = scenario["allocation"]

        self.assertTrue(
            any(
                len(row["destinations"]) > 1
                for row in allocation["assignments"]
            )
        )
        self.assertTrue(allocation["unassigned_evacuees"] > 0)
        self.assertTrue(allocation["unassigned"])
        self.assertTrue(
            all(
                "alternative_shelters" in row
                for row in allocation["assignments"]
            )
        )
        self.assertTrue(
            any(row["alternative_shelters"] for row in allocation["assignments"])
        )
        self.assertGreater(
            allocation["additional_shelter_capacity_required"],
            0,
        )

    def test_unavailable_shelter_scenario_returns_unassigned(self):
        scenario = self.make_scenario(shelter_availability=0.1)
        allocation = scenario["allocation"]

        self.assertEqual(allocation["unassigned_evacuees"], scenario["estimated_evacuation_demand"])
        self.assertTrue(all(row["assigned_evacuees"] == 0 for row in allocation["shelters"]))
        self.assertTrue(
            all(
                row["assignment_status"] == "unassigned"
                for row in allocation["assignments"]
            )
        )

    def test_scenario_modification_is_reproducible_and_does_not_mutate_base(self):
        base = self.make_scenario()
        base_id = base["scenario_id"]

        modified = disaster_assessment_engine.modify_scenario(
            base_id,
            {
                "evacuation_percentage": 0.20,
                "shelter_capacity_multiplier": 2.0,
                "severity": 1.0,
            },
        )

        self.assertNotEqual(modified["scenario_id"], base_id)
        self.assertEqual(modified["evacuation_percentage"], 0.20)
        self.assertLess(
            modified["estimated_evacuation_demand"],
            base["estimated_evacuation_demand"],
        )
        base_again = disaster_assessment_engine.get_scenario(base_id)
        self.assertEqual(base_again["evacuation_percentage"], 0.80)
        self.assertEqual(base_again["scenario_id"], base_id)

    def test_route_fallback_and_recommendation_api_data(self):
        scenario = self.make_scenario()
        scenario_id = scenario["scenario_id"]

        routes = get_relocation_routes(scenario_id)
        self.assertTrue(routes["items"])
        for route in routes["items"]:
            self.assertEqual(route["route_type"], "straight-line-provisional")
            self.assertGreaterEqual(route["distance_km"], 0)
            self.assertEqual(route["assignment_status"], "provisionally-assigned")

        demand = get_scenario_evacuation_demand(scenario_id)
        self.assertEqual(
            demand["estimated_evacuation_demand"],
            scenario["estimated_evacuation_demand"],
        )
        relocation = get_relocation_assignments(scenario_id)
        self.assertIn("assignments", relocation)
        capacity = get_capacity_shortages(scenario_id)
        self.assertGreater(capacity["additional_shelter_capacity_required"], 0)
        recommendations = get_scenario_recommendations(scenario_id)["items"]
        categories = {row["category"] for row in recommendations}
        self.assertIn("SHELTER_CAPACITY_SHORTAGE", categories)
        self.assertIn("VERIFY_ROUTE_AND_SHELTER_SAFETY", categories)


if __name__ == "__main__":
    unittest.main()
