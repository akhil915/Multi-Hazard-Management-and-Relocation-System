import React from 'react';
import { 
  X, 
  ShieldAlert, 
  CloudRain, 
  Waves, 
  Mountain, 
  Compass, 
  Users, 
  Home, 
  AlertTriangle, 
  CheckCircle2, 
  Sliders, 
  ExternalLink,
  PhoneCall,
  Activity
} from 'lucide-react';

export default function LocationDrawer({ location, onClose, onSimulateLocation }) {
  if (!location) return null;

  const hasRiskAssessment = Number.isFinite(location.risk_score);
  const riskColor = location.risk_color || '#64748b';
  const scorePct = hasRiskAssessment
    ? Math.min(100, Math.max(0, location.risk_score))
    : 0;
  const measurement = (value, unit) => value == null ? 'Unknown' : `${value} ${unit}`;

  return (
    <div className="fixed inset-y-0 right-0 z-[1000] w-full max-w-lg glass-panel bg-slate-950/95 border-l border-white/15 shadow-2xl p-6 overflow-y-auto transform transition-transform duration-300 ease-in-out">
      {/* Header */}
      <div className="flex items-start justify-between pb-4 border-b border-white/10">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-mono px-2 py-0.5 rounded bg-blue-500/20 text-blue-400 border border-blue-500/30">
              {location.location_id}
            </span>
            <span
              className="text-xs font-bold px-2.5 py-0.5 rounded-full"
              style={{
                backgroundColor: `${riskColor}25`,
                color: riskColor,
                border: `1px solid ${riskColor}`
              }}
            >
              {hasRiskAssessment ? `${location.risk_level?.toUpperCase()} RISK` : 'RISK UNKNOWN'}
            </span>
          </div>
          <h2 className="text-xl font-bold text-white tracking-tight">{location.village_name}</h2>
          <p className="text-xs text-slate-400">
            {[location.district_name, location.state_name || location.region].filter(Boolean).join(', ') || 'Administrative area unassigned'}
            {' • '}[{location.latitude != null ? Number(location.latitude).toFixed(4) : '?'}, {location.longitude != null ? Number(location.longitude).toFixed(4) : '?'}]
          </p>
        </div>

        <button
          onClick={onClose}
          className="p-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-700 text-slate-400 hover:text-white transition-colors"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Overall Risk Score Overview Banner */}
      <div className="mt-5 p-4 rounded-xl bg-gradient-to-r from-slate-900 to-slate-800 border border-white/10 relative overflow-hidden">
        <div className="flex items-center justify-between">
          <div>
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
              Overall Multi-Hazard Risk Score
            </span>
            <div className="flex items-baseline gap-2 mt-1">
              <span className="text-2xl font-black text-white" style={{ color: riskColor }}>
                {hasRiskAssessment ? Math.round(location.risk_score) : 'Not assessed'}
              </span>
              {hasRiskAssessment && <span className="text-sm font-semibold text-slate-400">/ 100</span>}
            </div>
            <p className="text-[11px] text-slate-300 mt-1">
              {location.hazard_type || (hasRiskAssessment ? 'Multi-Hazard Flood & Landslide' : 'Risk assessment unavailable')}
            </p>
          </div>

          <div className="w-20 h-20 relative flex items-center justify-center">
            {/* Circular Progress Gauge */}
            <svg className="w-full h-full transform -rotate-90" viewBox="0 0 36 36">
              <path
                className="text-slate-800"
                strokeWidth="3.5"
                stroke="currentColor"
                fill="none"
                d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
              />
              <path
                strokeWidth="3.5"
                strokeDasharray={`${scorePct}, 100`}
                stroke={riskColor}
                strokeLinecap="round"
                fill="none"
                d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
              />
            </svg>
            <div className="absolute text-center">
              <span className="text-[10px] font-mono font-bold text-slate-300">{hasRiskAssessment ? `${scorePct}%` : 'N/A'}</span>
            </div>
          </div>
        </div>

        <div className="mt-3 text-[10px] text-slate-400 font-mono bg-black/40 px-2.5 py-1 rounded border border-white/5 flex items-center justify-between">
          <span>
            SOURCE: {location.data_source_tag ||
              (location.source_name
                ? `${location.source_name} (${location.source_license})`
                : 'DEMO DATA (Hydrological & Geomorphic Survey)')}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-2 mt-3">
        {[
          ['Flood', location.hazard_scores?.flood],
          ['Landslide', location.hazard_scores?.landslide],
          ['Heavy Rainfall', location.hazard_scores?.heavy_rainfall]
        ].map(([label, score]) => (
          <div key={label} className="glass-card p-2.5 rounded-lg border border-white/5 text-center">
            <span className="text-[10px] text-slate-400 block">{label}</span>
            <span className="text-sm font-bold text-white">
              {score == null ? 'N/A' : `${Math.round(score)} / 100`}
            </span>
          </div>
        ))}
      </div>

      {/* Environmental & Geographical Telemetry Grid */}
      <div className="mt-5">
        <h3 className="text-xs font-bold uppercase text-slate-300 tracking-wider mb-2 flex items-center gap-1.5">
          <Activity className="w-3.5 h-3.5 text-blue-400" />
          Environmental & Terrain Telemetry
        </h3>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          <div className="glass-card p-2.5 rounded-lg border border-white/5">
            <div className="flex items-center text-blue-400 text-xs mb-1">
              <CloudRain className="w-3.5 h-3.5 mr-1" />
              <span>Rainfall</span>
            </div>
            <div className="text-sm font-bold text-white">{measurement(location.rainfall, 'mm')}</div>
            <div className="text-[10px] text-slate-400">Past 24 Hours</div>
          </div>

          <div className="glass-card p-2.5 rounded-lg border border-white/5">
            <div className="flex items-center text-cyan-400 text-xs mb-1">
              <Waves className="w-3.5 h-3.5 mr-1" />
              <span>River Gauge</span>
            </div>
            <div className="text-sm font-bold text-white">{measurement(location.river_level, 'm')}</div>
            <div className="text-[10px] text-slate-400">Above datum</div>
          </div>

          <div className="glass-card p-2.5 rounded-lg border border-white/5">
            <div className="flex items-center text-amber-400 text-xs mb-1">
              <Mountain className="w-3.5 h-3.5 mr-1" />
              <span>Terrain Slope</span>
            </div>
            <div className="text-sm font-bold text-white">{measurement(location.slope, '°')}</div>
            <div className="text-[10px] text-slate-400">Inclination</div>
          </div>

          <div className="glass-card p-2.5 rounded-lg border border-white/5">
            <div className="flex items-center text-emerald-400 text-xs mb-1">
              <Compass className="w-3.5 h-3.5 mr-1" />
              <span>River Dist.</span>
            </div>
            <div className="text-sm font-bold text-white">{measurement(location.distance_to_river, 'km')}</div>
            <div className="text-[10px] text-slate-400">From bank</div>
          </div>
        </div>

        <div className="grid grid-cols-3 gap-2 mt-2">
          <div className="glass-card p-2 rounded-lg text-center border border-white/5">
            <span className="text-[10px] text-slate-400 block">Population</span>
            <span className="text-xs font-bold text-white">{location.population == null ? 'Unknown' : location.population.toLocaleString('en-IN')}</span>
          </div>
          <div className="glass-card p-2 rounded-lg text-center border border-white/5">
            <span className="text-[10px] text-slate-400 block">Road Access</span>
            <span className={`text-xs font-bold ${location.road_access?.includes('Cut-off') ? 'text-red-400' : 'text-slate-200'}`}>
              {location.road_access}
            </span>
          </div>
          <div className="glass-card p-2 rounded-lg text-center border border-white/5">
            <span className="text-[10px] text-slate-400 block">Soil Saturation</span>
            <span className="text-xs font-bold text-white">{location.soil_saturation_index == null ? 'Unknown' : `${(location.soil_saturation_index * 100).toFixed(0)}%`}</span>
          </div>
        </div>
        {location.source_name && (
          <p className="mt-2 text-[10px] text-slate-500">
            Source: {location.source_name} ({location.source_license}); population confidence:{' '}
            {location.population_confidence || 'not available'}. Missing hazard measurements are not treated as zero risk.
          </p>
        )}
      </div>

      {/* AI Explainability: Main Contributing Risk Factors */}
      <div className="mt-5">
        <h3 className="text-xs font-bold uppercase text-slate-300 tracking-wider mb-2 flex items-center gap-1.5">
          <ShieldAlert className="w-3.5 h-3.5 text-amber-400" />
          Main Risk Drivers (Rule-Based)
        </h3>

        <div className="space-y-2">
          {location.main_risk_factors?.map((factor, idx) => {
            const isHigh = factor.impact_level === 'High Impact';
            return (
              <div key={idx} className="p-2.5 rounded-lg bg-slate-900/90 border border-white/5 flex items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-white">{factor.factor_name}</span>
                    <span className="text-[10px] font-mono text-slate-400">({factor.value_display})</span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-0.5">{factor.description}</p>
                </div>
                <span className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase whitespace-nowrap ${
                  isHigh 
                    ? 'bg-red-500/20 text-red-300 border border-red-500/40' 
                    : 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                }`}>
                  {factor.impact_level}
                </span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Relocation Priority Assessment */}
      {hasRiskAssessment ? <div className="mt-5 p-4 rounded-xl bg-amber-950/20 border border-amber-500/30">
        <div className="flex items-center justify-between mb-2">
          <span className="text-xs font-bold text-amber-400 uppercase tracking-wider flex items-center gap-1.5">
            <AlertTriangle className="w-4 h-4 text-amber-400" />
            Relocation Decision Assessment
          </span>
          <span className="text-xs font-bold px-2.5 py-0.5 rounded bg-amber-500/30 text-amber-200 border border-amber-500/50">
            {location.relocation_priority_label}
          </span>
        </div>

        <div className="mt-2">
          <span className="text-[11px] font-semibold text-slate-300 block mb-1">Assessment Justification:</span>
          <ul className="text-[11px] space-y-1 text-slate-300 list-disc list-inside">
            {location.relocation_reasons?.map((reason, i) => (
              <li key={i} className="leading-tight">{reason}</li>
            ))}
          </ul>
        </div>

        {/* Shelter Assignment Check */}
        <div className="mt-3 pt-3 border-t border-amber-500/20 text-xs">
          {location.nearest_shelter ? (
            <>
            <div className="flex items-center justify-between text-slate-300">
              <span className="font-semibold flex items-center gap-1">
                <Home className="w-3.5 h-3.5 text-blue-400" />
                Assigned Shelter:
              </span>
              <span className="text-blue-300 font-semibold">{location.nearest_shelter.shelter_name}</span>
            </div>
            <div className="flex items-center justify-between text-[11px] text-slate-400 mt-1">
              <span>Projected load: {location.nearest_shelter.required_capacity ?? location.nearest_shelter.current_occupancy} / {location.nearest_shelter.capacity}</span>
              <span className={location.nearest_shelter.available_capacity < 0 ? 'text-red-300 font-semibold' : ''}>
                Available: {location.nearest_shelter.available_capacity ?? (location.nearest_shelter.capacity - location.nearest_shelter.current_occupancy)}
              </span>
            </div>
            {location.nearest_shelter.status === 'Overloaded' && (
              <div className="text-[10px] text-red-300 mt-1">
                Over capacity by {Math.abs(location.nearest_shelter.available_capacity)} projected spaces.
              </div>
            )}
            </>
          ) : (
            <div className="p-2 rounded bg-amber-950/30 border border-amber-500/25">
              <div className="font-semibold text-amber-200">Shelter assignment: Unassigned</div>
              <p className="text-[11px] text-amber-100/80 mt-1">
                {location.shelter_assignment_note || 'No verified shelter assignment is available.'}
              </p>
            </div>
          )}
          {location.shelter_assignment_distance_km != null && (
            <div className="text-[10px] text-slate-400 mt-1">
              {location.shelter_assignment_distance_km} km straight-line; route/accessibility not verified.
            </div>
          )}
        </div>
      </div> : (
        <div className="mt-5 p-4 rounded-xl bg-slate-900/80 border border-slate-500/30">
          <h3 className="text-xs font-bold uppercase text-slate-300 tracking-wider mb-2">Risk and Evacuation Data Gap</h3>
          <p className="text-xs text-slate-400">
            No verified rainfall, river, terrain, historical hazard, or shelter-assignment measurements are imported for this gazetteer record. Risk and relocation demand remain unknown.
          </p>
        </div>
      )}

      {/* Decision-Support Recommended Actions */}
      {location.recommended_actions?.length > 0 && <div className="mt-5">
        <h3 className="text-xs font-bold uppercase text-slate-300 tracking-wider mb-2 flex items-center gap-1.5">
          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
          Recommended Operational Directives
        </h3>

        <div className="space-y-1.5 text-xs text-slate-300">
          {location.recommended_actions?.map((action, idx) => (
            <div key={idx} className="p-2 rounded bg-slate-900/80 border border-white/5 flex items-start gap-2">
              <span className="text-blue-400 font-bold mt-0.5">•</span>
              <span className="leading-snug">{action}</span>
            </div>
          ))}
        </div>
      </div>}

      {/* Action Footer */}
      {hasRiskAssessment && <div className="mt-6 pt-4 border-t border-white/10 flex gap-2">
        <button
          onClick={() => onSimulateLocation && onSimulateLocation(location)}
          className="flex-1 py-2.5 px-4 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white font-bold text-xs flex items-center justify-center gap-2 shadow-lg shadow-blue-600/30 transition-all"
        >
          <Sliders className="w-4 h-4" />
          Launch What-If Simulation for this Settlement
        </button>
      </div>}
    </div>
  );
}
