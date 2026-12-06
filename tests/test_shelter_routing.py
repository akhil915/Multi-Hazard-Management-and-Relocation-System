import unittest
from unittest.mock import patch
import requests

from fastapi.testclient import TestClient

from backend.main import app
from backend.routes.shelters import (
    get_shelter_provenance,
    get_demo_shelter_inventory,
)
from backend.services.relocation_service import relocation_engine
from backend.services.routing_service import RoutingService


class ShelterRoutingTests(unittest.TestCase):
    def test_demo_shelter_audit_is_explicit(self):
        provenance = get_shelter_provenance()
        self.assertTrue(provenance["demo_inventory"]["count"] > 0)
        self.assertEqual(
            provenance["demo_inventory"]["status"],
            "DEMONSTRATION/SYNTHETIC",
        )
        self.assertFalse(
            provenance["demo_inventory"]["verified_shelter_status"]
        )
        demo = get_demo_shelter_inventory()
        self.assertEqual(demo["count"], len(relocation_engine.shelters))
        self.assertTrue(
            all(
                item["verification_status"] == "synthetic-demo"
                for item in demo["items"]
            )
        )

    def test_shelter_capacity_accounting_remains_correct(self):
        summary = relocation_engine.assess_capacity(
            [
                {
                    "location_id": "LOC-TEST",
                    "village_name": "Test",
                    "region": "Test",
                    "latitude": 30.55,
                    "longitude": 79.55,
                    "population": 100,
                    "nearest_shelter_id": "SH-UK-001",
                    "risk_level": "Critical",
                }
            ]
        )
        self.assertEqual(summary["total_population"], 100)
        self.assertEqual(summary["total_evacuation_demand"], 60)
        self.assertGreaterEqual(summary["total_capacity"], 0)

    def test_routing_api_valid_invalid_and_unavailable(self):
        client = TestClient(app)
        valid = client.post(
            "/api/routing/route",
            json={
                "origin_latitude": 30.55,
                "origin_longitude": 79.55,
                "destination_latitude": 30.63,
                "destination_longitude": 78.99,
            },
        )
        self.assertIn(valid.status_code, (200,))

        invalid = client.post(
            "/api/routing/route",
            json={
                "origin_latitude": 91,
                "origin_longitude": 79,
                "destination_latitude": 30,
                "destination_longitude": 78,
            },
        )
        self.assertEqual(invalid.status_code, 422)

        status = client.get("/api/routing/status")
        self.assertEqual(status.status_code, 200)
        self.assertFalse(status.json()["hazard_aware_routing"])

    @patch(
        "backend.services.routing_service.requests.get",
        side_effect=requests.Timeout("mock timeout"),
    )
    def test_routing_service_returns_graceful_external_failure(self, mocked_get):
        service = RoutingService()
        result = service.get_route(
            30.55,
            79.55,
            30.63,
            78.99,
            use_cache=False,
        )
        self.assertEqual(result["status"], "unavailable")
        self.assertIsNone(result["distance_km"])
        self.assertIsNone(result["geometry"])

    def test_route_request_hazard_intersection_is_reported(self):
        service = RoutingService()
        result = service.get_route(
            30.55,
            79.55,
            30.63,
            78.99,
            hazard_geometry={
                "type": "Polygon",
                "coordinates": [[[79.54, 30.54], [79.56, 30.54],
                                 [79.56, 30.56], [79.54, 30.56],
                                 [79.54, 30.54]]],
            },
        )
        if result["status"] == "available":
            self.assertIn(
                "not automatically excluded",
                result["hazard_validation"]["note"],
            )
            self.assertIn(
                "hazard",
                " ".join(result["limitations"]).lower(),
            )

    def test_multi_route_validation_and_route_count(self):
        client = TestClient(app)
        response = client.post(
            "/api/routing/routes",
            json={
                "origin_latitude": 30.55,
                "origin_longitude": 79.55,
                "destinations": [
                    {
                        "shelter_id": "SH-UK-001",
                        "shelter_name": "Demo",
                        "latitude": 30.635,
                        "longitude": 78.992,
                    },
                    {
                        "shelter_id": "SH-UK-002",
                        "shelter_name": "Demo",
                        "latitude": 30.528,
                        "longitude": 79.072,
                    },
                ],
            },
        )
        self.assertIn(response.status_code, (200, 502))
        if response.status_code == 200:
            self.assertEqual(response.json()["route_count"], 2)

    def test_potential_shelter_endpoint_bbox_validation(self):
        client = TestClient(app)
        invalid = client.get(
            "/api/shelters/potential",
            params={
                "west": 80,
                "south": 10,
                "east": 79,
                "north": 11,
            },
        )
        self.assertEqual(invalid.status_code, 422)

        missing = client.get("/api/shelters/potential")
        self.assertEqual(missing.status_code, 422)


if __name__ == "__main__":
    unittest.main()
