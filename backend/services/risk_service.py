"""Rule-based multi-hazard risk scoring and response guidance."""

import math
from typing import Optional

class RiskEngine:
    _instance = None

    def __init__(self):
        self.meta = {
            "model_name": "Rule-based weighted multi-hazard risk engine",
            "scoring_method": "weighted_heuristic",
            "description": (
                "Active risk scores use normalized, weighted hazard rules. "
                "The trained Random Forest artifacts are not used for inference."
            ),
            "metrics": {},
            "feature_importances": {},
            "score_tiers": {
                "Low": [0, 25],
                "Moderate": [26, 50],
                "High": [51, 75],
                "Critical": [76, 100]
            },
            "features": [
                "rainfall",
                "river_level",
                "distance_to_river",
                "slope",
                "soil_saturation_index",
                "historical_flood_count",
                "historical_landslide_count"
            ]
        }

    @staticmethod
    def _clamp(value):
        return max(0.0, min(100.0, float(value)))

    @staticmethod
    def _number(data, key):
        value = data.get(key)
        if value is None:
            return None
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        return number if math.isfinite(number) else None

    @staticmethod
    def _weighted_score(components) -> Optional[float]:
        available = [
            (score, weight)
            for score, weight in components
            if score is not None
        ]

        if not available:
            return None

        total_weight = sum(weight for _, weight in available)

        return round(
            sum(score * weight for score, weight in available)
            / total_weight,
            1
        )

    def calculate_hazard_scores(self, loc_data: dict) -> dict:
        rainfall = self._number(loc_data, "rainfall")
        river_level = self._number(loc_data, "river_level")
        distance = self._number(loc_data, "distance_to_river")
        slope = self._number(loc_data, "slope")
        soil = self._number(loc_data, "soil_saturation_index")
        floods = self._number(loc_data, "historical_flood_count")
        landslides = self._number(loc_data, "historical_landslide_count")

        # Rainfall intensity score
        rain_score = (
            self._clamp(rainfall / 200 * 100)
            if rainfall is not None else None
        )

        # River level score using existing project thresholds
        river_score = (
            self._clamp((river_level - 2) / 4 * 100)
            if river_level is not None else None
        )

        # Proximity to river
        if distance is None:
            distance_score = None
        elif distance <= 0.25:
            distance_score = 100
        elif distance <= 0.6:
            distance_score = 70
        elif distance <= 1.5:
            distance_score = 35
        elif distance <= 3:
            distance_score = 10
        else:
            distance_score = 0

        # Historical flood recurrence
        flood_history_score = (
            self._clamp(floods / 8 * 100)
            if floods is not None else None
        )

        # Slope susceptibility
        slope_score = (
            self._clamp(slope / 45 * 100)
            if slope is not None else None
        )

        # Soil saturation
        soil_score = (
            self._clamp(soil * 100)
            if soil is not None else None
        )

        # Historical landslide recurrence
        landslide_history_score = (
            self._clamp(landslides / 8 * 100)
            if landslides is not None else None
        )

        # Flood risk
        flood_score = self._weighted_score([
            (rain_score, 0.40),
            (river_score, 0.25),
            (distance_score, 0.20),
            (flood_history_score, 0.10),
            (soil_score, 0.05)
        ])

        # Landslide risk
        landslide_score = self._weighted_score([
            (rain_score, 0.35),
            (slope_score, 0.30),
            (soil_score, 0.20),
            (landslide_history_score, 0.15)
        ])

        # Overall risk
        overall_score = self._weighted_score([
            (flood_score, 0.65),
            (landslide_score, 0.35)
        ])
        return {
            "flood": flood_score,
            "landslide": landslide_score,
            "heavy_rainfall": round(rain_score, 1) if rain_score is not None else None,
            "overall": overall_score
        }

    def calculate_risk_score(self, loc_data: dict) -> Optional[float]:
        """
        Calculates dynamic overall risk from available
        environmental and historical indicators.
        """
        return self.calculate_hazard_scores(loc_data)["overall"]

    @staticmethod
    def get_risk_tier(score: Optional[float]):
        if score is None:
            return "Unknown", "#64748b"
        if score <= 25.0:
            return "Low", "#22c55e"
        elif score <= 50.0:
            return "Moderate", "#eab308"
        elif score <= 75.0:
            return "High", "#f97316"
        else:
            return "Critical", "#ef4444"

    def get_main_risk_factors(self, loc_data: dict) -> list:
        """
        Determines localized risk drivers for explainability.
        """
        factors = []
        rainfall = self._number(loc_data, "rainfall")
        river_level = self._number(loc_data, "river_level")
        slope = self._number(loc_data, "slope")
        distance = self._number(loc_data, "distance_to_river")
        hf = self._number(loc_data, "historical_flood_count")
        hl = self._number(loc_data, "historical_landslide_count")
        sat = self._number(loc_data, "soil_saturation_index")

        # Rainfall impact
        if rainfall is not None and rainfall > 220:
            factors.append({
                "factor_name": "Extreme Precipitation",
                "impact_level": "High Impact",
                "value_display": f"{rainfall:.1f} mm / 24h",
                "description": "Monsoon downpour exceeds 200mm threshold, rapidly saturating catchment."
            })
        elif rainfall is not None and rainfall > 140:
            factors.append({
                "factor_name": "Heavy Rainfall",
                "impact_level": "Medium Impact",
                "value_display": f"{rainfall:.1f} mm / 24h",
                "description": "Sustained rainfall increasing hydrological runoff."
            })

        # River level impact
        if river_level is not None and river_level >= 6.0:
            factors.append({
                "factor_name": "River Gauge Surge",
                "impact_level": "High Impact",
                "value_display": f"{river_level:.1f} m gauge height",
                "description": "River channel at or surpassing extreme high-flood mark (HFL)."
            })
        elif river_level is not None and river_level >= 4.5:
            factors.append({
                "factor_name": "Elevated River Stage",
                "impact_level": "Medium Impact",
                "value_display": f"{river_level:.1f} m gauge height",
                "description": "Rising stage approaching warning mark."
            })

        # Distance to river bank
        if distance is not None and distance <= 0.25:
            factors.append({
                "factor_name": "Riparian Proximity",
                "impact_level": "High Impact",
                "value_display": f"{distance * 1000:.0f} m from river channel",
                "description": "Settlement situated directly within immediate active floodway inundation zone."
            })
        elif distance is not None and distance <= 0.6:
            factors.append({
                "factor_name": "Proximity to Riverbank",
                "impact_level": "Medium Impact",
                "value_display": f"{distance * 1000:.0f} m from river channel",
                "description": "Within secondary floodplain buffer zone."
            })

        # Slope & Geomorphology
        if slope is not None and slope >= 35.0:
            factors.append({
                "factor_name": "Steep Slope Gradient",
                "impact_level": "High Impact",
                "value_display": f"{slope:.1f}° slope angle",
                "description": "Critical slope inclination susceptible to debris flow and mass wasting."
            })
        elif slope is not None and slope >= 25.0:
            factors.append({
                "factor_name": "Moderate Hillside Incline",
                "impact_level": "Medium Impact",
                "value_display": f"{slope:.1f}° slope angle",
                "description": "Elevated runoff velocity and surface erosion propensity."
            })

        # Historical Events
        if hf is not None and hl is not None and hf + hl >= 8:
            factors.append({
                "factor_name": "Historical Disaster Recurrence",
                "impact_level": "High Impact",
                "value_display": f"{hf} Floods / {hl} Landslides on record",
                "description": "Chronic disaster hotspot with documented geomorphic vulnerability."
            })
        elif hf is not None and hl is not None and hf + hl >= 4:
            factors.append({
                "factor_name": "Past Event History",
                "impact_level": "Medium Impact",
                "value_display": f"{hf} Floods / {hl} Landslides",
                "description": "Documented prior hazard incidents."
            })

        # Soil Saturation
        if sat is not None and sat >= 0.90:
            factors.append({
                "factor_name": "Critical Soil Saturation",
                "impact_level": "High Impact",
                "value_display": f"{sat * 100:.0f}% saturation index",
                "description": "Pore-water pressure critical; near total loss of shear strength in subsoil."
            })

        if not factors and all(
            value is not None
            for value in (rainfall, river_level, slope, distance, sat)
        ):
            factors.append({
                "factor_name": "Normal Environmental Baseline",
                "impact_level": "Low Impact",
                "value_display": "Stable Metrics",
                "description": "Current hydrological and geomorphic indicators within baseline capacity."
            })
        elif not factors:
            factors.append({
                "factor_name": "Insufficient Observation Data",
                "impact_level": "Unknown",
                "value_display": "Unavailable measurements",
                "description": (
                    "Risk drivers cannot be fully assessed because required "
                    "environmental measurements are missing."
                )
            })

        return factors

    def get_recommended_actions(self, risk_level: str, loc_data: dict) -> list:
        actions = []
        road = loc_data.get("road_access") or ""

        if risk_level == "Unknown":
            actions.append(
                "ASSESSMENT REQUIRED: Obtain missing environmental measurements before making evacuation decisions."
            )
        elif risk_level == "Critical":
            actions.append("IMMEDIATE ACTION: Activate Stage-4 Evacuation Protocol for high-risk households.")
            actions.append("Deploy NDRF / SDRF water rescue teams to designated riverbank coordinates.")
            actions.append("Open and provision nearest emergency relief center immediately.")
            if "Cut-off" in road or "Poor" in road:
                actions.append("ALERT: Road access is at cut-off risk — ready emergency air-evacuation / boat routes.")
            actions.append("Establish 15-minute continuous hydrological telemetry monitoring.")
        elif risk_level == "High":
            actions.append("HIGH PRIORITY: Issue Yellow Alert to village panchayat and emergency response wardens.")
            actions.append("Inspect and clear key evacuation escape routes and culvert chokepoints.")
            actions.append("Verify shelter space, medical readiness, and dry rations at assigned shelter.")
            actions.append("Pre-register vulnerable populations (elderly, infants, hospital patients).")
        elif risk_level == "Moderate":
            actions.append("MONITOR: Maintain regular 3-hour meteorological and river level checks.")
            actions.append("Brief local volunteers and test siren / community broadcast sirens.")
            actions.append("Review stock levels at regional medical centers.")
        else:
            actions.append("ROUTINE: Normal seasonal monitoring and standard community disaster preparedness.")
            actions.append("Periodic maintenance of drainage channels and culverts.")

        return actions

# Singleton instance
risk_engine = RiskEngine()
