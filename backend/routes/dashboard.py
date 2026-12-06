"""
Dashboard Statistics & Summary Router
"""

import os
import json
from fastapi import APIRouter
from ..models.schemas import DashboardSummary
from ..services.risk_service import risk_engine
from ..services.relocation_service import relocation_engine
from .alerts import get_recent_alerts

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])

DATA_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "settlements_demo.json"))

@router.get("", response_model=DashboardSummary)
def get_dashboard_summary():
    settlements = []
    if os.path.exists(DATA_PATH):
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            settlements = json.load(f)

    total_locations = len(settlements)
    risk_distribution = {"Low": 0, "Moderate": 0, "High": 0, "Critical": 0}
    pop_exposure = {"Low": 0, "Moderate": 0, "High": 0, "Critical": 0}
    
    crit_pop = 0
    high_pop = 0
    total_pop = 0
    evaluated_locs = []

    for loc in settlements:
        score = risk_engine.calculate_risk_score(loc)
        tier, _ = risk_engine.get_risk_tier(score)
        pop = int(loc.get("population", 0))
        total_pop += pop
        
        risk_distribution[tier] = risk_distribution.get(tier, 0) + 1
        pop_exposure[tier] = pop_exposure.get(tier, 0) + pop

        if tier == "Critical":
            crit_pop += pop
        elif tier == "High":
            high_pop += pop

        loc_copy = dict(loc)
        loc_copy["risk_score"] = score
        loc_copy["risk_level"] = tier
        evaluated_locs.append(loc_copy)

    shelter_assessment = relocation_engine.assess_capacity(evaluated_locs)

    alerts = get_recent_alerts()

    return DashboardSummary(
        total_locations=total_locations,
        critical_zones=risk_distribution["Critical"],
        high_risk_locations=risk_distribution["High"],
        moderate_risk_locations=risk_distribution["Moderate"],
        low_risk_locations=risk_distribution["Low"],
        population_at_critical_risk=crit_pop,
        population_at_high_risk=high_pop,
        total_vulnerable_population=total_pop,
        risk_distribution=risk_distribution,
        population_exposure_by_tier=pop_exposure,
        shelter_carrying_capacity_health=shelter_assessment,
        recent_alerts=alerts[:8],
        model_metadata=risk_engine.meta,
        dataset_notice="DEMO DATA: Synthetic hydrological, geomorphic & demographic survey covering vulnerable Indian river basins (Alaknanda, Mandakini, Brahmaputra, Wayanad)."
    )
