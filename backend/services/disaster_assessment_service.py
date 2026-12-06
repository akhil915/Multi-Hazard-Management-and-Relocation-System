import json
import math
import os
import uuid
from copy import deepcopy
from datetime import datetime, timezone
from typing import Dict, List, Optional

from .risk_service import risk_engine


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SETTLEMENTS_PATH = os.path.join(ROOT, "backend", "data", "settlements_demo.json")
SHELTERS_PATH = os.path.join(ROOT, "backend", "data", "shelters_demo.json")


class DisasterAssessmentEngine:
    def __init__(self):
        self._scenarios: Dict[str, dict] = {}
        self.settlements = self._load_json(SETTLEMENTS_PATH)
        self.shelters = self._load_json(SHELTERS_PATH)

    @staticmethod
    def _load_json(path):
        if not os.path.isfile(path):
            return []
        with open(path, "r", encoding="utf-8") as source:
            return json.load(source)

    @staticmethod
    def _haversine_km(lat1, lon1, lat2, lon2):
        lat1 = math.radians(float(lat1))
        lon1 = math.radians(float(lon1))
        lat2 = math.radians(float(lat2))
        lon2 = math.radians(float(lon2))
        delta_lat = lat2 - lat1
        delta_lon = lon2 - lon1
        haversine = (
            math.sin(delta_lat / 2) ** 2
            + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
        )
        return 6371.0 * 2 * math.asin(min(1.0, math.sqrt(haversine)))

    def _affected_settlements(self, scenario):
        disaster_type = scenario["disaster_type"].lower()
        affected = []
        for settlement in self.settlements:
            distance = self._haversine_km(
                scenario["latitude"],
                scenario["longitude"],
                settlement["latitude"],
                settlement["longitude"],
            )
            hazard_text = str(settlement.get("hazard_type", "")).lower()
            type_match = (
                disaster_type in hazard_text
                or (disaster_type == "flood" and "flood" in hazard_text)
                or (disaster_type == "landslide" and "landslide" in hazard_text)
                or (disaster_type == "extreme_rainfall" and (
                    "flood" in hazard_text or "rain" in hazard_text
                ))
                or disaster_type in ("earthquake", "cyclone", "glof", "heat")
            )
            if distance <= scenario["radius_km"] and type_match:
                affected.append((settlement, distance))
        return affected

    def _priority(self, population, demand, distance, shelter_count):
        if population is None:
            return "ASSESSMENT_REQUIRED", 4
        if demand >= 1500 or distance <= 15:
            return "Immediate", 1
        if demand >= 700 or shelter_count == 0:
            return "High", 2
        if demand > 0:
            return "Moderate", 3
        return "Monitor", 4

    def create_scenario(self, request):
        scenario = request.model_dump() if hasattr(request, "model_dump") else dict(request)
        scenario.setdefault("name", f"{scenario['disaster_type']} demonstration scenario")
        scenario["data_status"] = "DEMONSTRATION/SYNTHETIC"
        scenario["dataset_notice"] = (
            "Synthetic 45-settlement and 12-shelter demo dataset. "
            "Not real Indian disaster data."
        )
        scenario["created_at"] = datetime.now(timezone.utc).isoformat()
        scenario_id = str(uuid.uuid4())
        result = self.assess_scenario(scenario)
        result["scenario_id"] = scenario_id
        self._scenarios[scenario_id] = deepcopy(result)
        return result

    def assess_scenario(self, scenario):
        affected = self._affected_settlements(scenario)
        evac_percentage = float(scenario["evacuation_percentage"])
        severity = float(scenario["severity"])

        settlements = []
        known_population = 0
        evacuation_demand = 0

        for settlement, distance in affected:
            population = settlement.get("population")
            demand = (
                int(round(int(population) * evac_percentage * severity))
                if population is not None
                else None
            )
            priority_label, priority_rank = self._priority(
                population,
                demand or 0,
                distance,
                0,
            )
            if population is not None:
                known_population += int(population)
            if demand is not None:
                evacuation_demand += demand
            settlements.append({
                "location_id": settlement["location_id"],
                "settlement_name": settlement["village_name"],
                "region": settlement["region"],
                "latitude": settlement["latitude"],
                "longitude": settlement["longitude"],
                "distance_from_scenario_center_km": round(distance, 2),
                "known_population": population,
                "estimated_exposed_population": (
                    int(round(int(population) * min(1.0, severity)))
                    if population is not None else None
                ),
                "evacuation_percentage": evac_percentage,
                "estimated_evacuation_demand": demand,
                "remaining_population": (
                    int(population) - demand if population is not None and demand is not None else None
                ),
                "priority": priority_label,
                "priority_rank": priority_rank,
                "data_confidence": "demonstration-synthetic",
                "hazard_status": "scenario-assumption",
            })

        allocations = self.allocate_shelters(scenario, settlements)
        recommendations = self._recommendations(
            scenario, settlements, allocations
        )
        return {
            "name": scenario["name"],
            "disaster_type": scenario["disaster_type"],
            "affected_area": {
                "type": "Circle",
                "center": {
                    "latitude": scenario["latitude"],
                    "longitude": scenario["longitude"],
                },
                "radius_km": scenario["radius_km"],
            },
            "severity": severity,
            "evacuation_percentage": evac_percentage,
            "affected_settlements": settlements,
            "affected_settlement_count": len(settlements),
            "known_population": known_population,
            "estimated_evacuation_demand": evacuation_demand,
            "allocation": allocations,
            "recommendations": recommendations,
            "data_status": scenario["data_status"],
            "dataset_notice": scenario["dataset_notice"],
            "created_at": scenario["created_at"],
            "limitations": [
                "Synthetic population and shelter values.",
                "Straight-line distance is used; no verified road-network route exists.",
                "Settlement inclusion is a configurable demonstration scenario.",
                "No comprehensive real hazard, vulnerability, or risk score is claimed.",
            ],
        }

    def allocate_shelters(self, scenario, settlements):
        availability_factor = float(scenario["shelter_availability"])
        capacity_multiplier = float(scenario["shelter_capacity_multiplier"])
        shelter_state = {}

        for shelter in self.shelters:
            capacity = int(round(int(shelter["capacity"]) * capacity_multiplier))
            occupancy = int(shelter["current_occupancy"])
            available = max(0, capacity - occupancy)
            is_available = availability_factor >= 0.5
            if availability_factor < 0.9 and shelter["shelter_id"] in (
                "SH-AS-001",
                "SH-SK-001",
            ):
                is_available = False
            shelter_state[shelter["shelter_id"]] = {
                "shelter": shelter,
                "capacity": capacity,
                "current_occupancy": occupancy,
                "remaining_capacity": available,
                "assigned_evacuees": 0,
                "assigned_settlements": [],
                "is_available": is_available,
            }

        assignments = []
        unassigned = []

        ordered_settlements = sorted(
            settlements,
            key=lambda item: (
                item["priority_rank"],
                -int(item["estimated_evacuation_demand"] or 0),
            ),
        )
        for settlement in ordered_settlements:
            demand = int(settlement["estimated_evacuation_demand"] or 0)
            remaining_demand = demand
            settlement_allocations = []

            candidates = []
            for shelter_id, state in shelter_state.items():
                shelter = state["shelter"]
                if not state["is_available"]:
                    continue
                distance = self._haversine_km(
                    settlement["latitude"],
                    settlement["longitude"],
                    shelter["latitude"],
                    shelter["longitude"],
                )
                if state["remaining_capacity"] <= 0:
                    continue
                road_status = str(shelter.get("road_status", "Unknown")).lower()
                accessibility_score = 0 if "difficult" in road_status else (
                    10 if "watch" in road_status else 20
                )
                hazard_exposure = (
                    "potential-scenario-overlap"
                    if distance <= scenario["radius_km"]
                    else "unknown-or-outside-demo-radius"
                )
                suitability = (
                    "unsafe-or-unknown-under-scenario"
                    if hazard_exposure == "potential-scenario-overlap"
                    else "provisional-straight-line-suitable"
                )
                ranking_score = (
                    state["remaining_capacity"]
                    + accessibility_score
                    - distance
                )
                candidates.append({
                    "distance_km": distance,
                    "state": state,
                    "hazard_exposure": hazard_exposure,
                    "suitability": suitability,
                    "ranking_score": ranking_score,
                })

            candidates.sort(
                key=lambda candidate: (
                    candidate["suitability"] != "provisional-straight-line-suitable",
                    -candidate["ranking_score"],
                    candidate["distance_km"],
                )
            )

            alternatives = []
            for candidate in candidates:
                shelter = candidate["state"]["shelter"]
                alternatives.append({
                    "shelter_id": shelter["shelter_id"],
                    "shelter_name": shelter["shelter_name"],
                    "distance_km": round(candidate["distance_km"], 2),
                    "available_capacity": candidate["state"]["remaining_capacity"],
                    "route_type": "straight-line-provisional",
                    "suitability": candidate["suitability"],
                    "hazard_exposure": candidate["hazard_exposure"],
                })

            for candidate in candidates:
                if remaining_demand <= 0:
                    break
                state = candidate["state"]
                if state["remaining_capacity"] <= 0:
                    continue
                allocated = min(remaining_demand, state["remaining_capacity"])
                if allocated <= 0:
                    continue
                shelter = state["shelter"]
                state["remaining_capacity"] -= allocated
                state["assigned_evacuees"] += allocated
                state["assigned_settlements"].append(settlement["location_id"])
                remaining_demand -= allocated
                travel_time = (
                    round(candidate["distance_km"] / 40 * 60)
                    if candidate["distance_km"] <= 500
                    else None
                )
                settlement_allocations.append({
                    "shelter_id": shelter["shelter_id"],
                    "shelter_name": shelter["shelter_name"],
                    "allocated_evacuees": allocated,
                    "distance_km": round(candidate["distance_km"], 2),
                    "route_type": "straight-line-provisional",
                    "estimated_travel_time_minutes": travel_time,
                    "assignment_status": "provisionally-assigned",
                    "shelter_verification": "DEMONSTRATION/SYNTHETIC",
                    "suitability": candidate["suitability"],
                    "hazard_exposure": candidate["hazard_exposure"],
                    "limitations": [
                        "No road-network route.",
                        "Travel time assumes 40 km/h and is not verified.",
                        "Synthetic shelter safety and availability.",
                    ],
                })

            assignments.append({
                "origin_location_id": settlement["location_id"],
                "origin_name": settlement["settlement_name"],
                "required_evacuation_demand": demand,
                "allocated_evacuees": demand - remaining_demand,
                "unassigned_evacuees": remaining_demand,
                "destinations": settlement_allocations,
                "alternative_shelters": alternatives,
                "assignment_status": (
                    "fully-assigned" if remaining_demand == 0
                    else "partially-assigned" if settlement_allocations
                    else "unassigned"
                ),
            })
            if remaining_demand > 0:
                unassigned.append({
                    "location_id": settlement["location_id"],
                    "settlement_name": settlement["settlement_name"],
                    "unserved_evacuees": remaining_demand,
                })

        shelter_summaries = []
        overloaded = []
        for shelter_id, state in shelter_state.items():
            shelter = state["shelter"]
            overload = max(
                0,
                state["assigned_evacuees"] + state["current_occupancy"] - state["capacity"],
            )
            summary = {
                "shelter_id": shelter_id,
                "shelter_name": shelter["shelter_name"],
                "capacity": state["capacity"],
                "current_occupancy": state["current_occupancy"],
                "assigned_evacuees": state["assigned_evacuees"],
                "projected_occupancy": state["current_occupancy"] + state["assigned_evacuees"],
                "remaining_capacity": state["remaining_capacity"],
                "overload": overload,
                "assigned_settlements": state["assigned_settlements"],
                "verification_status": "DEMONSTRATION/SYNTHETIC",
                "availability_status": (
                    "unavailable"
                    if (availability_factor < 0.5
                        or shelter_id in ("SH-AS-001", "SH-SK-001") and availability_factor < 0.9)
                    else "available-in-demo"
                ),
            }
            shelter_summaries.append(summary)
            if overload > 0:
                overloaded.append(summary)

        total_unserved = sum(row["unserved_evacuees"] for row in unassigned)
        additional_capacity = max(
            total_unserved,
            sum(row["overload"] for row in overloaded),
        )
        return {
            "assignments": assignments,
            "unassigned": unassigned,
            "unassigned_evacuees": total_unserved,
            "shelters": shelter_summaries,
            "overloaded_shelters": overloaded,
            "additional_shelter_capacity_required": additional_capacity,
            "confirmed_allocation": True,
            "data_status": "DEMONSTRATION/SYNTHETIC",
            "limitations": [
                "Assignments are synthetic and must not be used for real evacuation.",
                "Route and shelter safety are unverified.",
            ],
        }

    def _recommendations(self, scenario, settlements, allocations):
        recommendations = []
        if allocations["unassigned_evacuees"] > 0:
            recommendations.append({
                "category": "SHELTER_CAPACITY_SHORTAGE",
                "severity": "critical",
                "affected_locations": [
                    row["location_id"] for row in allocations["unassigned"]
                ],
                "supporting_metrics": {
                    "unserved_evacuees": allocations["unassigned_evacuees"],
                    "additional_capacity_required": allocations[
                        "additional_shelter_capacity_required"
                    ],
                },
                "explanation": (
                    "Evacuation demand exceeds the available synthetic shelter capacity "
                    "within the scenario's straight-line candidate selection."
                ),
            })
        for shelter in allocations["overloaded_shelters"]:
            recommendations.append({
                "category": "SHELTER_OVERLOAD",
                "severity": "critical",
                "affected_locations": shelter["assigned_settlements"] if "assigned_settlements" in shelter else [],
                "supporting_metrics": {
                    "shelter_id": shelter["shelter_id"],
                    "overload": shelter["overload"],
                },
                "explanation": (
                    f"Synthetic shelter {shelter['shelter_name']} exceeds projected capacity."
                ),
            })
        priority_settlements = [
            row["location_id"] for row in settlements
            if row["priority_rank"] == 1
        ]
        if priority_settlements:
            recommendations.append({
                "category": "PRIORITIZE_EVACUATION",
                "severity": "high",
                "affected_locations": priority_settlements,
                "supporting_metrics": {
                    "priority_count": len(priority_settlements),
                },
                "explanation": "High-demand or close-to-center settlements require priority staging.",
            })
        recommendations.append({
            "category": "VERIFY_ROUTE_AND_SHELTER_SAFETY",
            "severity": "high",
            "affected_locations": [
                row["location_id"] for row in settlements
            ],
            "supporting_metrics": {
                "route_type": "straight-line-provisional",
                "verified_shelter_count": 0,
            },
            "explanation": (
                "No road network or verified shelter inventory is used. "
                "Local authorities must verify routes and operational shelter safety."
            ),
        })
        return recommendations

    def get_scenario(self, scenario_id):
        return deepcopy(self._scenarios.get(scenario_id))

    def modify_scenario(self, scenario_id, modifications):
        existing = self._scenarios.get(scenario_id)
        if not existing:
            return None
        original_request = {
            "disaster_type": existing["disaster_type"],
            "name": existing["name"],
            "latitude": existing["affected_area"]["center"]["latitude"],
            "longitude": existing["affected_area"]["center"]["longitude"],
            "radius_km": existing["affected_area"]["radius_km"],
            "severity": existing["severity"],
            "evacuation_percentage": existing["evacuation_percentage"],
            "shelter_availability": modifications.get("shelter_availability", 1.0),
            "shelter_capacity_multiplier": modifications.get(
                "shelter_capacity_multiplier", 1.0
            ),
            "include_road_fallback": True,
            "data_status": existing["data_status"],
            "dataset_notice": existing["dataset_notice"],
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        for key in (
            "disaster_type",
            "name",
            "latitude",
            "longitude",
            "radius_km",
            "severity",
            "evacuation_percentage",
        ):
            if key in modifications:
                original_request[key] = modifications[key]
        result = self.assess_scenario(original_request)
        new_id = str(uuid.uuid4())
        result["scenario_id"] = new_id
        result["base_scenario_id"] = scenario_id
        self._scenarios[new_id] = deepcopy(result)
        return result


disaster_assessment_engine = DisasterAssessmentEngine()
