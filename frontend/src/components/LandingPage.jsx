/**
 * TRINETRA - Master Landing Page
 * Professional AI-Powered Climate Intelligence & Multi-Hazard Disaster Simulation System
 */

import React from 'react';
import {
  Eye, Radio, ArrowRight, Play, AlertTriangle,
  Wind, Droplets, Users, Globe, CheckCircle2, ChevronRight,
  ShieldCheck, Waves, Mountain, Tornado, Compass, Shield
} from 'lucide-react';

export default function LandingPage({ onGetStarted, onViewLiveMap }) {
  return (
    <div className="min-h-screen bg-[#070D18] text-slate-100 flex flex-col font-sans select-none overflow-x-hidden">
      {/* Top Navigation */}
      <header className="h-20 px-6 lg:px-12 flex items-center justify-between border-b border-[#1E3A6E]/50 bg-[#0B1322]/85 backdrop-blur-md sticky top-0 z-40">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-blue-600/20 border border-cyan-400/50 flex items-center justify-center text-cyan-400 shadow-[0_0_15px_rgba(0,229,255,0.3)]">
            <Eye size={22} className="stroke-[2.2]" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-extrabold tracking-wider text-lg text-white font-mono">TRINETRA</span>
              <span className="w-2 h-2 rounded-full bg-cyan-400 animate-pulse"></span>
            </div>
            <p className="text-[10px] text-cyan-300 font-medium tracking-tight">Prepare • Predict • Protect</p>
          </div>
        </div>

        {/* Center Nav Links */}
        <nav className="hidden md:flex items-center gap-8 text-xs font-semibold text-slate-300">
          <a href="#about" className="hover:text-cyan-400 transition">About System</a>
          <a href="#hazards" className="hover:text-cyan-400 transition">Multi-Hazard Engine</a>
          <a href="#simulation" className="hover:text-cyan-400 transition">Geographic Simulation</a>
          <a href="#evacuation" className="hover:text-cyan-400 transition">Evacuation & Shelters</a>
        </nav>

        {/* Action CTAs */}
        <div className="flex items-center gap-3">
          <button
            onClick={onViewLiveMap}
            className="hidden sm:flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-bold text-slate-300 hover:text-white bg-[#0D172B] hover:bg-[#13223F] border border-[#1E3A6E] transition"
          >
            <Compass size={14} className="text-cyan-400" />
            <span>Live Geospatial Map</span>
          </button>
          <button
            onClick={onGetStarted}
            className="px-5 py-2.5 bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold rounded-xl shadow-[0_0_20px_rgba(37,99,235,0.4)] transition"
          >
            Sign In / Register
          </button>
        </div>
      </header>

      {/* Hero Section */}
      <main className="flex-1 flex flex-col justify-center items-center px-6 py-12 relative max-w-7xl mx-auto w-full text-center">
        {/* Subtle Background Radial Glow */}
        <div className="absolute top-1/4 w-[600px] h-[600px] bg-blue-600/10 rounded-full blur-[140px] pointer-events-none" />

        {/* Headline Badge */}
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-blue-600/15 border border-cyan-400/30 text-cyan-300 text-xs font-mono mb-6">
          <Radio size={14} className="animate-pulse text-cyan-400" />
          <span>India Multi-Hazard Operations System • SIH 2026 (PS 26191)</span>
        </div>

        <h1 className="text-4xl sm:text-6xl font-extrabold text-white tracking-tight leading-tight max-w-4xl">
          Intelligence Before Impact. <br />
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 via-blue-400 to-indigo-400">
            Protection Beyond Boundaries.
          </span>
        </h1>

        <p className="mt-4 text-slate-300 text-sm sm:text-base max-w-2xl font-normal leading-relaxed">
          AI-powered, climate-aware, geospatial multi-hazard disaster management platform providing predictive risk modeling, geographic physical simulations (Floods, Cyclones, Earthquakes, Rainfall), and safe corridor relocation for authorities and citizens.
        </p>

        {/* Hero Visual Mockup */}
        <div className="w-full max-w-4xl h-72 sm:h-96 rounded-3xl overflow-hidden relative border border-[#1E3A6E] shadow-2xl my-8 group">
          <img
            src="https://images.unsplash.com/photo-1451187580459-43490279c0fa?q=80&w=1200&auto=format&fit=crop"
            alt="TRINETRA Geospatial India Visualization"
            className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-700 brightness-90"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-[#070D18] via-transparent to-transparent" />

          {/* Floating Pill on image */}
          <div className="absolute bottom-6 left-6 right-6 flex flex-wrap items-center justify-between gap-3 bg-[#0B1322]/85 backdrop-blur-md border border-[#1E3A6E] p-4 rounded-2xl">
            <div className="text-left">
              <span className="text-xs font-bold text-white flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
                National Coverage: 73 Districts & 600,000+ Settlements
              </span>
              <p className="text-[11px] text-slate-400">Terrain Analysis • Parametric Cyclone Models • USGS Seismology • OSRM Routing</p>
            </div>

            <div className="flex items-center gap-3 font-mono text-xs">
              <span className="text-rose-400 font-bold">● Active Simulations Enabled</span>
              <span className="text-cyan-400 font-bold">Verified Relief Capacity</span>
            </div>
          </div>
        </div>

        {/* Primary CTA Buttons */}
        <div className="flex flex-col sm:flex-row items-center gap-4">
          <button
            onClick={onGetStarted}
            className="w-full sm:w-auto px-8 py-3.5 bg-blue-600 hover:bg-blue-500 text-white text-sm font-bold rounded-xl shadow-[0_0_25px_rgba(37,99,235,0.45)] transition flex items-center justify-center gap-2 group"
          >
            <span>Get Started & Choose Role</span>
            <ArrowRight size={16} className="group-hover:translate-x-1 transition" />
          </button>

          <button
            onClick={onViewLiveMap}
            className="w-full sm:w-auto px-8 py-3.5 rounded-xl border border-[#1E3A6E] hover:border-cyan-400 text-slate-200 hover:text-white bg-[#0D172B] hover:bg-[#13223F] text-sm font-bold transition flex items-center justify-center gap-2"
          >
            <Play size={15} className="text-cyan-400" />
            <span>Launch GIS Command Centre</span>
          </button>
        </div>

        {/* Hazard Engine Badges */}
        <div className="mt-12 flex flex-wrap justify-center gap-3">
          {[
            { label: 'Floods & Inundation', icon: Waves },
            { label: 'Tropical Cyclones', icon: Tornado },
            { label: 'Earthquake Intensity', icon: Globe },
            { label: 'Extreme Rainfall', icon: Droplets },
            { label: 'Slope Landslides', icon: Mountain },
            { label: 'GLOF Early Warning', icon: Shield },
            { label: 'Drought & Heatwaves', icon: AlertTriangle }
          ].map((h, i) => {
            const Icon = h.icon;
            return (
              <div key={i} className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-[#0D172B] border border-[#1E3A6E]/60 text-xs font-semibold text-slate-300">
                <Icon size={14} className="text-cyan-400" />
                <span>{h.label}</span>
              </div>
            );
          })}
        </div>
      </main>
    </div>
  );
}
