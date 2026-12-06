from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class RiskFactor(BaseModel):
    factor_name: str
    impact_level: str  # "High Impact", "Medium Impact", "Low Impact"
    value_display: str
    description: str

class LocationBase(BaseModel):
    location_id: str
    village_name: str
    region: str
    latitude: float
    longitude: float
    rainfall: float
    temperature: float
    river_level: float
    elevation: float
    slope: float
    population: int
    distance_to_river: float
    road_access: str
    hospital_distance: float
    nearest_shelter_id: Optional[str] = None
    shelter_assignment_status: str = "Unassigned"
    shelter_assignment_note: Optional[str] = None
    shelter_assignment_distance_km: Optional[float] = None
    historical_flood_count: int
    historical_landslide_count: int
    hazard_type: str
    soil_saturation_index: float

class HazardScores(BaseModel):
    flood: Optional[float] = None
    landslide: Optional[float] = None
    heavy_rainfall: Optional[float] = None
    overall: Optional[float] = None

class RiskPredictionResponse(BaseModel):
    risk_score: float
    risk_level: str
    risk_color: str
    hazard_scores: HazardScores
    relocation_priority: int
    relocation_priority_label: str
    relocation_reasons: List[str]
    main_risk_factors: List[RiskFactor]
    recommended_actions: List[str]
    scoring_method: str

class LocationScore(LocationBase):
    risk_score: float
    baseline_score: Optional[float] = None
    score_delta: Optional[float] = None
    risk_level: str  # "Low", "Moderate", "High", "Critical"
    risk_color: str  # "#22c55e", "#eab308", "#f97316", "#ef4444"
    relocation_priority: int  # 1, 2, 3
    relocation_priority_label: str  # "Priority 1 - Immediate", "Priority 2 - High", "Priority 3 - Monitor"
    relocation_reasons: List[str]
    main_risk_factors: List[RiskFactor]
    recommended_actions: List[str]
    hazard_scores: HazardScores

class LocationDetail(LocationScore):
    nearest_shelter: Optional[Dict[str, Any]] = None
    data_source_tag: str = "DEMO DATA (Synthetic Hydrological & Geomorphic Survey)"


class IndiaSettlement(BaseModel):
    location_id: str
    geoname_id: int
    village_name: str
    ascii_name: str
    feature_code: str
    latitude: float
    longitude: float
    population: Optional[int] = None
    state_code: Optional[str] = None
    state_name: Optional[str] = None
    state_boundary_id: Optional[str] = None
    district_name: Optional[str] = None
    district_boundary_id: Optional[str] = None
    record_updated_at: Optional[str] = None
    source_name: str
    source_license: str
    verification_status: str
    coordinate_confidence: str
    population_confidence: Optional[str] = None
    data_year: Optional[int] = None
    rainfall: Optional[float] = None
    temperature: Optional[float] = None
    river_level: Optional[float] = None
    elevation: Optional[float] = None
    slope: Optional[float] = None
    population_density: Optional[float] = None
    distance_to_river: Optional[float] = None
    road_access: Optional[str] = None
    hospital_distance: Optional[float] = None
    historical_flood_count: Optional[int] = None
    historical_landslide_count: Optional[int] = None
    soil_saturation_index: Optional[float] = None
    hazard_type: Optional[str] = None
    risk_score: Optional[float] = None
    risk_level: str = "Unknown"
    risk_color: str = "#64748b"
    hazard_scores: HazardScores
    risk_data_status: str
    shelter_assignment_status: str
    shelter_assignment_note: str
    nearest_shelter_id: Optional[str] = None


class IndiaSettlementPage(BaseModel):
    items: List[IndiaSettlement]
    total: int
    limit: int
    offset: int
    has_more: bool


class SimulationRequest(BaseModel):
    location_id: Optional[str] = None
    rainfall_delta_pct: float = Field(default=0.0, description="Percentage change in rainfall (-50 to +200%)")
    river_level_delta_m: float = Field(default=0.0, description="Surge delta in river level in meters (-2.0 to +5.0m)")
    apply_to_all: bool = Field(default=True, description="Whether to simulate across all habitations")

class SimulationSummary(BaseModel):
    baseline_avg_risk: float
    simulated_avg_risk: float
    critical_zones_delta: int
    high_risk_delta: int
    population_at_critical_risk_delta: int
    rainfall_delta_pct: float
    river_level_delta_m: float

class SimulationResponse(BaseModel):
    summary: SimulationSummary
    simulated_locations: List[LocationScore]

class ShelterCapacity(BaseModel):
    shelter_id: str
    shelter_name: str
    region: str
    latitude: float
    longitude: float
    capacity: int
    current_occupancy: int
    assigned_population: int
    assigned_location_count: int
    evacuation_demand: int
    required_capacity: int
    available_capacity: int
    occupancy_rate_pct: float
    status: str  # "Suitable", "Overloaded", "At Capacity"
    status_color: str
    facilities: List[str]
    road_status: str
    assigned_villages: List[str]

class UnassignedShelterDemand(BaseModel):
    location_id: str
    village_name: str
    region: str
    population: int
    evacuation_demand: int
    shelter_assignment_note: str

class ShelterCapacityHealth(BaseModel):
    total_shelters: int
    total_capacity: int
    current_occupancy: int
    total_demand: int
    assigned_demand: int
    total_evacuation_demand: int
    assigned_evacuation_demand: int
    unassigned_demand: int
    total_population: int
    assigned_population: int
    unassigned_population: int
    total_locations: int
    unassigned_location_count: int
    net_surplus_deficit: int
    overloaded_count: int
    suitable_count: int

class ShelterCapacitySummary(ShelterCapacityHealth):
    shelters: List[ShelterCapacity]
    unassigned_settlements: List[UnassignedShelterDemand]

class AlertItem(BaseModel):
    id: str
    timestamp: str
    severity: str  # "critical", "warning", "info"
    location_id: str
    village_name: str
    region: str
    title: str
    message: str
    trigger_factor: str

class DashboardSummary(BaseModel):
    total_locations: int
    critical_zones: int
    high_risk_locations: int
    moderate_risk_locations: int
    low_risk_locations: int
    population_at_critical_risk: int
    population_at_high_risk: int
    total_vulnerable_population: int
    risk_distribution: Dict[str, int]
    population_exposure_by_tier: Dict[str, int]
    shelter_carrying_capacity_health: ShelterCapacityHealth
    recent_alerts: List[AlertItem]
    model_metadata: Dict[str, Any]
    dataset_notice: str

class GlofLakeItem(BaseModel):
    glacial_lake_id: str
    lake_name: str
    region: str
    latitude: float
    longitude: float
    lake_area_sq_km: float
    elevation_m: float
    expansion_rate_pct_yr: float
    moraine_stability: str
    downstream_population: int
    hazard_level: str
    monitored_status: str
    historical_breach_risk: str
    description: str
