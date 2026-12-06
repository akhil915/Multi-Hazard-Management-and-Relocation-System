/**
 * TRINETRA - Dynamic Simulation Video & Real-Time Impact Canvas
 * Provides an interactive radar/video simulation with real-time zone expansion/contraction:
 * - Red Zones (Direct Impact) expand as radius, water level, and intensity increase.
 * - Yellow Zones (Warning Buffer) expand outward.
 * - Habitations turn Red when engulfed, or return to Green when outside the radar.
 * - Time-lapse video playback (T+0h to T+24h) with animated wave propagation.
 */

import React, { useState, useEffect, useRef } from 'react';
import { 
  Play, 
  Pause, 
  RotateCcw, 
  FastForward, 
  Sliders, 
  Waves, 
  Wind, 
  AlertOctagon, 
  Users, 
  Compass, 
  ShieldAlert, 
  Activity,
  Maximize2,
  Sparkles
} from 'lucide-react';

export default function SimulationVideoPlayer({
  location = { village_name: 'Visakhapatnam', latitude: 17.6801, longitude: 83.2016 },
  onDynamicZoneChange,
  hazardType = 'cyclone'
}) {
  // Simulation Parameter Bars (Interactive Sliders)
  const [impactRadiusKm, setImpactRadiusKm] = useState(28);
  const [waterLevelM, setWaterLevelM] = useState(3.2);
  const [rainfallMm, setRainfallMm] = useState(140);
  const [evacuationFraction, setEvacuationFraction] = useState(0.40);
  const [severityMultiplier, setSeverityMultiplier] = useState(1.2);

  // Time-Lapse Video Playback State
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentHour, setCurrentHour] = useState(6); // 0 to 24 hours
  const [playbackSpeed, setPlaybackSpeed] = useState(1);
  const canvasRef = useRef(null);
  const animationFrameRef = useRef(null);

  // Derived Dynamic Zones
  // Red Zone: Core catastrophic inundation / peak wind corridor
  const dynamicRedRadiusKm = Math.round(impactRadiusKm * (waterLevelM / 3.0) * severityMultiplier);
  // Yellow Zone: Secondary impact & warning perimeter
  const dynamicYellowRadiusKm = Math.round(dynamicRedRadiusKm * 1.75);

  // Sample habitations in the local quadrant to demonstrate real-time vulnerability radar
  const mockHabitations = [
    { name: 'Coastal Sector 1', distKm: 8, angle: 45, pop: 24000 },
    { name: 'Inundation Basin A', distKm: 18, angle: 120, pop: 48000 },
    { name: 'Lowland Habitation B', distKm: 26, angle: 210, pop: 35000 },
    { name: 'Mid-Valley Ward 4', distKm: 34, angle: 290, pop: 62000 },
    { name: 'Highland Ridge Village', distKm: 46, angle: 340, pop: 18000 },
    { name: 'Safe Plateau Relocation Hub', distKm: 58, angle: 160, pop: 12000 }
  ];

  // Evaluate which habitations are currently under hazard radar
  const habitationsStatus = mockHabitations.map((h) => {
    let zone = 'green';
    if (h.distKm <= dynamicRedRadiusKm) {
      zone = 'red';
    } else if (h.distKm <= dynamicYellowRadiusKm) {
      zone = 'yellow';
    }
    return { ...h, zone };
  });

  const redZoneHabitations = habitationsStatus.filter(h => h.zone === 'red');
  const yellowZoneHabitations = habitationsStatus.filter(h => h.zone === 'yellow');
  const safeHabitations = habitationsStatus.filter(h => h.zone === 'green');

  const totalExposedPop = redZoneHabitations.reduce((acc, h) => acc + h.pop, 0) +
                         Math.round(yellowZoneHabitations.reduce((acc, h) => acc + h.pop, 0) * 0.5);
  const evacueesToMove = Math.round(totalExposedPop * evacuationFraction);

  // Broadcast dynamic changes to the parent GIS Map
  useEffect(() => {
    if (onDynamicZoneChange) {
      onDynamicZoneChange({
        redRadiusKm: dynamicRedRadiusKm,
        yellowRadiusKm: dynamicYellowRadiusKm,
        waterLevelM,
        rainfallMm,
        impactRadiusKm,
        currentHour,
        redCount: redZoneHabitations.length,
        yellowCount: yellowZoneHabitations.length
      });
    }
  }, [dynamicRedRadiusKm, dynamicYellowRadiusKm, waterLevelM, rainfallMm, currentHour]);

  // Video Time-Lapse Player Interval
  useEffect(() => {
    let interval = null;
    if (isPlaying) {
      interval = setInterval(() => {
        setCurrentHour((prev) => {
          const next = prev + 1;
          if (next > 24) {
            setIsPlaying(false);
            return 24;
          }
          // As simulation time advances, dynamically adjust intensity
          if (next <= 12) {
            // Rising surge/inundation up to peak at T+12h
            setWaterLevelM((w) => Number(Math.min(5.5, w + 0.15).toFixed(2)));
            setImpactRadiusKm((r) => Math.min(48, r + 1.2));
          } else {
            // Recession phase
            setWaterLevelM((w) => Number(Math.max(1.8, w - 0.12).toFixed(2)));
            setImpactRadiusKm((r) => Math.max(16, r - 0.8));
          }
          return next;
        });
      }, 1000 / playbackSpeed);
    }
    return () => clearInterval(interval);
  }, [isPlaying, playbackSpeed]);

  // Canvas Dynamic Video / Wave Animation Renderer
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    let angle = 0;
    let waveRadius = 0;

    const render = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      const cx = canvas.width / 2;
      const cy = canvas.height / 2;

      // Draw background tactical grid
      ctx.strokeStyle = 'rgba(6, 182, 212, 0.15)';
      ctx.lineWidth = 1;
      for (let r = 40; r <= 160; r += 40) {
        ctx.beginPath();
        ctx.arc(cx, cy, r, 0, Math.PI * 2);
        ctx.stroke();
      }

      // Draw Crosshairs
      ctx.beginPath();
      ctx.moveTo(cx, 10);
      ctx.lineTo(cx, canvas.height - 10);
      ctx.moveTo(10, cy);
      ctx.lineTo(canvas.width - 10, cy);
      ctx.stroke();

      // Scale factor: max 50km maps to ~150px
      const scale = 150 / 60;
      const redRadiusPx = dynamicRedRadiusKm * scale;
      const yellowRadiusPx = dynamicYellowRadiusKm * scale;

      // 1. Draw Expanding Yellow Zone (Buffer Radar)
      ctx.beginPath();
      ctx.arc(cx, cy, yellowRadiusPx, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(245, 158, 11, 0.14)';
      ctx.fill();
      ctx.lineWidth = 1.5;
      ctx.setLineDash([4, 4]);
      ctx.strokeStyle = '#f59e0b';
      ctx.stroke();
      ctx.setLineDash([]);

      // 2. Draw Expanding Red Zone (Catastrophic Core)
      ctx.beginPath();
      ctx.arc(cx, cy, redRadiusPx, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(239, 68, 68, 0.28)';
      ctx.fill();
      ctx.lineWidth = 2.5;
      ctx.strokeStyle = '#ef4444';
      ctx.stroke();

      // 3. Draw Animated Propagating Waves / Surge Ripples
      waveRadius = (waveRadius + 0.8) % redRadiusPx;
      ctx.beginPath();
      ctx.arc(cx, cy, waveRadius, 0, Math.PI * 2);
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.4)';
      ctx.lineWidth = 1.5;
      ctx.stroke();

      // 4. Draw Rotating Radar Sweep Line
      angle += 0.035;
      const sweepX = cx + Math.cos(angle) * yellowRadiusPx;
      const sweepY = cy + Math.sin(angle) * yellowRadiusPx;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(sweepX, sweepY);
      ctx.strokeStyle = 'rgba(34, 211, 238, 0.6)';
      ctx.lineWidth = 1.5;
      ctx.stroke();

      // 5. Draw Epicenter
      ctx.beginPath();
      ctx.arc(cx, cy, 6, 0, Math.PI * 2);
      ctx.fillStyle = '#ef4444';
      ctx.fill();
      ctx.lineWidth = 2;
      ctx.strokeStyle = '#ffffff';
      ctx.stroke();

      // 6. Draw Local Habitations on Radar
      habitationsStatus.forEach((h) => {
        const rad = (h.angle * Math.PI) / 180;
        const hx = cx + Math.cos(rad) * (h.distKm * scale);
        const hy = cy + Math.sin(rad) * (h.distKm * scale);

        ctx.beginPath();
        ctx.arc(hx, hy, 5, 0, Math.PI * 2);
        if (h.zone === 'red') {
          ctx.fillStyle = '#ef4444';
          ctx.strokeStyle = '#fca5a5';
        } else if (h.zone === 'yellow') {
          ctx.fillStyle = '#f59e0b';
          ctx.strokeStyle = '#fde68a';
        } else {
          ctx.fillStyle = '#10b981';
          ctx.strokeStyle = '#6ee7b7';
        }
        ctx.fill();
        ctx.lineWidth = 1.5;
        ctx.stroke();
      });

      animationFrameRef.current = requestAnimationFrame(render);
    };

    render();
    return () => {
      if (animationFrameRef.current) cancelAnimationFrame(animationFrameRef.current);
    };
  }, [dynamicRedRadiusKm, dynamicYellowRadiusKm]);

  return (
    <div className="glass-panel p-5 rounded-3xl border border-cyan-500/30 bg-gradient-to-br from-[#091326]/95 via-[#0A1730]/95 to-[#0D1C3D]/95 shadow-2xl space-y-4">
      {/* Title Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-white/10 pb-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-cyan-500/20 border border-cyan-400/50 flex items-center justify-center text-cyan-400 shadow-[0_0_15px_rgba(0,229,255,0.3)]">
            <Activity size={22} className="animate-pulse" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-mono font-bold tracking-wider text-cyan-400 uppercase">
                Dynamic Simulation Video & Visual Radar
              </span>
              <span className="px-1.5 py-0.5 rounded text-[10px] font-mono font-bold bg-cyan-950 text-cyan-300 border border-cyan-800">
                Live Zone Expansion
              </span>
            </div>
            <h3 className="text-sm sm:text-base font-bold text-white">
              {location.village_name || 'Targeted Location'} Multi-Hazard Propagation
            </h3>
          </div>
        </div>

        {/* Video Player Controls */}
        <div className="flex items-center gap-2 self-start sm:self-auto">
          <button
            onClick={() => setIsPlaying(!isPlaying)}
            className={`flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-bold transition shadow-lg ${
              isPlaying
                ? 'bg-amber-600 hover:bg-amber-500 text-white shadow-amber-600/30'
                : 'bg-cyan-600 hover:bg-cyan-500 text-white shadow-cyan-600/30'
            }`}
          >
            {isPlaying ? <Pause size={14} /> : <Play size={14} />}
            <span>{isPlaying ? 'Pause Video' : 'Play Video Simulation'}</span>
          </button>

          <button
            onClick={() => {
              setCurrentHour(0);
              setIsPlaying(false);
              setWaterLevelM(2.0);
              setImpactRadiusKm(20);
            }}
            className="p-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white border border-white/10 transition"
            title="Reset Simulation"
          >
            <RotateCcw size={14} />
          </button>

          <button
            onClick={() => setPlaybackSpeed((s) => (s === 1 ? 2 : s === 2 ? 4 : 1))}
            className="px-2.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-mono font-bold text-cyan-300 border border-white/10 transition"
          >
            {playbackSpeed}x
          </button>
        </div>
      </div>

      {/* Main Grid: Left Radar Video Canvas + Right Interactive Sliders */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-center">
        {/* Left: Video Radar Animation Screen (5 cols) */}
        <div className="lg:col-span-5 flex flex-col items-center justify-center p-4 rounded-2xl bg-black/50 border border-white/10 relative overflow-hidden">
          <div className="absolute top-3 left-3 text-[10px] font-mono text-cyan-400 flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-cyan-400 animate-ping"></span>
            RADAR PROPAGATION: T+{currentHour}h:00
          </div>

          <div className="absolute top-3 right-3 text-[10px] font-mono text-slate-400">
            {dynamicRedRadiusKm} km RED ZONE
          </div>

          {/* Canvas Render */}
          <canvas
            ref={canvasRef}
            width={340}
            height={320}
            className="w-full max-w-[340px] aspect-square"
          />

          {/* Mini Legend Below Radar */}
          <div className="flex items-center justify-between w-full text-[10px] font-mono text-slate-300 pt-2 border-t border-white/10">
            <span className="flex items-center gap-1 text-red-400">
              <span className="w-2 h-2 rounded-full bg-red-500"></span> Red Zone ({dynamicRedRadiusKm} km)
            </span>
            <span className="flex items-center gap-1 text-amber-400">
              <span className="w-2 h-2 rounded-full bg-amber-500"></span> Yellow Zone ({dynamicYellowRadiusKm} km)
            </span>
            <span className="flex items-center gap-1 text-emerald-400">
              <span className="w-2 h-2 rounded-full bg-emerald-500"></span> Safe Relocation
            </span>
          </div>
        </div>

        {/* Right: Interactive Parameter Sliders & Live Impact (7 cols) */}
        <div className="lg:col-span-7 space-y-4">
          <div className="text-xs text-slate-300 leading-relaxed font-sans">
            Adjust the impact bars to observe <strong className="text-red-400">Red Zones expanding</strong> and swallowing habitations, or contracting as conditions stabilize.
          </div>

          {/* Sliders Grid */}
          <div className="space-y-3.5 bg-slate-900/60 p-4 rounded-2xl border border-white/10">
            {/* Slider 1: Impact Radius */}
            <div>
              <div className="flex items-center justify-between text-xs font-mono mb-1">
                <span className="text-slate-300 flex items-center gap-1.5 font-bold">
                  <Compass size={13} className="text-cyan-400" />
                  Hazard Impact Radius:
                </span>
                <span className="text-cyan-300 font-bold">{impactRadiusKm} km</span>
              </div>
              <input
                type="range"
                min="10"
                max="50"
                step="1"
                value={impactRadiusKm}
                onChange={(e) => setImpactRadiusKm(Number(e.target.value))}
                className="w-full accent-cyan-500 cursor-pointer"
              />
              <div className="flex justify-between text-[10px] text-slate-500 font-mono">
                <span>10 km (Localized)</span>
                <span>30 km (Moderate)</span>
                <span>50 km (Regional Crisis)</span>
              </div>
            </div>

            {/* Slider 2: Water Level / Climatic Surge */}
            <div>
              <div className="flex items-center justify-between text-xs font-mono mb-1">
                <span className="text-slate-300 flex items-center gap-1.5 font-bold">
                  <Waves size={13} className="text-blue-400" />
                  Water Level / Storm Surge:
                </span>
                <span className="text-blue-300 font-bold">{waterLevelM} m</span>
              </div>
              <input
                type="range"
                min="1.0"
                max="6.0"
                step="0.1"
                value={waterLevelM}
                onChange={(e) => setWaterLevelM(Number(e.target.value))}
                className="w-full accent-blue-500 cursor-pointer"
              />
              <div className="flex justify-between text-[10px] text-slate-500 font-mono">
                <span>1.0m (Watch Level)</span>
                <span>3.5m (Severe Inundation)</span>
                <span>6.0m (Catastrophic Breach)</span>
              </div>
            </div>

            {/* Slider 3: Rainfall / Climatic Conditions */}
            <div>
              <div className="flex items-center justify-between text-xs font-mono mb-1">
                <span className="text-slate-300 flex items-center gap-1.5 font-bold">
                  <Wind size={13} className="text-teal-400" />
                  Rainfall / Atmospheric Gale:
                </span>
                <span className="text-teal-300 font-bold">{rainfallMm} mm/h</span>
              </div>
              <input
                type="range"
                min="50"
                max="300"
                step="10"
                value={rainfallMm}
                onChange={(e) => setRainfallMm(Number(e.target.value))}
                className="w-full accent-teal-500 cursor-pointer"
              />
              <div className="flex justify-between text-[10px] text-slate-500 font-mono">
                <span>50 mm (Advisory)</span>
                <span>150 mm (Heavy Cloudburst)</span>
                <span>300 mm (Flash Extreme)</span>
              </div>
            </div>

            {/* Slider 4: Evacuation Fraction */}
            <div>
              <div className="flex items-center justify-between text-xs font-mono mb-1">
                <span className="text-slate-300 flex items-center gap-1.5 font-bold">
                  <Users size={13} className="text-purple-400" />
                  Evacuation Order Fraction:
                </span>
                <span className="text-purple-300 font-bold">{Math.round(evacuationFraction * 100)}%</span>
              </div>
              <input
                type="range"
                min="0.10"
                max="0.90"
                step="0.05"
                value={evacuationFraction}
                onChange={(e) => setEvacuationFraction(Number(e.target.value))}
                className="w-full accent-purple-500 cursor-pointer"
              />
            </div>
          </div>

          {/* Real-Time Visionary Impact Cards */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 font-mono text-xs">
            <div className="p-2.5 rounded-xl border border-red-500/40 bg-red-950/25">
              <span className="text-[10px] text-red-300 uppercase block font-semibold">🔴 Red Zone Radius</span>
              <span className="text-base font-black text-white">{dynamicRedRadiusKm} km</span>
              <span className="text-[9px] text-red-300 block">{redZoneHabitations.length} settlements trapped</span>
            </div>

            <div className="p-2.5 rounded-xl border border-amber-500/40 bg-amber-950/25">
              <span className="text-[10px] text-amber-300 uppercase block font-semibold">🟡 Yellow Zone</span>
              <span className="text-base font-black text-white">{dynamicYellowRadiusKm} km</span>
              <span className="text-[9px] text-amber-300 block">{yellowZoneHabitations.length} buffer wards</span>
            </div>

            <div className="p-2.5 rounded-xl border border-emerald-500/40 bg-emerald-950/25">
              <span className="text-[10px] text-emerald-300 uppercase block font-semibold">🟢 Safe Outer Hubs</span>
              <span className="text-base font-black text-white">{safeHabitations.length} Hubs</span>
              <span className="text-[9px] text-emerald-300 block">Outside hazard radar</span>
            </div>

            <div className="p-2.5 rounded-xl border border-blue-500/40 bg-blue-950/25">
              <span className="text-[10px] text-blue-300 uppercase block font-semibold">🚨 Evacuees to Move</span>
              <span className="text-base font-black text-white">{evacueesToMove.toLocaleString('en-IN')}</span>
              <span className="text-[9px] text-blue-300 block">Targeting shelters</span>
            </div>
          </div>
        </div>
      </div>

      {/* Video Progress Scrubber Bar */}
      <div className="bg-slate-900/80 p-3 rounded-2xl border border-white/10 flex items-center gap-3">
        <span className="text-[11px] font-mono text-cyan-400 font-bold shrink-0">
          Timeline: T+{currentHour}h:00
        </span>
        <input
          type="range"
          min="0"
          max="24"
          step="1"
          value={currentHour}
          onChange={(e) => setCurrentHour(Number(e.target.value))}
          className="w-full accent-cyan-500 cursor-pointer"
        />
        <span className="text-[11px] font-mono text-slate-400 shrink-0">
          {currentHour <= 6 ? 'Phase 1: Inception' : currentHour <= 14 ? 'Phase 2: Peak Red Zone' : 'Phase 3: Stabilization'}
        </span>
      </div>
    </div>
  );
}
