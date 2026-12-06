import React, { useState } from 'react';
import { 
  Sliders, 
  Play, 
  RotateCcw, 
  TrendingUp, 
  TrendingDown, 
  AlertOctagon, 
  Users, 
  CloudRain, 
  Waves, 
  Layers, 
  CheckCircle,
  Zap
} from 'lucide-react';
import { runSimulation } from '../services/api';
import GeographicSimulationPanel from './GeographicSimulationPanel';

export default function WhatIfSimulator({ 
  locations = [], 
  selectedLocation = null, 
  onApplySimulatedToMap,
  onGeographicGeometryChange,
  onViewGeographicMap
}) {
  const [rainfallDelta, setRainfallDelta] = useState(30);
  const [riverDelta, setRiverDelta] = useState(1.5);
  const [targetScope, setTargetScope] = useState(selectedLocation ? selectedLocation.location_id : 'ALL');
  const [loading, setLoading] = useState(false);
  const [simResult, setSimResult] = useState(null);
  const [activePreset, setActivePreset] = useState('Monsoon Cloudburst');

  const presets = [
    { name: 'Baseline Conditions', rain: 0, river: 0.0, desc: 'Current surveyed hydrological telemetry' },
    { name: 'Monsoon Cloudburst', rain: 35, river: 1.5, desc: '+35% precipitation surge, +1.5m river gauge' },
    { name: 'Extreme Inundation (2024 Event)', rain: 75, river: 3.2, desc: '+75% intense deluge, +3.2m catastrophic river crest' },
    { name: 'Post-Monsoon Recession', rain: -30, river: -1.0, desc: '-30% rainfall cessation, -1.0m drainage recovery' },
  ];

  const handleApplyPreset = (p) => {
    setActivePreset(p.name);
    setRainfallDelta(p.rain);
    setRiverDelta(p.river);
  };

  const handleExecuteSimulation = async () => {
    setLoading(true);
    try {
      const payload = {
        rainfall_delta_pct: parseFloat(rainfallDelta),
        river_level_delta_m: parseFloat(riverDelta),
        location_id: targetScope === 'ALL' ? null : targetScope,
        apply_to_all: targetScope === 'ALL'
      };
      const res = await runSimulation(payload);
      setSimResult(res);
    } catch (err) {
      console.error('Simulation error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setRainfallDelta(0);
    setRiverDelta(0);
    setActivePreset('Baseline Conditions');
    setSimResult(null);
  };

  return (
    <div className="space-y-6">
      {/* Simulator Hero Panel */}
      <div className="glass-panel p-5 rounded-2xl border border-white/10 relative overflow-hidden">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="text-xs font-bold px-2 py-0.5 rounded bg-blue-500/20 text-blue-300 border border-blue-500/30 flex items-center gap-1">
                <Zap className="w-3 h-3 text-blue-400" />
                DYNAMIC SCENARIO ENGINE
              </span>
              <span className="text-xs text-slate-400 font-mono">
                Weighted hazard-score recalculation
              </span>
            </div>
            <h2 className="text-xl font-bold text-white tracking-tight">
              Interactive "What-If" Multi-Hazard Simulation
            </h2>
            <p className="text-xs text-slate-300 max-w-2xl mt-1">
              Test extreme precipitation downpours or river crest surges to project shifting Red Zones, 
              evacuation thresholds, and carrying-capacity stress in real-time.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={handleReset}
              className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white text-xs font-semibold flex items-center gap-1.5 transition-all border border-white/5"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              Reset Baseline
            </button>
            <button
              onClick={handleExecuteSimulation}
              disabled={loading}
              className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-bold flex items-center gap-2 shadow-lg shadow-blue-600/30 transition-all disabled:opacity-50"
            >
              <Play className="w-4 h-4 fill-current" />
              {loading ? 'Recalculating hazard scores...' : 'RUN RISK SIMULATION'}
            </button>
          </div>
        </div>

        {/* Preset Scenarios */}
        <div className="mt-5 pt-4 border-t border-white/10">
          <span className="text-xs font-semibold text-slate-300 block mb-2">
            Quick Scenario Presets:
          </span>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
            {presets.map((p) => {
              const isSelected = activePreset === p.name;
              return (
                <button
                  key={p.name}
                  onClick={() => handleApplyPreset(p)}
                  className={`text-left p-3 rounded-xl border transition-all ${
                    isSelected
                      ? 'bg-blue-600/20 border-blue-500 text-white shadow-md shadow-blue-500/10'
                      : 'bg-slate-900/60 border-white/5 text-slate-300 hover:bg-slate-800/60 hover:border-white/10'
                  }`}
                >
                  <div className="flex items-center justify-between text-xs font-bold">
                    <span>{p.name}</span>
                    <span className="font-mono text-[10px] text-blue-400">
                      {p.rain >= 0 ? `+${p.rain}%` : `${p.rain}%`}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-1">{p.desc}</p>
                </button>
              );
            })}
          </div>
        </div>

        {/* Interactive Sliders */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-5 p-4 rounded-xl bg-slate-900/80 border border-white/5">
          {/* Rainfall Slider */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="text-xs font-semibold text-slate-200 flex items-center gap-1.5">
                <CloudRain className="w-4 h-4 text-blue-400" />
                Rainfall Perturbation (% Change)
              </label>
              <span className={`text-xs font-mono font-bold px-2 py-0.5 rounded ${
                rainfallDelta > 0 ? 'bg-blue-500/20 text-blue-300' : 'bg-slate-800 text-slate-400'
              }`}>
                {rainfallDelta >= 0 ? `+${rainfallDelta}%` : `${rainfallDelta}%`}
              </span>
            </div>
            <input
              type="range"
              min="-50"
              max="150"
              step="5"
              value={rainfallDelta}
              onChange={(e) => {
                setRainfallDelta(Number(e.target.value));
                setActivePreset('Custom');
              }}
              className="w-full accent-blue-500 cursor-pointer h-2 bg-slate-800 rounded-lg"
            />
            <div className="flex justify-between text-[10px] text-slate-400 font-mono mt-1">
              <span>-50% (Drought)</span>
              <span>0% (Baseline)</span>
              <span>+75% (Severe)</span>
              <span>+150% (Cloudburst)</span>
            </div>
          </div>

          {/* River Level Slider */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="text-xs font-semibold text-slate-200 flex items-center gap-1.5">
                <Waves className="w-4 h-4 text-cyan-400" />
                River Gauge Level Surge (Meters Delta)
              </label>
              <span className={`text-xs font-mono font-bold px-2 py-0.5 rounded ${
                riverDelta > 0 ? 'bg-cyan-500/20 text-cyan-300' : 'bg-slate-800 text-slate-400'
              }`}>
                {riverDelta >= 0 ? `+${riverDelta.toFixed(1)} m` : `${riverDelta.toFixed(1)} m`}
              </span>
            </div>
            <input
              type="range"
              min="-2.0"
              max="5.0"
              step="0.2"
              value={riverDelta}
              onChange={(e) => {
                setRiverDelta(Number(e.target.value));
                setActivePreset('Custom');
              }}
              className="w-full accent-cyan-500 cursor-pointer h-2 bg-slate-800 rounded-lg"
            />
            <div className="flex justify-between text-[10px] text-slate-400 font-mono mt-1">
              <span>-2.0 m (Receded)</span>
              <span>0.0 m (Baseline)</span>
              <span>+2.5 m (Warning Mark)</span>
              <span>+5.0 m (Catastrophic)</span>
            </div>
          </div>
        </div>
      </div>

      {/* Simulation Results Section */}
      {simResult && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2">
              <Sliders className="w-4 h-4 text-blue-400" />
              Scenario Impact Summary
            </h3>

            {onApplySimulatedToMap && (
              <button
                onClick={() => onApplySimulatedToMap(simResult.simulated_locations)}
                className="px-3.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold flex items-center gap-1.5 shadow-md shadow-emerald-600/30 transition-all"
              >
                <Layers className="w-3.5 h-3.5" />
                Project Scenario onto GIS Map
              </button>
            )}
          </div>

          {/* Delta KPI Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <div className="glass-panel p-4 rounded-xl border border-white/10 bg-slate-900/60">
              <span className="text-xs text-slate-400 font-semibold block mb-1">Average Risk Score</span>
              <div className="flex items-baseline gap-2">
                <span className="text-2xl font-black text-white">
                  {simResult.summary.simulated_avg_risk}
                </span>
                <span className={`text-xs font-bold font-mono ${
                  simResult.summary.simulated_avg_risk >= simResult.summary.baseline_avg_risk ? 'text-red-400' : 'text-emerald-400'
                }`}>
                  ({simResult.summary.simulated_avg_risk >= simResult.summary.baseline_avg_risk ? '+' : ''}
                  {(simResult.summary.simulated_avg_risk - simResult.summary.baseline_avg_risk).toFixed(1)} pts)
                </span>
              </div>
              <span className="text-[11px] text-slate-400">Baseline was {simResult.summary.baseline_avg_risk}</span>
            </div>

            <div className="glass-panel p-4 rounded-xl border border-red-500/30 bg-red-950/20">
              <span className="text-xs text-red-300 font-semibold block mb-1">New Critical Red Zones</span>
              <div className="flex items-baseline gap-2">
                <span className="text-2xl font-black text-red-400">
                  {simResult.summary.critical_zones_delta >= 0 ? `+${simResult.summary.critical_zones_delta}` : simResult.summary.critical_zones_delta}
                </span>
                <span className="text-xs font-bold text-red-300">Habitations Shifted</span>
              </div>
              <span className="text-[11px] text-slate-400">Immediate Stage 4 Evacuation</span>
            </div>

            <div className="glass-panel p-4 rounded-xl border border-amber-500/30 bg-amber-950/20">
              <span className="text-xs text-amber-300 font-semibold block mb-1">High Risk Locations Delta</span>
              <div className="flex items-baseline gap-2">
                <span className="text-2xl font-black text-amber-400">
                  {simResult.summary.high_risk_delta >= 0 ? `+${simResult.summary.high_risk_delta}` : simResult.summary.high_risk_delta}
                </span>
                <span className="text-xs font-bold text-amber-300">Habitations</span>
              </div>
              <span className="text-[11px] text-slate-400">Yellow warning status</span>
            </div>

            <div className="glass-panel p-4 rounded-xl border border-purple-500/30 bg-purple-950/20">
              <span className="text-xs text-purple-300 font-semibold block mb-1">Population in Critical Risk</span>
              <div className="flex items-baseline gap-2">
                <span className="text-2xl font-black text-purple-300">
                  {simResult.summary.population_at_critical_risk_delta >= 0 
                    ? `+${simResult.summary.population_at_critical_risk_delta.toLocaleString('en-IN')}`
                    : simResult.summary.population_at_critical_risk_delta.toLocaleString('en-IN')}
                </span>
              </div>
              <span className="text-[11px] text-slate-400">Additional citizens endangered</span>
            </div>
          </div>

          {/* Locations Recalculation Detail Table */}
          <div className="glass-panel rounded-xl border border-white/10 overflow-hidden">
            <div className="p-3 bg-slate-900/80 border-b border-white/10 flex items-center justify-between text-xs font-bold text-slate-300">
              <span>Recalculated Habitation Scores ({simResult.simulated_locations.length} Locations)</span>
              <span className="text-blue-400">Sorted by Severity</span>
            </div>

            <div className="overflow-x-auto max-h-96">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-slate-900/90 text-[11px] uppercase font-mono text-slate-400 border-b border-white/5">
                  <tr>
                    <th className="p-2.5">Village / Settlement</th>
                    <th className="p-2.5">Region</th>
                    <th className="p-2.5">Simulated Rainfall</th>
                    <th className="p-2.5">Simulated River</th>
                    <th className="p-2.5">Baseline Score</th>
                    <th className="p-2.5">Simulated Score</th>
                    <th className="p-2.5">New Risk Tier</th>
                    <th className="p-2.5">Relocation Priority</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {simResult.simulated_locations.map((loc) => {
                    const delta = loc.score_delta || 0;
                    return (
                      <tr key={loc.location_id} className="hover:bg-slate-800/40 transition-colors">
                        <td className="p-2.5 font-bold text-white">{loc.village_name}</td>
                        <td className="p-2.5 text-slate-400">{loc.region}</td>
                        <td className="p-2.5 font-mono">{loc.rainfall} mm</td>
                        <td className="p-2.5 font-mono">{loc.river_level} m</td>
                        <td className="p-2.5 font-mono text-slate-400">{loc.baseline_score}</td>
                        <td className="p-2.5 font-mono font-bold text-white flex items-center gap-1.5">
                          <span>{Math.round(loc.risk_score)}</span>
                          <span className={`text-[10px] ${delta > 0 ? 'text-red-400' : delta < 0 ? 'text-emerald-400' : 'text-slate-400'}`}>
                            ({delta > 0 ? `+${delta}` : delta})
                          </span>
                        </td>
                        <td className="p-2.5">
                          <span
                            className="text-[10px] font-bold px-2 py-0.5 rounded-full"
                            style={{
                              backgroundColor: `${loc.risk_color}25`,
                              color: loc.risk_color,
                              border: `1px solid ${loc.risk_color}`
                            }}
                          >
                            {loc.risk_level.toUpperCase()}
                          </span>
                        </td>
                        <td className="p-2.5 font-semibold text-amber-300">
                          {loc.relocation_priority_label?.split('—')[0] || `P${loc.relocation_priority}`}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
      <GeographicSimulationPanel
        selectedLocation={selectedLocation}
        onGeometryChange={onGeographicGeometryChange}
        onViewMap={onViewGeographicMap}
      />
    </div>
  );
}
