import unittest
import sqlite3

from fastapi import HTTPException

from backend.models.schemas import IndiaSettlement, IndiaSettlementPage
from backend.routes.india import (
    get_india_boundaries,
    get_india_coverage,
    get_india_settlement,
    get_india_settlements,
)


class IndiaDataApiTests(unittest.TestCase):
    def test_imported_coverage_reports_actual_data_and_known_gaps(self):
        coverage = get_india_coverage()

        self.assertEqual(coverage["settlements_imported"], 546394)
        self.assertEqual(coverage["settlements_with_coordinates"], 546394)
        self.assertEqual(coverage["settlements_with_population"], 7385)
        self.assertIn("541", coverage["population_integration_note"])
        self.assertIn("earthquake", coverage["hazard_dataset_status"].lower())
        self.assertEqual(coverage["states_and_uts_total"], 36)
        self.assertEqual(coverage["states_and_uts_with_settlements"], 36)
        self.assertEqual(coverage["districts_in_imported_boundary_file"], 735)
        self.assertEqual(coverage["districts_with_settlements"], 734)
        self.assertEqual(coverage["verified_shelters"], 0)
        self.assertEqual(
            coverage["settlements_assigned_to_verified_shelters"],
            0,
        )
        self.assertIsNone(coverage["overloaded_verified_shelters"])
        self.assertGreater(coverage["settlements_without_state_assignment"], 0)
        self.assertGreater(coverage["settlements_without_district_assignment"], 0)

    def test_settlement_api_pages_and_filters_by_viewport(self):
        page = get_india_settlements(
            west=68,
            south=7,
            east=98,
            north=38,
            q=None,
            limit=3,
            offset=0,
        )
        response = IndiaSettlementPage.model_validate(page)

        self.assertEqual(response.limit, 3)
        self.assertEqual(len(response.items), 3)
        self.assertGreater(response.total, 3)
        self.assertTrue(response.has_more)
        for item in response.items:
            self.assertTrue(68 <= item.longitude <= 98)
            self.assertTrue(7 <= item.latitude <= 38)

    def test_hazard_and_shelter_gaps_are_explicit_not_zero_risk(self):
        first = get_india_settlements(
            west=None,
            south=None,
            east=None,
            north=None,
            q=None,
            limit=1,
            offset=0,
        )["items"][0]
        settlement = IndiaSettlement.model_validate(first)

        self.assertIsNone(settlement.risk_score)
        self.assertEqual(settlement.risk_level, "Unknown")
        self.assertEqual(settlement.risk_data_status, "Unavailable")
        self.assertEqual(
            settlement.hazard_scores.model_dump(),
            {
                "flood": None,
                "landslide": None,
                "heavy_rainfall": None,
                "overall": None,
            },
        )
        self.assertEqual(settlement.shelter_assignment_status, "Unassigned")
        self.assertIsNone(settlement.nearest_shelter_id)

    def test_settlement_lookup_and_local_search(self):
        item = get_india_settlements(
            west=None,
            south=None,
            east=None,
            north=None,
            q=None,
            limit=1,
            offset=0,
        )["items"][0]
        detail = IndiaSettlement.model_validate(
            get_india_settlement(item["location_id"])
        )
        self.assertEqual(detail.location_id, item["location_id"])

        search = get_india_settlements(
            west=None,
            south=None,
            east=None,
            north=None,
            q=detail.village_name[:3],
            limit=10,
            offset=0,
        )
        self.assertTrue(search["items"])
        self.assertTrue(
            all(
                result["village_name"].casefold().startswith(
                    detail.village_name[:3].casefold()
                )
                for result in search["items"]
            )
        )
        with self.assertRaises(HTTPException) as missing:
            get_india_settlement("GN:does-not-exist")
        self.assertEqual(missing.exception.status_code, 404)

    def test_boundary_endpoints_serve_states_and_state_scoped_districts(self):
        states = get_india_boundaries("state", None)
        self.assertEqual(len(states["features"]), 36)
        state_id = states["features"][0]["id"]
        districts = get_india_boundaries("district", state_id)
        self.assertTrue(districts["features"])
        self.assertTrue(
            all(
                feature["properties"]["state_boundary_id"] == state_id
                for feature in districts["features"]
            )
        )
        with self.assertRaises(HTTPException) as missing_state:
            get_india_boundaries("district", None)
        self.assertEqual(missing_state.exception.status_code, 422)

    def test_settlement_districts_match_their_boundary_parent_state(self):
        from backend.services.india_data_service import DATABASE_PATH

        with sqlite3.connect(DATABASE_PATH) as connection:
            mismatch_count = connection.execute(
                """
                SELECT COUNT(*)
                FROM settlements s
                JOIN districts d ON d.boundary_id = s.district_boundary_id
                WHERE d.state_boundary_id != s.state_boundary_id
                """
            ).fetchone()[0]
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]

        self.assertEqual(mismatch_count, 0)
        self.assertEqual(integrity, "ok")

    def test_provenance_endpoints_report_unavailable_data_not_zero_risk(self):
        from backend.routes.data_infrastructure import (
            get_population_coverage,
            get_hazard_datasets,
            get_verified_shelter_inventory,
            get_evacuation_demand,
        )

        population = get_population_coverage()
        self.assertIn(population["status"], {"Unavailable", "Available"})
        hazards = get_hazard_datasets(None)
        self.assertIn(hazards["status"], {"Unavailable", "Available"})
        shelters = get_verified_shelter_inventory()
        self.assertEqual(shelters["total"], 0)
        demand = get_evacuation_demand("flood", 0.30, None)
        self.assertEqual(demand["evacuation_proportion"], 0.30)
        self.assertGreaterEqual(demand["estimated_evacuation_demand"], 0)
        self.assertIn("missing", demand["uncertainty"].lower())

    def test_actual_population_and_earthquake_data_are_verified_and_gap_aware(self):
        from backend.routes.data_infrastructure import (
            get_population_coverage,
            get_hazard_datasets,
            get_hazard_exposure,
            get_evacuation_demand,
            get_verified_shelter_inventory,
            get_nationwide_shelter_assignments,
        )

        population = get_population_coverage()
        self.assertEqual(population["exact_population_records"], 541)
        self.assertGreater(population["settlements_with_exact_population"], 0)
        self.assertIn("Census", population["note"])

        hazards = get_hazard_datasets("earthquake")
        self.assertEqual(hazards["status"], "Available")
        self.assertEqual(hazards["total"], 1)
        exposures = get_hazard_exposure(hazard_type="earthquake", limit=5)
        self.assertGreater(exposures["total"], 0)
        self.assertEqual(exposures["status"], "Available")
        self.assertTrue(exposures["items"][0]["geometry"]["coordinates"])

        demand = get_evacuation_demand("earthquake", 0.30, None)
        self.assertGreater(demand["known_population"], 0)
        self.assertEqual(demand["observation_year"], 2011)
        self.assertEqual(
            demand["estimated_evacuation_demand"],
            round(demand["known_population"] * 0.30),
        )

        shelters = get_verified_shelter_inventory()
        self.assertEqual(shelters["total"], 0)
        assignment = get_nationwide_shelter_assignments(0.30, 50)
        self.assertEqual(assignment["status"], "Unavailable")
        self.assertEqual(assignment["verified_shelters"], 0)
        self.assertEqual(assignment["road_routing_status"], "Unavailable")


if __name__ == "__main__":
    unittest.main()
