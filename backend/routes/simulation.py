"""What-if hazard scenario simulation router."""

import os
import json
from fastapi import APIRouter, HTTPException
from ..models.schemas import SimulationRequest, SimulationResponse, SimulationSummary
from ..services.risk_service import risk_engine
from ..services.relocation_service import relocation_engine

router = APIRouter(prefix="/api/simulate", tags=["What-If Simulation"])

DATA_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "settlements_demo.json"))

def load_settlements() -> list:
    if os.path.exists(DATA_PATH):
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

@router.post("", response_model=SimulationResponse)
def run_what_if_simulation(req: SimulationRequest):
    settlements = load_settlements()
    simulated_locations = []
    
    baseline_scores = []
    simulated_scores = []
    
    base_crit_count = 0
    sim_crit_count = 0
    base_high_count = 0
    sim_high_count = 0
    
    base_crit_pop = 0
    sim_crit_pop = 0

    for loc in settlements:
        # Check if single location filter applies
        if req.location_id and loc.get("location_id") != req.location_id and not req.apply_to_all:
            continue

        # Baseline calculation
        base_hazard_scores = risk_engine.calculate_hazard_scores(loc)
        base_score = base_hazard_scores["overall"]
        if base_score is None:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Insufficient environmental data to simulate location "
                    f"'{loc.get('location_id', 'unknown')}'."
                )
            )
        base_tier, _ = risk_engine.get_risk_tier(base_score)
        baseline_scores.append(base_score)
        if base_tier == "Critical":
            base_crit_count += 1
            base_crit_pop += loc.get("population", 0)
        elif base_tier == "High":
            base_high_count += 1

        # Apply perturbation
        sim_loc = dict(loc)
        orig_rf = float(loc.get("rainfall", 0))
        orig_rl = float(loc.get("river_level", 0))
        orig_sat = float(loc.get("soil_saturation_index", 0.5))

        new_rf = max(0.0, orig_rf * (1.0 + req.rainfall_delta_pct / 100.0))
        new_rl = max(0.5, orig_rl + req.river_level_delta_m)
        sat_boost = (req.rainfall_delta_pct / 100.0) * 0.10 if req.rainfall_delta_pct > 0 else (req.rainfall_delta_pct / 100.0) * 0.05
        new_sat = max(0.1, min(1.0, orig_sat + sat_boost))

        sim_loc["rainfall"] = round(new_rf, 1)
        sim_loc["river_level"] = round(new_rl, 1)
        sim_loc["soil_saturation_index"] = round(new_sat, 2)

        simulated_hazard_scores = risk_engine.calculate_hazard_scores(sim_loc)
        sim_score = simulated_hazard_scores["overall"]
        if sim_score is None:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Insufficient environmental data to simulate location "
                    f"'{loc.get('location_id', 'unknown')}'."
                )
            )
        sim_tier, sim_color = risk_engine.get_risk_tier(sim_score)
        p_num, p_lbl, reasons = relocation_engine.calculate_relocation_priority(sim_loc, sim_score, sim_tier)
        factors = risk_engine.get_main_risk_factors(sim_loc)
        actions = risk_engine.get_recommended_actions(sim_tier, sim_loc)

        simulated_scores.append(sim_score)
        if sim_tier == "Critical":
            sim_crit_count += 1
            sim_crit_pop += loc.get("population", 0)
        elif sim_tier == "High":
            sim_high_count += 1

        sim_loc.update({
            "risk_score": sim_score,
            "hazard_scores": simulated_hazard_scores,
            "risk_level": sim_tier,
            "risk_color": sim_color,
            "relocation_priority": p_num,
            "relocation_priority_label": p_lbl,
            "relocation_reasons": reasons,
            "main_risk_factors": factors,
            "recommended_actions": actions,
            "baseline_score": base_score,
            "score_delta": round(sim_score - base_score, 1)
        })
        sim_loc.update(relocation_engine.get_location_shelter_assignment(loc))
        simulated_locations.append(sim_loc)

    avg_base = sum(baseline_scores) / len(baseline_scores) if baseline_scores else 0.0
    avg_sim = sum(simulated_scores) / len(simulated_scores) if simulated_scores else 0.0

    summary = SimulationSummary(
        baseline_avg_risk=round(avg_base, 1),
        simulated_avg_risk=round(avg_sim, 1),
        critical_zones_delta=sim_crit_count - base_crit_count,
        high_risk_delta=sim_high_count - base_high_count,
        population_at_critical_risk_delta=sim_crit_pop - base_crit_pop,
        rainfall_delta_pct=req.rainfall_delta_pct,
        river_level_delta_m=req.river_level_delta_m
    )

    return SimulationResponse(
        summary=summary,
        simulated_locations=simulated_locations
    )
