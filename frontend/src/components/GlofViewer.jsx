import React from 'react';
import { 
  Mountain, 
  Layers, 
  Activity, 
  Eye, 
  AlertTriangle, 
  Radio, 
  Users, 
  Compass, 
  ShieldCheck,
  TrendingUp
} from 'lucide-react';

export default function GlofViewer({ lakes = [], onSelectLake }) {
  return (
    <div className="space-y-6">
      {/* GLOF Overview Hero */}
      <div className="glass-panel p-5 rounded-2xl border border-white/10">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="text-xs font-bold px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 flex items-center gap-1">
                <Mountain className="w-3.5 h-3.5 text-cyan-400" />
                SIH26191 FUTURE-READY EXTENSION
              </span>
              <span className="text-xs text-slate-400 font-mono">
                Glacial Lake Outburst Flood (GLOF) Module
              </span>
            </div>
            <h2 className="text-xl font-bold text-white tracking-tight">
              High-Altitude Glacial Lake Inventory & Downstream Vulnerability
            </h2>
            <p className="text-xs text-slate-300 max-w-2xl mt-1">
              Architectural demonstration for multi-hazard expansion: Tracking high-altitude moraine-dammed glacial lakes, 
              satellite expansion rates, and downstream habitation cascade risks across the Himalayas.
            </p>
          </div>

          <div className="glass-card px-4 py-2.5 rounded-xl border border-cyan-500/30 text-right">
            <span className="text-[10px] uppercase text-cyan-300 font-bold block">Monitored Lakes</span>
            <span className="text-xl font-black text-white font-mono">{lakes.length} High-Risk Basins</span>
          </div>
        </div>

        {/* Methodology Notice matching SIH instructions */}
        <div className="mt-4 p-3 rounded-xl bg-slate-900/90 border border-white/5 text-xs text-slate-300 flex items-start gap-2">
          <ShieldCheck className="w-4 h-4 text-cyan-400 shrink-0 mt-0.5" />
          <div>
            <strong className="text-white">Architecture Notice:</strong> This prototype showcases the structural schema 
            and downstream vulnerability linkage for GLOF monitoring. The future full module will assimilate multi-spectral 
            satellite imagery (Sentinel-2 / Landsat-8), high-resolution DEMs, and automated lake perimeter segmentation.
          </div>
        </div>
      </div>

      {/* Glacial Lakes Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {lakes.map((lake) => {
          const isCrit = lake.hazard_level === 'Critical';

          return (
            <div
              key={lake.glacial_lake_id}
              className={`glass-panel p-4 rounded-xl border transition-all duration-200 ${
                isCrit 
                  ? 'border-cyan-500/50 bg-gradient-to-b from-slate-900 to-cyan-950/20 shadow-lg shadow-cyan-950/40' 
                  : 'border-white/10 bg-slate-900/80 hover:border-cyan-500/30'
              }`}
            >
              <div className="flex items-start justify-between gap-2 pb-2.5 border-b border-white/5">
                <div>
                  <div className="flex items-center gap-1.5 mb-1">
                    <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-slate-800 text-slate-300 border border-white/10">
                      {lake.glacial_lake_id}
                    </span>
                    <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                      isCrit 
                        ? 'bg-red-500/20 text-red-300 border border-red-500/40 animate-pulse' 
                        : 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                    }`}>
                      {lake.hazard_level.toUpperCase()}
                    </span>
                  </div>
                  <h3 className="text-sm font-bold text-white leading-snug">{lake.lake_name}</h3>
                  <span className="text-[11px] text-slate-400">{lake.region}</span>
                </div>

                <div className="p-2 rounded-lg bg-cyan-950/40 border border-cyan-500/20 text-cyan-300">
                  <Mountain className="w-4 h-4" />
                </div>
              </div>

              {/* Lake Telemetry Metrics */}
              <div className="grid grid-cols-3 gap-2 my-3 p-2.5 rounded-lg bg-black/40 border border-white/5 font-mono text-xs">
                <div>
                  <span className="text-[10px] text-slate-400 uppercase block">Lake Area</span>
                  <strong className="text-white">{lake.lake_area_sq_km} km²</strong>
                </div>
                <div>
                  <span className="text-[10px] text-slate-400 uppercase block">Elevation</span>
                  <strong className="text-cyan-300">{lake.elevation_m} m</strong>
                </div>
                <div>
                  <span className="text-[10px] text-slate-400 uppercase block">Expansion</span>
                  <strong className="text-amber-400">+{lake.expansion_rate_pct_yr}% / yr</strong>
                </div>
              </div>

              <p className="text-[11px] text-slate-300 leading-snug mb-3">
                {lake.description}
              </p>

              <div className="space-y-1.5 text-[11px] text-slate-300 pt-2 border-t border-white/5">
                <div className="flex items-center justify-between">
                  <span className="text-slate-400">Moraine Dam Status:</span>
                  <span className={`font-semibold ${isCrit ? 'text-red-400' : 'text-amber-300'}`}>
                    {lake.moraine_stability}
                  </span>
                </div>

                <div className="flex items-center justify-between">
                  <span className="text-slate-400">Downstream Pop. at Risk:</span>
                  <span className="font-mono font-bold text-white">
                    {lake.downstream_population?.toLocaleString('en-IN')} citizens
                  </span>
                </div>

                <div className="flex items-center justify-between text-[10px]">
                  <span className="text-slate-400">Monitoring System:</span>
                  <span className="text-cyan-300 font-mono flex items-center gap-1">
                    <Radio className="w-2.5 h-2.5 animate-pulse text-cyan-400" />
                    {lake.monitored_status}
                  </span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
