import React from 'react';
import { 
  Home, 
  AlertOctagon, 
  CheckCircle2, 
  AlertTriangle, 
  Users, 
  ArrowRight, 
  Crosshair,
  ShieldCheck,
  Building,
  Activity
} from 'lucide-react';

export default function CarryingCapacity({ shelters = [], summary }) {
  const totalCapacity = summary?.total_capacity ?? shelters.reduce((acc, s) => acc + (s.capacity || 0), 0);
  const totalDemand = summary?.total_demand ?? shelters.reduce((acc, s) => acc + (s.required_capacity || 0), 0);
  const totalEvacuationDemand = summary?.total_evacuation_demand ?? shelters.reduce((acc, s) => acc + (s.evacuation_demand || 0), 0);
  const overloadedCount = summary?.overloaded_count ?? shelters.filter(s => s.status === 'Overloaded').length;
  const suitableCount = summary?.suitable_count ?? shelters.filter(s => s.status === 'Suitable').length;
  const unassignedPopulation = summary?.unassigned_population || 0;
  const unassignedDemand = summary?.unassigned_demand || 0;
  const unassignedSettlements = summary?.unassigned_settlements || [];
  const projectedSpace = totalCapacity - totalDemand;

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="glass-panel p-5 rounded-2xl border border-white/10">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="text-xs font-bold px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 flex items-center gap-1">
                <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
                SIH26191 CORE COMPONENT
              </span>
              <span className="text-xs text-slate-400 font-mono">
                Logistical Carrying Capacity Assessment
              </span>
            </div>
            <h2 className="text-xl font-bold text-white tracking-tight">
              Emergency Shelter Carrying Capacity & Relocation Hubs
            </h2>
            <p className="text-xs text-slate-300 max-w-2xl mt-1">
              Continuous evaluation of shelter space, medical readiness, and supply buffers against 
              projected evacuee loads from high-risk habitations.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <div className="glass-card p-3 rounded-xl border border-white/5 text-right">
              <span className="text-[10px] uppercase text-slate-400 font-bold block">Net Shelter Capacity After All Demand</span>
              <span className={`text-lg font-black font-mono ${projectedSpace < 0 ? 'text-red-300' : 'text-white'}`}>
                {projectedSpace.toLocaleString('en-IN')} / {totalCapacity.toLocaleString('en-IN')}
              </span>
            </div>
          </div>
        </div>

        {/* Global Capacity KPI Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 mt-4 pt-4 border-t border-white/10">
          <div className="glass-card p-3 rounded-xl border border-white/5">
            <span className="text-[11px] text-slate-400 font-semibold block">Designated Shelters</span>
            <span className="text-xl font-bold text-white">{summary?.total_shelters ?? shelters.length} Facilities</span>
            <span className="text-[10px] text-slate-400 block mt-0.5">Highland safe zones</span>
          </div>

          <div className="glass-card p-3 rounded-xl border border-emerald-500/20 bg-emerald-950/10">
            <span className="text-[11px] text-emerald-300 font-semibold block">Suitable / Available</span>
            <span className="text-xl font-bold text-emerald-400">{suitableCount} Shelters</span>
            <span className="text-[10px] text-slate-400 block mt-0.5">Ready to receive evacuees</span>
          </div>

          <div className="glass-card p-3 rounded-xl border border-rose-500/30 bg-rose-950/15">
            <span className="text-[11px] text-rose-300 font-semibold block">Overloaded Shelters</span>
            <span className="text-xl font-bold text-rose-400">{overloadedCount} Deficit Hubs</span>
            <span className="text-[10px] text-slate-400 block mt-0.5">Requires secondary rerouting</span>
          </div>

          <div className="glass-card p-3 rounded-xl border border-blue-500/20 bg-blue-950/10">
            <span className="text-[11px] text-blue-300 font-semibold block">Total Projected Evacuees</span>
            <span className="text-xl font-bold text-blue-400">{totalEvacuationDemand.toLocaleString('en-IN')}</span>
            <span className="text-[10px] text-slate-400 block mt-0.5">Evacuation demand across all settlements</span>
          </div>

          <div className="glass-card p-3 rounded-xl border border-amber-500/30 bg-amber-950/15">
            <span className="text-[11px] text-amber-300 font-semibold block">Unassigned Population / Demand</span>
            <span className="text-xl font-bold text-amber-200">{unassignedPopulation.toLocaleString('en-IN')}</span>
            <span className="text-[10px] text-amber-100/70 block mt-0.5">
              {unassignedDemand.toLocaleString('en-IN')} estimated evacuees across {unassignedSettlements.length} settlements
            </span>
          </div>
        </div>
      </div>

      {/* Shelter Carrying Capacity Detailed Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {shelters.map((shelter) => {
          const isOverloaded = shelter.status === 'Overloaded';
          const isNear = shelter.status === 'Near Capacity';
          const available = shelter.available_capacity;
          const occPct = Math.min(150, Math.max(0, shelter.occupancy_rate_pct || 0));

          return (
            <div
              key={shelter.shelter_id}
              className={`glass-panel p-4 rounded-xl border transition-all duration-200 ${
                isOverloaded
                  ? 'border-red-500/50 bg-gradient-to-b from-slate-900 to-red-950/30'
                  : isNear
                  ? 'border-amber-500/40 bg-slate-900/90'
                  : 'border-white/10 bg-slate-900/80 hover:border-blue-500/40'
              }`}
            >
              {/* Card Header */}
              <div className="flex items-start justify-between gap-2 pb-2.5 border-b border-white/5">
                <div>
                  <div className="flex items-center gap-1.5 mb-1">
                    <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-slate-800 text-slate-300 border border-white/10">
                      {shelter.shelter_id}
                    </span>
                    <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                      isOverloaded 
                        ? 'bg-red-500/25 text-red-300 border border-red-500/50 animate-pulse' 
                        : isNear 
                        ? 'bg-amber-500/25 text-amber-300 border border-amber-500/50' 
                        : 'bg-emerald-500/25 text-emerald-300 border border-emerald-500/50'
                    }`}>
                      {shelter.status.toUpperCase()}
                    </span>
                  </div>
                  <h3 className="text-sm font-bold text-white leading-snug">{shelter.shelter_name}</h3>
                  <span className="text-[11px] text-slate-400">{shelter.region}</span>
                </div>

                <div className="p-2 rounded-lg bg-black/40 border border-white/5 text-slate-300">
                  <Building className="w-4 h-4 text-blue-400" />
                </div>
              </div>

              {/* Exact Metrics Matching SIH Problem Statement Requirement */}
              <div className="grid grid-cols-3 gap-2 my-3 p-2.5 rounded-lg bg-black/40 border border-white/5 font-mono text-xs">
                <div>
                  <span className="text-[10px] text-slate-400 uppercase block">Capacity</span>
                  <strong className="text-white text-sm">{shelter.capacity?.toLocaleString('en-IN')}</strong>
                </div>
                <div>
                  <span className="text-[10px] text-slate-400 uppercase block">Required</span>
                  <strong className="text-amber-300 text-sm">{shelter.required_capacity?.toLocaleString('en-IN')}</strong>
                </div>
                <div>
                  <span className="text-[10px] text-slate-400 uppercase block">Available</span>
                  <strong className={`text-sm ${available < 0 ? 'text-red-400 font-bold' : 'text-emerald-400'}`}>
                    {available < 0 ? available.toLocaleString('en-IN') : `+${available.toLocaleString('en-IN')}`}
                  </strong>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2 mb-3 text-[10px] text-slate-400">
                <span>Assigned residents: <strong className="text-slate-200">{shelter.assigned_population?.toLocaleString('en-IN') || 0}</strong></span>
                <span>Projected evacuees: <strong className="text-slate-200">{shelter.evacuation_demand?.toLocaleString('en-IN') || 0}</strong></span>
              </div>

              {/* Capacity Usage Progress Bar */}
              <div className="mb-3">
                <div className="flex items-center justify-between text-[11px] text-slate-300 mb-1">
                  <span>Occupancy Load:</span>
                  <span className={`font-mono font-bold ${isOverloaded ? 'text-red-400' : 'text-slate-200'}`}>
                    {shelter.occupancy_rate_pct}%
                  </span>
                </div>
                <div className="w-full h-2.5 bg-slate-800 rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all duration-500 ${
                      isOverloaded ? 'bg-red-500' : isNear ? 'bg-amber-500' : 'bg-emerald-500'
                    }`}
                    style={{ width: `${Math.min(100, occPct)}%` }}
                  ></div>
                </div>
              </div>

              {/* Road & Facilities */}
              <div className="space-y-1.5 text-[11px] text-slate-300 pt-2 border-t border-white/5">
                <div className="flex items-center justify-between">
                  <span className="text-slate-400">Road Corridor:</span>
                  <span className={`font-semibold ${shelter.road_status?.includes('Difficult') ? 'text-amber-400' : 'text-emerald-300'}`}>
                    {shelter.road_status}
                  </span>
                </div>

                <div className="text-[10px] text-slate-400">
                  <span className="text-slate-300 font-semibold block mb-0.5">Key Facilities:</span>
                  <div className="flex flex-wrap gap-1">
                    {shelter.facilities?.map((f, i) => (
                      <span key={i} className="px-1.5 py-0.5 rounded bg-slate-800/90 text-slate-300 border border-white/5">
                        {f}
                      </span>
                    ))}
                  </div>
                </div>
              </div>

              {/* Overload Warning / Re-allocation Directive */}
              {isOverloaded && (
                <div className="mt-3 p-2 rounded bg-red-950/40 border border-red-500/30 text-[10px] text-red-300 flex items-start gap-1.5">
                  <AlertTriangle className="w-3.5 h-3.5 text-red-400 shrink-0 mt-0.5" />
                  <span>
                    <strong>OVERLOAD ALERT:</strong> Projected demand exceeds capacity by {Math.abs(available)} spaces. Alternate capacity and route safety require local verification.
                  </span>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {unassignedSettlements.length > 0 && (
        <section className="glass-panel p-4 rounded-xl border border-amber-500/30 bg-amber-950/10">
          <div className="flex items-start gap-2 mb-3">
            <AlertTriangle className="w-4 h-4 text-amber-400 mt-0.5 shrink-0" />
            <div>
              <h3 className="text-sm font-bold text-amber-200">Settlements Without a Verified Shelter Assignment</h3>
              <p className="text-[11px] text-slate-300 mt-1">
                Their estimated evacuation demand is included in totals but is not assigned to any shelter.
                Shelter proximity uses straight-line distance; routes and current access need local verification.
              </p>
            </div>
          </div>
          <div className="space-y-2">
            {unassignedSettlements.map((settlement) => (
              <div key={settlement.location_id} className="flex flex-col sm:flex-row sm:items-center justify-between gap-1 p-2 rounded-lg bg-black/30 border border-white/5">
                <div>
                  <span className="text-xs font-semibold text-white">{settlement.village_name}</span>
                  <span className="text-[10px] text-slate-400 block">{settlement.location_id} · {settlement.region}</span>
                  <span className="text-[10px] text-amber-200/80">{settlement.shelter_assignment_note}</span>
                </div>
                <div className="text-[11px] text-slate-300 sm:text-right shrink-0">
                  <div>{settlement.population?.toLocaleString('en-IN')} residents</div>
                  <div className="text-amber-200">{settlement.evacuation_demand?.toLocaleString('en-IN')} estimated evacuees</div>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
