import React from 'react';
import { 
  AlertOctagon, 
  AlertTriangle, 
  MapPin, 
  Users, 
  ShieldCheck, 
  TrendingUp,
  Activity
} from 'lucide-react';

export default function StatCards({ summary, selectedFilter, onFilterChange }) {
  if (!summary) return null;

  const cards = [
    {
      id: 'ALL',
      title: 'Demo Risk Locations',
      value: summary.total_locations || 0,
      subtext: 'Existing sample dataset; nationwide risk is not assessed',
      icon: MapPin,
      color: 'from-blue-600/20 to-indigo-600/20',
      borderColor: 'border-blue-500/30',
      textColor: 'text-blue-400',
      valueColor: 'text-white'
    },
    {
      id: 'Critical',
      title: 'Demo Critical Risk Zones',
      value: summary.critical_zones || 0,
      subtext: 'Existing demo score only; not a live nationwide warning',
      icon: AlertOctagon,
      color: 'from-red-600/25 to-rose-700/20',
      borderColor: selectedFilter === 'Critical' ? 'border-red-500 ring-2 ring-red-500/50' : 'border-red-500/40',
      textColor: 'text-red-400',
      valueColor: 'text-red-400',
      badge: 'URGENT'
    },
    {
      id: 'High',
      title: 'Demo High-Risk Locations',
      value: summary.high_risk_locations || 0,
      subtext: 'Existing demo score only; not a live nationwide warning',
      icon: AlertTriangle,
      color: 'from-amber-600/20 to-orange-700/20',
      borderColor: selectedFilter === 'High' ? 'border-amber-500 ring-2 ring-amber-500/50' : 'border-amber-500/30',
      textColor: 'text-amber-400',
      valueColor: 'text-amber-400'
    },
    {
      id: 'POP_RISK',
      title: 'Demo Population at High Risk',
      value: ((summary.population_at_critical_risk || 0) + (summary.population_at_high_risk || 0)).toLocaleString('en-IN'),
      subtext: `${(summary.population_at_critical_risk || 0).toLocaleString('en-IN')} in demo critical areas`,
      icon: Users,
      color: 'from-purple-600/20 to-pink-600/20',
      borderColor: 'border-purple-500/30',
      textColor: 'text-purple-400',
      valueColor: 'text-white'
    },
    {
      id: 'SHELTER',
      title: 'Demo Shelter Capacity',
      value: `${summary.shelter_carrying_capacity_health?.suitable_count || 0} / ${summary.shelter_carrying_capacity_health?.total_shelters || 0}`,
      subtext: summary.shelter_carrying_capacity_health?.unassigned_population > 0
        ? `${summary.shelter_carrying_capacity_health.unassigned_population.toLocaleString('en-IN')} residents lack a verified shelter assignment`
        : summary.shelter_carrying_capacity_health?.overloaded_count > 0
          ? `⚠️ ${summary.shelter_carrying_capacity_health.overloaded_count} Shelter Overloaded`
          : 'All Designated Shelters Within Limits',
      icon: ShieldCheck,
      color: summary.shelter_carrying_capacity_health?.overloaded_count > 0 
        ? 'from-rose-600/20 to-amber-600/20' 
        : 'from-emerald-600/20 to-teal-600/20',
      borderColor: summary.shelter_carrying_capacity_health?.overloaded_count > 0 ? 'border-rose-500/40' : 'border-emerald-500/30',
      textColor: summary.shelter_carrying_capacity_health?.overloaded_count > 0 ? 'text-rose-400' : 'text-emerald-400',
      valueColor: summary.shelter_carrying_capacity_health?.overloaded_count > 0 ? 'text-rose-300' : 'text-emerald-400'
    }
  ];

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 mb-4">
      {cards.map((card) => {
        const Icon = card.icon;
        const isSelected = selectedFilter === card.id;

        return (
          <div
            key={card.id}
            onClick={() => onFilterChange && (card.id === 'Critical' || card.id === 'High' || card.id === 'ALL') && onFilterChange(card.id)}
            className={`glass-panel p-3.5 rounded-xl bg-gradient-to-br ${card.color} border ${card.borderColor} transition-all duration-200 ${
              (card.id === 'Critical' || card.id === 'High' || card.id === 'ALL') ? 'cursor-pointer hover:scale-[1.02]' : ''
            }`}
          >
            <div className="flex items-center justify-between mb-1.5">
              <span className="text-xs font-semibold text-slate-300 tracking-wide uppercase">
                {card.title}
              </span>
              <div className="flex items-center gap-1.5">
                {card.badge && (
                  <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-red-500/30 text-red-300 border border-red-500/50 animate-pulse">
                    {card.badge}
                  </span>
                )}
                <div className={`p-1.5 rounded-lg bg-black/30 border border-white/5 ${card.textColor}`}>
                  <Icon className="w-4 h-4" />
                </div>
              </div>
            </div>

            <div className="flex items-baseline space-x-2">
              <span className={`text-2xl font-black tracking-tight ${card.valueColor}`}>
                {card.value}
              </span>
            </div>

            <p className="text-[11px] text-slate-400 mt-1 truncate">
              {card.subtext}
            </p>
          </div>
        );
      })}
    </div>
  );
}
