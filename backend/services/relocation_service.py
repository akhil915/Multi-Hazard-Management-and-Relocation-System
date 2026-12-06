"""
Relocation Priority and Carrying Capacity Calculation Engine
Implements decision-support rules for SIH26191
"""

import os
import json
import math
from typing import List, Dict, Any, Optional, Tuple

DEMAND_RATE_BY_TIER = {
    "Critical": 0.60,
    "High": 0.30,
    "Moderate": 0.10,
    "Low": 0.02,
}
MAX_SHELTER_ASSIGNMENT_DISTANCE_KM = 50.0


class RelocationEngine:
    _instance = None

    def __init__(self):
        self.base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        self.shelters_path = os.path.join(self.base_dir, "backend", "data", "shelters_demo.json")
        self.shelters = self._load_shelters()

    def _load_shelters(self) -> List[Dict[str, Any]]:
        if os.path.exists(self.shelters_path):
            with open(self.shelters_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return []

    def get_shelter_by_id(self, shelter_id: Optional[str]) -> Optional[Dict[str, Any]]:
        for s in self.shelters:
            if s.get("shelter_id") == shelter_id:
                return s
        return None

    @staticmethod
    def _number(value) -> Optional[float]:
        if value is None:
            return None
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        return number if math.isfinite(number) else None

    @staticmethod
    def _distance_km(latitude: float, longitude: float, shelter: dict) -> Optional[float]:
        shelter_lat = RelocationEngine._number(shelter.get("latitude"))
        shelter_lon = RelocationEngine._number(shelter.get("longitude"))
        if shelter_lat is None or shelter_lon is None:
            return None

        lat1 = math.radians(latitude)
        lat2 = math.radians(shelter_lat)
        delta_lat = lat2 - lat1
        delta_lon = math.radians(shelter_lon - longitude)
        haversine = (
            math.sin(delta_lat / 2) ** 2
            + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
        )
        return 6371 * 2 * math.asin(math.sqrt(min(1.0, haversine)))

    def get_location_shelter_assignment(self, loc_data: dict) -> dict:
        shelter_id = loc_data.get("nearest_shelter_id")
        shelter = self.get_shelter_by_id(shelter_id)
        if shelter is None:
            note = loc_data.get("shelter_assignment_note")
            if shelter_id:
                note = f"Invalid shelter reference '{shelter_id}'; reassignment is required."
            return {
                "nearest_shelter_id": None,
                "shelter_assignment_status": "Unassigned",
                "shelter_assignment_note": note or "No verified shelter is assigned.",
                "shelter_assignment_distance_km": None,
            }

        latitude = self._number(loc_data.get("latitude"))
        longitude = self._number(loc_data.get("longitude"))
        distance = (
            self._distance_km(latitude, longitude, shelter)
            if latitude is not None and longitude is not None
            else None
        )
        if distance is None:
            note = "Shelter proximity cannot be verified from the available coordinates."
        elif distance > MAX_SHELTER_ASSIGNMENT_DISTANCE_KM:
            note = (
                f"Referenced shelter is {distance:.1f} km away, beyond the "
                f"{MAX_SHELTER_ASSIGNMENT_DISTANCE_KM:.0f} km assignment limit."
            )
        else:
            note = loc_data.get("shelter_assignment_note")
            if not note:
                note = (
                    "Straight-line proximity only; route safety and current "
                    "accessibility have not been verified."
                )

        if distance is None or distance > MAX_SHELTER_ASSIGNMENT_DISTANCE_KM:
            return {
                "nearest_shelter_id": None,
                "shelter_assignment_status": "Unassigned",
                "shelter_assignment_note": note,
                "shelter_assignment_distance_km": distance,
            }

        return {
            "nearest_shelter_id": shelter_id,
            "shelter_assignment_status": "Assigned",
            "shelter_assignment_note": note,
            "shelter_assignment_distance_km": round(distance, 1),
        }

    @staticmethod
    def _evacuation_demand(loc_data: dict) -> int:
        tier = loc_data.get("risk_level")
        if tier not in DEMAND_RATE_BY_TIER:
            risk_score = RelocationEngine._number(loc_data.get("risk_score"))
            if risk_score is None:
                raise ValueError(
                    f"Risk tier or score is required to calculate relocation demand "
                    f"for '{loc_data.get('location_id', 'unknown')}'."
                )
            from .risk_service import risk_engine
            tier, _ = risk_engine.get_risk_tier(risk_score)
        if tier not in DEMAND_RATE_BY_TIER:
            raise ValueError(
                f"Unsupported risk tier '{tier}' for "
                f"'{loc_data.get('location_id', 'unknown')}'."
            )
        return int(max(0, int(loc_data.get("population", 0))) * DEMAND_RATE_BY_TIER[tier])

    def calculate_relocation_priority(self, loc_data: dict, risk_score: Optional[float], risk_level: str) -> Tuple[int, str, List[str]]:
        """
        Calculates relocation priority (1=Immediate, 2=High, 3=Monitor) and reasons.
        """
        reasons = []
        pop = int(loc_data.get("population", 0))
        road = loc_data.get("road_access", "Good")
        dist = self._number(loc_data.get("distance_to_river"))
        sat = self._number(loc_data.get("soil_saturation_index"))
        slope = self._number(loc_data.get("slope"))
        hosp = self._number(loc_data.get("hospital_distance"))

        assignment = self.get_location_shelter_assignment(loc_data)
        shelter_id = assignment["nearest_shelter_id"]
        shelter = self.get_shelter_by_id(shelter_id)
        shelter_available = 0
        if shelter:
            shelter_available = shelter.get("capacity", 0) - shelter.get("current_occupancy", 0)
        else:
            reasons.append(assignment["shelter_assignment_note"])

        if risk_score is None:
            return (
                2,
                "Priority 2 — Assessment Required",
                [
                    "Insufficient environmental data; risk cannot be safely classified.",
                    *reasons,
                ]
            )

        # Priority 1: Immediate Attention
        is_p1 = False
        if risk_score >= 70.0:
            is_p1 = True
            reasons.append("Critical hazard risk index calculated by the active risk engine (Score >= 70).")
        elif risk_score >= 55.0 and (
            "Cut-off" in road
            or (sat is not None and sat >= 0.90)
            or (dist is not None and dist <= 0.20)
        ):
            is_p1 = True
            reasons.append("High multi-hazard risk combined with compounding cut-off vulnerability.")

        if is_p1:
            if "Cut-off" in road:
                reasons.append(f"Road access classified as '{road}', severe risk of complete geographic isolation.")
            if pop >= 5000:
                reasons.append(f"High population exposure ({pop:,} residents in immediate danger zone).")
            if dist is not None and dist <= 0.25:
                reasons.append(f"Direct riparian exposure: Located just {dist*1000:.0f}m from active river channel.")
            if sat is not None and sat >= 0.90:
                reasons.append(f"Critical soil pore-water saturation ({sat*100:.0f}%), impending slope failure.")
            if shelter and shelter_available < (pop * 0.4):
                reasons.append(f"Assigned shelter '{shelter.get('shelter_name')}' has deficit capacity ({shelter_available} spots vs estimated requirement).")

            return 1, "Priority 1 — Immediate Attention", reasons

        # Priority 2: High Attention
        is_p2 = False
        if risk_score >= 45.0:
            is_p2 = True
            reasons.append("Elevated risk trajectory under current weather conditions.")
        elif pop >= 6000 and risk_score >= 35.0:
            is_p2 = True
            reasons.append(f"Significant population density ({pop:,} residents) requiring proactive staging.")

        if is_p2:
            if hosp is not None and hosp >= 15.0:
                reasons.append(f"Remote medical access: Nearest hospital is {hosp:.1f} km away.")
            if "Poor" in road or "Moderate" in road:
                reasons.append(f"Constrained logistics infrastructure ('{road}' road conditions).")
            if slope is not None and slope >= 30.0:
                reasons.append(f"Steep terrain slope ({slope:.1f}°) increases erosion & flash flood velocity.")
            if shelter:
                reasons.append(f"Assigned to safe shelter '{shelter.get('shelter_name')}'; transit readiness needed.")

            return 2, "Priority 2 — High Attention", reasons

        # Priority 3: Monitor
        reasons.append("Hazard risk index currently within manageable threshold.")
        reasons.append("Infrastructure and access corridors remain operational.")
        reasons.append("Continue periodic sensor telemetry and community advisories.")
        return 3, "Priority 3 — Monitor", reasons

    def assess_capacity(self, locations_with_scores: List[dict]) -> dict:
        shelter_totals = {
            shelter["shelter_id"]: {
                "assigned_population": 0,
                "evacuation_demand": 0,
                "assigned_villages": [],
                "assigned_location_count": 0,
            }
            for shelter in self.shelters
        }
        unassigned_settlements = []
        total_population = 0
        total_evacuation_demand = 0

        for loc in locations_with_scores:
            population = max(0, int(loc.get("population", 0)))
            demand = self._evacuation_demand(loc)
            total_population += population
            total_evacuation_demand += demand

            assignment = self.get_location_shelter_assignment(loc)
            shelter_id = assignment["nearest_shelter_id"]
            if shelter_id is None:
                unassigned_settlements.append({
                    "location_id": loc.get("location_id", "unknown"),
                    "village_name": loc.get("village_name", "Unknown settlement"),
                    "region": loc.get("region", "Unknown region"),
                    "population": population,
                    "evacuation_demand": demand,
                    "shelter_assignment_note": assignment["shelter_assignment_note"],
                })
                continue

            totals = shelter_totals[shelter_id]
            totals["assigned_population"] += population
            totals["evacuation_demand"] += demand
            totals["assigned_villages"].append(loc.get("location_id", "unknown"))
            totals["assigned_location_count"] += 1

        results = []
        for shelter in self.shelters:
            shelter_id = shelter["shelter_id"]
            totals = shelter_totals[shelter_id]
            capacity = int(shelter.get("capacity", 0))
            current_occupancy = int(shelter.get("current_occupancy", 0))
            required_capacity = current_occupancy + totals["evacuation_demand"]
            available_capacity = capacity - required_capacity
            occupancy_rate = (
                required_capacity / capacity * 100.0
                if capacity > 0 else 100.0
            )

            if available_capacity < 0:
                status, status_color = "Overloaded", "#ef4444"
            elif occupancy_rate >= 85.0:
                status, status_color = "Near Capacity", "#f97316"
            else:
                status, status_color = "Suitable", "#22c55e"

            results.append({
                "shelter_id": shelter_id,
                "shelter_name": shelter.get("shelter_name"),
                "region": shelter.get("region"),
                "latitude": shelter.get("latitude"),
                "longitude": shelter.get("longitude"),
                "capacity": capacity,
                "current_occupancy": current_occupancy,
                "assigned_population": totals["assigned_population"],
                "assigned_location_count": totals["assigned_location_count"],
                "evacuation_demand": totals["evacuation_demand"],
                "required_capacity": required_capacity,
                "available_capacity": available_capacity,
                "occupancy_rate_pct": round(occupancy_rate, 1),
                "status": status,
                "status_color": status_color,
                "facilities": shelter.get("facilities", []),
                "road_status": shelter.get("road_status", "Accessible"),
                "assigned_villages": totals["assigned_villages"],
            })

        assigned_population = total_population - sum(
            item["population"] for item in unassigned_settlements
        )
        assigned_evacuation_demand = sum(
            totals["evacuation_demand"] for totals in shelter_totals.values()
        )
        total_capacity = sum(int(shelter.get("capacity", 0)) for shelter in self.shelters)
        current_occupancy = sum(
            int(shelter.get("current_occupancy", 0)) for shelter in self.shelters
        )
        unassigned_population = sum(
            item["population"] for item in unassigned_settlements
        )
        unassigned_demand = sum(
            item["evacuation_demand"] for item in unassigned_settlements
        )
        total_projected_load = current_occupancy + total_evacuation_demand

        return {
            "shelters": results,
            "total_shelters": len(results),
            "total_capacity": total_capacity,
            "current_occupancy": current_occupancy,
            "total_demand": total_projected_load,
            "assigned_demand": current_occupancy + assigned_evacuation_demand,
            "total_evacuation_demand": total_evacuation_demand,
            "assigned_evacuation_demand": assigned_evacuation_demand,
            "unassigned_demand": unassigned_demand,
            "total_population": total_population,
            "assigned_population": assigned_population,
            "unassigned_population": unassigned_population,
            "total_locations": len(locations_with_scores),
            "unassigned_location_count": len(unassigned_settlements),
            "net_surplus_deficit": total_capacity - total_projected_load,
            "overloaded_count": sum(
                1 for shelter in results if shelter["status"] == "Overloaded"
            ),
            "suitable_count": sum(
                1 for shelter in results if shelter["status"] == "Suitable"
            ),
            "unassigned_settlements": unassigned_settlements,
        }

    def assess_all_shelters(self, locations_with_scores: List[dict]) -> List[dict]:
        return self.assess_capacity(locations_with_scores)["shelters"]

relocation_engine = RelocationEngine()
