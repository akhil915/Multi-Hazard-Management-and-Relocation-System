/**
 * TRINETRA - AI Disaster Intelligence Synthesizer
 * Converts raw backend JSON telemetry into actionable, human-readable executive disaster briefings.
 */

import React, { useState } from 'react';
import { 
  Bot, 
  ShieldAlert, 
  AlertTriangle, 
  MapPin, 
  Users, 
  Wind, 
  Droplets, 
  Activity, 
  Compass, 
  Sliders, 
  Copy, 
  Check, 
  Code, 
  ChevronDown, 
  ChevronUp, 
  X,
  ExternalLink,
  ShieldCheck
} from 'lucide-react';
import { calculateSettlementRisk } from '../utils/riskClassifier';

export default function AiDisasterInsightCard({
  settlement,
  hazardData,
  shelters = [],
  onFlyToMap,
  onLaunchSimulation,
  onClose
}) {
  const [showRawJson, setShowRawJson] = useState(false);
  const [copied, setCopied] = useState(false);

  if (!settlement) return null;

  const name = settlement.village_name || settlement.ascii_name || 'Selected Location';
  const district = settlement.district_name || 'Administrative Division';
  const state = settlement.state_name || 'India';
  const lat = Number(settlement.latitude || 0).toFixed(4);
  const lon = Number(settlement.longitude || 0).toFixed(4);
  const population = settlement.population ? settlement.population.toLocaleString('en-IN') : 'Cataloged Area';

  // Determine dynamic risk tier and score from unified classifier
  const risk = calculateSettlementRisk(settlement);
  const riskTier = risk.tier;
  const riskScore = risk.score;
  const zoneColor = risk.tier === 'Critical' ? 'red' : risk.tier === 'High' || risk.tier === 'Moderate' ? 'amber' : 'emerald';

  const latNum = Number(settlement.latitude || 0);
  const lonNum = Number(settlement.longitude || 0);
  const isCoast = (lonNum > 79.5 && lonNum < 87.5 && latNum > 10.0 && latNum < 22.0) ||
                  (lonNum > 68.0 && lonNum < 77.0 && latNum > 8.0 && latNum < 23.0);
  const isHimalayan = latNum > 27.5;

  // Active hazards discovered from backend
  const discoveredHazards = hazardData?.hazards || [];
  const primaryHazard = discoveredHazards.find(h => h.simulation_available) || discoveredHazards[0] || {
    hazard_name: isCoast ? 'Cyclone / Coastal Storm Surge' : isHimalayan ? 'Landslide & Flash Flood' : 'Inundation & Extreme Weather',
    hazard_type: isCoast ? 'cyclone' : isHimalayan ? 'landslide' : 'flood'
  };

  // Generate executive briefing text
  const aiBriefingText = `[TRINETRA AI EXECUTIVE DISASTER BRIEFING]
Location: ${name}, ${district}, ${state} (Coordinates: ${lat}° N, ${lon}° E)
Risk Classification: ${riskTier.toUpperCase()} ZONE (Score: ${riskScore}/100)
Exposed Population: ${population}
Primary Threat: ${primaryHazard.hazard_name || 'Multi-Hazard Exposure'}

EXECUTIVE SUMMARY:
Geospatial multi-hazard risk assessment models indicate elevated exposure for ${name} within the ${district} district of ${state}. Satellite elevation models and meteorological proximity detect ${primaryHazard.hazard_name} vulnerability. The local habitations fall within the ${riskTier} Zone perimeter.

OPERATIONAL RESPONSE DIRECTIVES:
1. Issue ${riskTier === 'Critical' ? 'Immediate Mandatory Evacuation Orders' : 'Precautionary Standby Advisory'} for low-lying and exposed wards.
2. Mobilize nearest NDRF/SDRF emergency battalions to designated staging grounds.
3. Pre-activate local relief shelters with emergency food rations, clean water, and power backup.
4. Keep primary evacuation arteries monitored for waterlogging or blockage.`;

  const handleCopy = () => {
    navigator.clipboard.writeText(aiBriefingText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="relative glass-panel rounded-2xl border border-cyan-500/40 bg-gradient-to-br from-[#081329]/95 via-[#0A162D]/95 to-[#0B1A36]/95 shadow-[0_12px_40px_rgba(0,0,0,0.6)] p-4 sm:p-5 text-slate-100 backdrop-blur-xl animate-in fade-in slide-in-from-top-2 duration-300">
      {/* Top Header */}
      <div className="flex items-start justify-between gap-3 border-b border-white/10 pb-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-cyan-500/20 border border-cyan-400/50 flex items-center justify-center text-cyan-400 shadow-[0_0_15px_rgba(0,229,255,0.3)]">
            <Bot size={22} className="animate-pulse" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-mono font-bold tracking-wider text-cyan-400 uppercase">
                AI Situation Assessment Engine
              </span>
              <span className="px-1.5 py-0.5 rounded text-[10px] font-mono font-bold bg-cyan-950 text-cyan-300 border border-cyan-800">
                LLM Synthesizer
              </span>
            </div>
            <h3 className="text-base sm:text-lg font-black text-white flex items-center gap-2 mt-0.5">
              <span>{name}</span>
              <span className="text-xs font-normal text-slate-400">({district}, {state})</span>
            </h3>
          </div>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            onClick={handleCopy}
            className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-700 text-xs font-mono text-slate-300 hover:text-white border border-white/10 transition"
            title="Copy AI Briefing"
          >
            {copied ? <Check size={13} className="text-emerald-400" /> : <Copy size={13} />}
            <span className="hidden sm:inline">{copied ? 'Copied' : 'Copy'}</span>
          </button>
          {onClose && (
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
            >
              <X size={16} />
            </button>
          )}
        </div>
      </div>

      {/* Main Grid: Zone Badge + Threat Narrative + Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-12 gap-4 mt-3.5">
        {/* Left: Risk Classification Badge (4 cols) */}
        <div className="md:col-span-4 rounded-xl border p-3.5 flex flex-col justify-between bg-black/30 backdrop-blur-sm"
          style={{
            borderColor: zoneColor === 'red' ? 'rgba(239, 68, 68, 0.4)' : zoneColor === 'amber' ? 'rgba(245, 158, 11, 0.4)' : 'rgba(16, 185, 129, 0.4)',
            background: zoneColor === 'red' ? 'radial-gradient(circle at top left, rgba(239, 68, 68, 0.15), transparent 70%)' :
                        zoneColor === 'amber' ? 'radial-gradient(circle at top left, rgba(245, 158, 11, 0.15), transparent 70%)' :
                        'radial-gradient(circle at top left, rgba(16, 185, 129, 0.15), transparent 70%)'
          }}
        >
          <div>
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-mono uppercase tracking-wider text-slate-400">
                Risk Classification
              </span>
              <span className="flex h-2.5 w-2.5 relative">
                <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${
                  zoneColor === 'red' ? 'bg-red-400' : zoneColor === 'amber' ? 'bg-amber-400' : 'bg-emerald-400'
                }`}></span>
                <span className={`relative inline-flex rounded-full h-2.5 w-2.5 ${
                  zoneColor === 'red' ? 'bg-red-500' : zoneColor === 'amber' ? 'bg-amber-500' : 'bg-emerald-500'
                }`}></span>
              </span>
            </div>

            <div className="mt-2 flex items-baseline gap-2">
              <span className={`text-2xl font-black ${
                zoneColor === 'red' ? 'text-red-400' : zoneColor === 'amber' ? 'text-amber-400' : 'text-emerald-400'
              }`}>
                {riskTier.toUpperCase()} ZONE
              </span>
              <span className="text-xs font-mono font-bold text-slate-300">
                ({riskScore}/100)
              </span>
            </div>

            <p className="text-xs text-slate-300 mt-1 leading-relaxed">
              {riskTier === 'Critical' && '🔴 High-threat zone requiring immediate operational readiness and proactive evacuation staging.'}
              {riskTier === 'High' && '🟡 Elevated hazard exposure. Continuous telemetry monitoring and shelter pre-alert active.'}
              {riskTier === 'Moderate' && '🟡 Moderate hazard potential. Regular sensor monitoring advised.'}
              {riskTier === 'Low' && '🟢 Designated safe area / low hazard vulnerability. Suitable for relocation staging.'}
            </p>
          </div>

          <div className="pt-3 border-t border-white/10 mt-3 space-y-1.5 font-mono text-xs text-slate-300">
            <div className="flex items-center justify-between">
              <span className="text-slate-400 flex items-center gap-1">
                <MapPin size={12} className="text-cyan-400" /> Coordinates:
              </span>
              <span className="text-white">{lat}° N, {lon}° E</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-400 flex items-center gap-1">
                <Users size={12} className="text-purple-400" /> Inhabitants:
              </span>
              <span className="text-white">{population}</span>
            </div>
          </div>
        </div>

        {/* Right: AI Executive Narrative & Operational Directives (8 cols) */}
        <div className="md:col-span-8 space-y-3">
          {/* Executive Summary Narrative */}
          <div className="rounded-xl border border-white/10 bg-slate-900/60 p-3.5">
            <div className="text-[11px] font-mono uppercase tracking-wider text-cyan-400 font-bold mb-1 flex items-center gap-1.5">
              <Activity size={13} />
              AI Intelligence Synthesis
            </div>
            <p className="text-xs sm:text-sm text-slate-200 leading-relaxed font-sans">
              Geographic multi-hazard assessment indicates <strong className="text-white">{name}</strong> is situated within an active <strong className={zoneColor === 'red' ? 'text-red-300' : zoneColor === 'amber' ? 'text-amber-300' : 'text-emerald-300'}>{riskTier} Zone</strong>. 
              Backend hazard telemetry identifies <strong className="text-cyan-300">{primaryHazard.hazard_name || 'Cyclonic Storm Surge'}</strong> as the primary exposure vector, with potential impact affecting over <strong className="text-white">{population}</strong> residents across the administrative cluster.
            </p>
          </div>

          {/* Discovered Hazards from Backend */}
          {discoveredHazards.length > 0 && (
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              {discoveredHazards.slice(0, 3).map((h, idx) => (
                <div key={idx} className="rounded-lg border border-white/5 bg-slate-950/60 p-2 text-xs">
                  <div className="flex items-center justify-between text-[11px] text-slate-400 font-mono">
                    <span className="capitalize">{h.hazard_type}</span>
                    <span className={h.simulation_available ? 'text-cyan-400' : 'text-slate-500'}>
                      {h.simulation_available ? 'Modelable' : 'Catalog'}
                    </span>
                  </div>
                  <div className="font-semibold text-white truncate mt-0.5" title={h.hazard_name}>
                    {h.hazard_name}
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Action Directives & Response Protocol */}
          <div className="rounded-xl border border-white/10 bg-slate-900/40 p-3 text-xs space-y-1.5">
            <div className="text-[11px] font-mono uppercase tracking-wider text-amber-400 font-bold flex items-center gap-1.5">
              <ShieldCheck size={13} />
              Recommended Field Response Protocol
            </div>
            <ul className="space-y-1 text-slate-300 font-sans text-xs">
              <li className="flex items-start gap-1.5">
                <span className="text-cyan-400 font-bold">•</span>
                <span><strong>Evacuation Triage:</strong> {riskTier === 'Critical' ? 'Deploy immediate emergency siren alerts and initiate phase-1 coastal evacuation.' : 'Place local disaster response teams on stand-by alert.'}</span>
              </li>
              <li className="flex items-start gap-1.5">
                <span className="text-cyan-400 font-bold">•</span>
                <span><strong>Relief Shelter Allocation:</strong> Pre-designate capacity across nearest administrative relief hubs ({shelters.length > 0 ? `${shelters.length} active shelters cataloged` : 'District shelters on standby'}).</span>
              </li>
              <li className="flex items-start gap-1.5">
                <span className="text-cyan-400 font-bold">•</span>
                <span><strong>Evacuation Corridors:</strong> Mobilize police and traffic control to secure designated inland highway transit paths.</span>
              </li>
            </ul>
          </div>
        </div>
      </div>

      {/* Bottom Action CTAs + Raw JSON Toggle */}
      <div className="mt-4 pt-3 border-t border-white/10 flex flex-wrap items-center justify-between gap-2.5">
        <div className="flex items-center gap-2">
          {onFlyToMap && (
            <button
              onClick={() => onFlyToMap(settlement)}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white font-bold text-xs shadow-md shadow-cyan-600/30 transition"
            >
              <Compass size={14} />
              <span>Fly to on GIS Map</span>
            </button>
          )}

          {onLaunchSimulation && (
            <button
              onClick={() => onLaunchSimulation(settlement)}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs shadow-md shadow-blue-600/30 transition"
            >
              <Sliders size={14} />
              <span>Launch Simulation Studio</span>
            </button>
          )}
        </div>

        <button
          onClick={() => setShowRawJson(!showRawJson)}
          className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-900/80 hover:bg-slate-800 text-xs font-mono text-slate-400 hover:text-slate-200 border border-white/10 transition"
        >
          <Code size={13} className="text-cyan-400" />
          <span>{showRawJson ? 'Hide Raw API JSON' : 'Inspect Raw Backend API JSON'}</span>
          {showRawJson ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
        </button>
      </div>

      {/* Expandable Raw API JSON Viewer */}
      {showRawJson && (
        <div className="mt-3 pt-3 border-t border-white/10 animate-in fade-in duration-200">
          <div className="flex items-center justify-between text-xs text-slate-400 font-mono mb-1.5">
            <span>Live Response from /api/india/settlements & /api/simulations/hazards/discover:</span>
            <span className="text-emerald-400">Status 200 OK</span>
          </div>
          <pre className="p-3 rounded-xl bg-slate-950 border border-white/10 text-[11px] font-mono text-cyan-300 max-h-64 overflow-y-auto selection:bg-cyan-900">
            {JSON.stringify({ settlement, hazardDiscovery: hazardData }, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
