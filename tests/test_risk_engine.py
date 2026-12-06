import copy
import unittest
from unittest.mock import patch

from backend.main import imd_warnings, recent_disasters
from backend.models.schemas import (
    LocationDetail,
    LocationScore,
    RiskPredictionResponse,
    SimulationRequest,
)
from backend.routes.alerts import get_recent_alerts
from backend.routes.dashboard import get_dashboard_summary
from backend.routes.glof import get_glacial_lakes
from backend.routes.locations import (
    get_all_locations,
    get_historical_rainfall,
    get_location_by_id,
    get_river_network,
    get_weather_for_coordinates,
    search_locations,
    load_settlements,
)
from backend.routes.risk import (
    CustomPredictionInput,
    get_model_risk_factors,
    predict_hazard_risk,
)
from backend.routes.shelters import get_shelter_carrying_capacity
from backend.routes.simulation import run_what_if_simulation
from backend.services.risk_service import risk_engine


class RiskEngineTests(unittest.TestCase):
    def assert_score_in_range(self, score):
        self.assertIsNotNone(score)
        self.assertGreaterEqual(score, 0)
        self.assertLessEqual(score, 100)

    def assert_tier_matches_score(self, score, tier):
        expected_tier, _ = risk_engine.get_risk_tier(score)
        self.assertEqual(tier, expected_tier)

    def test_locations_return_hazard_scores(self):
        locations = get_all_locations(None, None)

        self.assertTrue(locations)
        location = LocationScore.model_validate(locations[0])
        self.assertEqual(
            set(location.hazard_scores.model_dump()),
            {"flood", "landslide", "heavy_rainfall", "overall"},
        )
        for score in location.hazard_scores.model_dump().values():
            self.assert_score_in_range(score)
        self.assertEqual(location.risk_score, location.hazard_scores.overall)
        self.assert_tier_matches_score(location.risk_score, location.risk_level)

    def test_prediction_returns_hazard_scores_and_active_method(self):
        result = predict_hazard_risk(CustomPredictionInput(
            rainfall=100,
            river_level=4,
            slope=25,
            distance_to_river=1,
        ))
        response = RiskPredictionResponse.model_validate(result)

        self.assertEqual(response.scoring_method, "weighted_heuristic")
        self.assertNotIn("model_used", result)
        self.assertEqual(response.risk_score, response.hazard_scores.overall)
        self.assert_tier_matches_score(response.risk_score, response.risk_level)
        for score in response.hazard_scores.model_dump().values():
            self.assert_score_in_range(score)

    def test_simulation_recalculates_all_hazard_scores(self):
        location = copy.deepcopy(load_settlements()[0])
        location.update({
            "rainfall": 50,
            "river_level": 3,
            "soil_saturation_index": 0.4,
        })
        baseline_scores = risk_engine.calculate_hazard_scores(location)

        with patch("backend.routes.simulation.load_settlements", return_value=[location]):
            result = run_what_if_simulation(SimulationRequest(
                location_id=location["location_id"],
                apply_to_all=False,
                rainfall_delta_pct=100,
                river_level_delta_m=1,
            ))

        simulated = result.simulated_locations[0]
        simulated_hazards = simulated.hazard_scores
        self.assertEqual(simulated.rainfall, 100)
        self.assertGreater(simulated_hazards.heavy_rainfall, baseline_scores["heavy_rainfall"])
        self.assertGreater(simulated_hazards.flood, baseline_scores["flood"])
        self.assertGreater(simulated_hazards.landslide, baseline_scores["landslide"])
        self.assertEqual(simulated.risk_score, simulated_hazards.overall)
        self.assertEqual(simulated.baseline_score, baseline_scores["overall"])
        self.assertEqual(
            simulated.score_delta,
            round(simulated.risk_score - simulated.baseline_score, 1),
        )
        self.assert_tier_matches_score(simulated.risk_score, simulated.risk_level)
        for score in simulated_hazards.model_dump().values():
            self.assert_score_in_range(score)

    def test_scores_stay_bounded_and_tier_matches(self):
        locations = get_all_locations(None, None)
        for location in locations:
            self.assert_score_in_range(location["risk_score"])
            self.assert_tier_matches_score(location["risk_score"], location["risk_level"])
            for score in location["hazard_scores"].values():
                self.assert_score_in_range(score)

    def test_missing_measurements_are_unknown_not_zero_risk(self):
        scores = risk_engine.calculate_hazard_scores({})

        self.assertEqual(scores, {
            "flood": None,
            "landslide": None,
            "heavy_rainfall": None,
            "overall": None,
        })
        self.assertIsNone(risk_engine.calculate_risk_score({}))
        self.assertEqual(risk_engine.get_risk_tier(None), ("Unknown", "#64748b"))
        self.assertEqual(
            risk_engine.get_main_risk_factors({})[0]["factor_name"],
            "Insufficient Observation Data",
        )
        self.assertIn(
            "missing environmental measurements",
            risk_engine.get_recommended_actions("Unknown", {})[0],
        )

        partial_scores = risk_engine.calculate_hazard_scores({"rainfall": 100})
        self.assertEqual(partial_scores["heavy_rainfall"], 50)
        self.assertGreater(partial_scores["overall"], 0)
        self.assertEqual(
            risk_engine.calculate_hazard_scores({"elevation": 1000})["overall"],
            None,
        )

    def test_increasing_rainfall_does_not_reduce_rain_driven_risk(self):
        fixed_inputs = {
            "river_level": 4,
            "distance_to_river": 1,
            "slope": 25,
            "soil_saturation_index": 0.4,
            "historical_flood_count": 1,
            "historical_landslide_count": 1,
        }
        scores = [
            risk_engine.calculate_hazard_scores({**fixed_inputs, "rainfall": rainfall})
            for rainfall in (20, 50, 100, 150, 200, 300)
        ]

        for lower, higher in zip(scores, scores[1:]):
            self.assertGreaterEqual(higher["heavy_rainfall"], lower["heavy_rainfall"])
            self.assertGreaterEqual(higher["flood"], lower["flood"])
            self.assertGreaterEqual(higher["landslide"], lower["landslide"])
            self.assertGreaterEqual(higher["overall"], lower["overall"])

    def test_existing_local_endpoints_and_external_integrations(self):
        locations = get_all_locations(None, None)
        self.assertTrue(locations)
        LocationScore.model_validate(locations[0])

        weather_result = {
            "status": "success",
            "source": "Mock Open-Meteo",
            "current": {"rainfall_24h_mm": 80, "temperature_c": 20},
        }
        with patch(
            "backend.routes.locations.weather_service.get_live_weather",
            return_value=weather_result,
        ):
            detail = LocationDetail.model_validate(
                get_location_by_id(locations[0]["location_id"])
            )
            self.assertEqual(detail.hazard_scores.overall, detail.risk_score)
            self.assertEqual(get_weather_for_coordinates(10, 76), weather_result)

        with patch(
            "backend.routes.locations.search_location",
            return_value=[{"name": "Mock location"}],
        ):
            self.assertEqual(search_locations("Mock place")["count"], 1)

        history_result = {"status": "success", "daily": []}
        with patch(
            "backend.routes.locations.weather_service.get_historical_rainfall",
            return_value=history_result,
        ):
            self.assertEqual(
                get_historical_rainfall(10, 76, "2026-01-01", "2026-01-02"),
                history_result,
            )

        self.assertEqual(get_river_network()["type"], "FeatureCollection")
        self.assertTrue(get_shelter_carrying_capacity())
        self.assertTrue(get_recent_alerts())
        self.assertGreater(get_dashboard_summary().total_locations, 0)
        self.assertTrue(get_glacial_lakes())
        self.assertEqual(get_model_risk_factors()["scoring_method"], "weighted_heuristic")

        with patch("backend.main.get_recent_disasters", return_value={"status": "mocked"}):
            self.assertEqual(recent_disasters(30), {"status": "mocked"})
        with patch("backend.main.get_imd_district_warnings", return_value={"alerts": []}):
            self.assertEqual(imd_warnings(), {"alerts": []})


if __name__ == "__main__":
    unittest.main()
