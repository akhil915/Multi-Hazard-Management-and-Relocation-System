import React from 'react';
import { 
  PieChart, 
  Pie, 
  Cell, 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer, 
  Legend 
} from 'recharts';
import { 
  BarChart3, 
  PieChart as PieIcon
} from 'lucide-react';

export default function AnalyticsCharts({ summary }) {
  if (!summary) return null;

  // Prepare Risk Tier Data
  const riskPieData = [
    { name: 'Low Risk (0–25)', value: summary.low_risk_locations || 0, color: '#22c55e' },
    { name: 'Moderate (26–50)', value: summary.moderate_risk_locations || 0, color: '#eab308' },
    { name: 'High Risk (51–75)', value: summary.high_risk_locations || 0, color: '#f97316' },
    { name: 'Critical Red (76–100)', value: summary.critical_zones || 0, color: '#ef4444' },
  ];

  // Population Exposure Data
  const popData = [
    { tier: 'Low', population: summary.population_exposure_by_tier?.Low || 0, fill: '#22c55e' },
    { tier: 'Moderate', population: summary.population_exposure_by_tier?.Moderate || 0, fill: '#eab308' },
    { tier: 'High', population: summary.population_exposure_by_tier?.High || 0, fill: '#f97316' },
    { tier: 'Critical', population: summary.population_exposure_by_tier?.Critical || 0, fill: '#ef4444' },
  ];

  return (
    <div className="space-y-6">
      {/* Scoring Method Header */}
      <div className="glass-panel p-5 rounded-2xl border border-white/10">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="text-xs font-bold px-2 py-0.5 rounded bg-purple-500/20 text-purple-300 border border-purple-500/30 flex items-center gap-1">
                <BarChart3 className="w-3.5 h-3.5 text-purple-400" />
                ACTIVE SCORING METHOD
              </span>
              <span className="text-xs text-slate-400 font-mono">
                Weighted heuristic rules
              </span>
            </div>
            <h2 className="text-xl font-bold text-white tracking-tight">
              Multi-Hazard Risk Scoring & Demographic Exposure Analytics
            </h2>
            <p className="text-xs text-slate-300 max-w-2xl mt-1">
              Flood, landslide, heavy-rainfall, and overall scores are calculated from available environmental and historical indicators.
            </p>
          </div>
        </div>
      </div>

      {/* Main Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Chart 1: Risk Zone Distribution */}
        <div className="glass-panel p-5 rounded-2xl border border-white/10 shadow-xl">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2">
              <PieIcon className="w-4 h-4 text-blue-400" />
              Hazard Risk Zone Classification
            </h3>
            <span className="text-xs text-slate-400 font-mono">
              Total: {summary.total_locations} Habitations
            </span>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={riskPieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={90}
                  paddingAngle={5}
                  dataKey="value"
                >
                  {riskPieData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} stroke="#070b14" strokeWidth={2} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ backgroundColor: '#0c1322', borderColor: '#334155', borderRadius: '8px', color: '#f8fafc' }}
                  itemStyle={{ color: '#f8fafc', fontSize: '12px' }}
                />
                <Legend
                  verticalAlign="bottom"
                  wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Chart 2: Population Exposure by Tier */}
        <div className="glass-panel p-5 rounded-2xl border border-white/10 shadow-xl">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2">
              <BarChart3 className="w-4 h-4 text-purple-400" />
              Population Exposure by Risk Tier
            </h3>
            <span className="text-xs text-slate-400 font-mono">
              Total Pop: {summary.total_vulnerable_population?.toLocaleString('en-IN')}
            </span>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={popData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="tier" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} tickFormatter={(v) => `${(v/1000).toFixed(0)}k`} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0c1322', borderColor: '#334155', borderRadius: '8px', color: '#f8fafc' }}
                  formatter={(value) => [`${value.toLocaleString('en-IN')} people`, 'Population']}
                />
                <Bar dataKey="population" radius={[6, 6, 0, 0]}>
                  {popData.map((entry, index) => (
                    <Cell key={`pop-cell-${index}`} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

    </div>
  );
}
