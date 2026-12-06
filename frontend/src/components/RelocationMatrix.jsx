import React, { useState } from 'react';
import { 
  AlertTriangle, 
  Search, 
  Filter, 
  ArrowUpDown, 
  MapPin, 
  Users, 
  Home, 
  ExternalLink,
  ShieldAlert,
  FileSpreadsheet
} from 'lucide-react';

export default function RelocationMatrix({ locations = [], onSelectLocation, onSwitchToMap }) {
  const [searchTerm, setSearchTerm] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('ALL');
  const [riskFilter, setRiskFilter] = useState('ALL');

  const filteredLocations = locations.filter((loc) => {
    const matchesSearch = 
      loc.village_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      loc.region.toLowerCase().includes(searchTerm.toLowerCase()) ||
      loc.location_id.toLowerCase().includes(searchTerm.toLowerCase());

    const matchesPriority = priorityFilter === 'ALL' || loc.relocation_priority.toString() === priorityFilter;
    const matchesRisk = riskFilter === 'ALL' || loc.risk_level.toLowerCase() === riskFilter.toLowerCase();

    return matchesSearch && matchesPriority && matchesRisk;
  });

  const p1Count = locations.filter(l => l.relocation_priority === 1).length;
  const p2Count = locations.filter(l => l.relocation_priority === 2).length;
  const p3Count = locations.filter(l => l.relocation_priority === 3).length;

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="glass-panel p-5 rounded-2xl border border-white/10">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="text-xs font-bold px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/30 flex items-center gap-1">
                <AlertTriangle className="w-3.5 h-3.5 text-amber-400" />
                RELOCATION DECISION SUPPORT
              </span>
              <span className="text-xs text-slate-400 font-mono">
                Multi-Factor Vulnerability Ranking
              </span>
            </div>
            <h2 className="text-xl font-bold text-white tracking-tight">
              Habitations Evacuation & Relocation Priority Matrix
            </h2>
            <p className="text-xs text-slate-300 max-w-2xl mt-1">
              Deterministic priority classification balancing AI hazard scores, population size, road cut-off risks, 
              hospital distance, and shelter proximity.
            </p>
          </div>

          {/* Quick Priority Counters */}
          <div className="flex items-center gap-2">
            <button
              onClick={() => setPriorityFilter(priorityFilter === '1' ? 'ALL' : '1')}
              className={`px-3 py-2 rounded-xl text-xs font-bold transition-all border ${
                priorityFilter === '1' 
                  ? 'bg-red-500/30 text-red-300 border-red-500' 
                  : 'bg-red-950/20 text-red-400 border-red-500/30 hover:bg-red-900/30'
              }`}
            >
              Priority 1 (Immediate): {p1Count}
            </button>
            <button
              onClick={() => setPriorityFilter(priorityFilter === '2' ? 'ALL' : '2')}
              className={`px-3 py-2 rounded-xl text-xs font-bold transition-all border ${
                priorityFilter === '2' 
                  ? 'bg-amber-500/30 text-amber-300 border-amber-500' 
                  : 'bg-amber-950/20 text-amber-400 border-amber-500/30 hover:bg-amber-900/30'
              }`}
            >
              Priority 2 (High): {p2Count}
            </button>
            <button
              onClick={() => setPriorityFilter(priorityFilter === '3' ? 'ALL' : '3')}
              className={`px-3 py-2 rounded-xl text-xs font-bold transition-all border ${
                priorityFilter === '3' 
                  ? 'bg-emerald-500/30 text-emerald-300 border-emerald-500' 
                  : 'bg-emerald-950/20 text-emerald-400 border-emerald-500/30 hover:bg-emerald-900/30'
              }`}
            >
              Priority 3 (Monitor): {p3Count}
            </button>
          </div>
        </div>

        {/* Filter Toolbar */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mt-4 pt-4 border-t border-white/10">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search settlement, river basin, ID..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full bg-slate-900/90 border border-white/10 rounded-xl pl-9 pr-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500"
            />
          </div>

          <div className="flex items-center space-x-2">
            <span className="text-xs text-slate-400 whitespace-nowrap">Priority:</span>
            <select
              value={priorityFilter}
              onChange={(e) => setPriorityFilter(e.target.value)}
              className="w-full bg-slate-900/90 border border-white/10 rounded-xl px-2.5 py-1.5 text-xs text-white focus:outline-none focus:border-blue-500"
            >
              <option value="ALL">All Priorities</option>
              <option value="1">Priority 1 — Immediate</option>
              <option value="2">Priority 2 — High</option>
              <option value="3">Priority 3 — Monitor</option>
            </select>
          </div>

          <div className="flex items-center space-x-2">
            <span className="text-xs text-slate-400 whitespace-nowrap">Risk Tier:</span>
            <select
              value={riskFilter}
              onChange={(e) => setRiskFilter(e.target.value)}
              className="w-full bg-slate-900/90 border border-white/10 rounded-xl px-2.5 py-1.5 text-xs text-white focus:outline-none focus:border-blue-500"
            >
              <option value="ALL">All Risk Tiers</option>
              <option value="Critical">Critical (🔴)</option>
              <option value="High">High (🟠)</option>
              <option value="Moderate">Moderate (🟡)</option>
              <option value="Low">Low (🟢)</option>
            </select>
          </div>
        </div>
      </div>

      {/* Relocation Table */}
      <div className="glass-panel rounded-2xl border border-white/10 overflow-hidden shadow-2xl">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-200">
            <thead className="bg-slate-900/90 text-[11px] uppercase font-mono text-slate-400 border-b border-white/10">
              <tr>
                <th className="p-3">Priority Level</th>
                <th className="p-3">Habitation / Village</th>
                <th className="p-3">Overall Risk Score</th>
                <th className="p-3">Population</th>
                <th className="p-3">Road Access</th>
                <th className="p-3">River Distance</th>
                <th className="p-3 min-w-[280px]">Relocation Justification Reason</th>
                <th className="p-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {filteredLocations.map((loc) => {
                const isP1 = loc.relocation_priority === 1;
                const isP2 = loc.relocation_priority === 2;

                return (
                  <tr key={loc.location_id} className="hover:bg-slate-800/40 transition-colors">
                    <td className="p-3">
                      <span className={`px-2 py-1 rounded-md text-[10px] font-bold uppercase whitespace-nowrap border ${
                        isP1
                          ? 'bg-red-500/20 text-red-300 border-red-500/40 animate-pulse'
                          : isP2
                          ? 'bg-amber-500/20 text-amber-300 border-amber-500/40'
                          : 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40'
                      }`}>
                        {loc.relocation_priority_label?.split('—')[0] || `Priority ${loc.relocation_priority}`}
                      </span>
                    </td>

                    <td className="p-3">
                      <div className="font-bold text-white text-sm">{loc.village_name}</div>
                      <div className="text-[11px] text-slate-400">{loc.region}</div>
                    </td>

                    <td className="p-3">
                      <div className="flex items-center gap-1.5">
                        <span
                          className="w-2.5 h-2.5 rounded-full"
                          style={{ backgroundColor: loc.risk_color }}
                        ></span>
                        <span className="font-mono font-bold text-white text-sm">{Math.round(loc.risk_score)}</span>
                        <span className="text-[10px] text-slate-400 font-semibold">({loc.risk_level})</span>
                      </div>
                    </td>

                    <td className="p-3 font-mono">
                      {loc.population?.toLocaleString('en-IN')}
                    </td>

                    <td className="p-3">
                      <span className={`font-semibold ${loc.road_access?.includes('Cut-off') ? 'text-red-400' : 'text-slate-300'}`}>
                        {loc.road_access}
                      </span>
                    </td>

                    <td className="p-3 font-mono text-slate-300">
                      {loc.distance_to_river} km
                    </td>

                    <td className="p-3 text-[11px] text-slate-300 leading-snug">
                      <ul className="list-disc list-inside space-y-0.5 text-slate-300">
                        {loc.relocation_reasons?.slice(0, 2).map((r, i) => (
                          <li key={i}>{r}</li>
                        ))}
                      </ul>
                    </td>

                    <td className="p-3 text-right whitespace-nowrap">
                      <button
                        onClick={() => onSelectLocation && onSelectLocation(loc)}
                        className="px-2.5 py-1.5 rounded-lg bg-blue-600/30 hover:bg-blue-600 text-blue-300 hover:text-white text-xs font-semibold border border-blue-500/40 transition-all mr-1.5"
                      >
                        Inspect
                      </button>
                      <button
                        onClick={() => {
                          if (onSelectLocation) onSelectLocation(loc);
                          if (onSwitchToMap) onSwitchToMap();
                        }}
                        className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white transition-all inline-flex items-center"
                        title="Locate on Map"
                      >
                        <MapPin className="w-3.5 h-3.5 text-blue-400" />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
