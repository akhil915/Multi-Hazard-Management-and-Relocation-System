import React, { useState, useEffect } from 'react';
import { 
  ShieldAlert, 
  Map, 
  Home, 
  Sliders, 
  BarChart3, 
  Mountain, 
  Activity, 
  Radio, 
  Clock, 
  Layers, 
  User, 
  LogOut, 
  Sparkles,
  LayoutDashboard,
  Search
} from 'lucide-react';

export default function Navbar({ 
  activeTab, 
  setActiveTab, 
  criticalCount = 0,
  currentUser = { name: 'Varshini C.', role: 'admin' },
  onOpenAuth
}) {
  const [timeStr, setTimeStr] = useState('');

  useEffect(() => {
    const updateTime = () => {
      const now = new Date();
      setTimeStr(now.toLocaleTimeString('en-IN', { hour12: false }) + ' IST');
    };
    updateTime();
    const interval = setInterval(updateTime, 1000);
    return () => clearInterval(interval);
  }, []);

  const navItems = [
    { id: 'dashboard', label: 'Executive Dashboard', icon: LayoutDashboard },
    { id: 'search', label: 'Search & Assess', icon: Search, badge: 'All-India' },
    { id: 'map', label: 'GIS Command Map', icon: Map, badge: 'Live Zones' },
    { id: 'simulation', label: 'Disaster Simulation', icon: Sliders, badge: 'Physics' },
    { id: 'relocation', label: 'Relocation & Shelters', icon: Home },
    { id: 'simulate', label: 'What-If Scenarios', icon: Activity },
    { id: 'analytics', label: 'Risk Analytics', icon: BarChart3 },
    { id: 'glof', label: 'GLOF Early Warning', icon: Mountain },
    { id: 'alerts', label: 'Alerts Feed', icon: Radio },
  ];

  const roleLabels = {
    admin: 'Disaster Administrator',
    citizen: 'Citizen Portal',
    responder: 'Emergency Responder',
    shelter_manager: 'Shelter Manager'
  };

  return (
    <header className="sticky top-0 z-50 glass-panel border-b border-white/10 px-4 py-2.5 backdrop-blur-xl bg-[#070b14]/90">
      <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-2.5">
        {/* Brand & Project Identification */}
        <div className="flex items-center space-x-3 w-full md:w-auto justify-between md:justify-start">
          <div 
            onClick={() => setActiveTab('dashboard')} 
            className="flex items-center space-x-2.5 cursor-pointer group"
          >
            <div className="relative flex items-center justify-center w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-600 to-blue-700 shadow-lg shadow-cyan-600/30 group-hover:scale-105 transition">
              <ShieldAlert className="w-5 h-5 text-white" />
              <span className="absolute -top-1 -right-1 flex h-3 w-3">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-cyan-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-3 w-3 bg-cyan-500"></span>
              </span>
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-lg font-black tracking-tight text-white flex items-center gap-1.5 font-mono">
                  <span className="text-cyan-400">TRINETRA</span>
                  <span className="text-xs font-normal text-slate-400 hidden sm:inline font-sans">
                    | Multi-Hazard Simulation & DSS
                  </span>
                </h1>
                <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 flex items-center gap-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
                  Active
                </span>
              </div>
            </div>
          </div>

          <div className="md:hidden flex items-center text-xs font-mono text-slate-400 bg-slate-900/80 px-2 py-1 rounded border border-white/5">
            <Clock className="w-3 h-3 mr-1 text-cyan-400" />
            {timeStr}
          </div>
        </div>

        {/* Navigation Tabs */}
        <nav className="flex items-center gap-1 overflow-x-auto w-full md:w-auto pb-1 md:pb-0 scrollbar-none">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all duration-150 whitespace-nowrap relative ${
                  isActive
                    ? 'bg-cyan-600 text-white shadow-md shadow-cyan-600/30 border border-cyan-400/50 font-bold'
                    : 'text-slate-300 hover:text-white hover:bg-slate-800/70 border border-transparent'
                }`}
              >
                <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-white' : 'text-slate-400'}`} />
                <span>{item.label}</span>
                {item.badge && (
                  <span className={`text-[9px] px-1 py-0.2 rounded font-mono ${
                    isActive ? 'bg-cyan-800 text-cyan-100 font-bold' : 'bg-slate-800 text-slate-300'
                  }`}>
                    {item.badge}
                  </span>
                )}
                {item.id === 'map' && criticalCount > 0 && (
                  <span className="bg-red-500 text-white text-[10px] font-bold px-1.5 py-0.2 rounded-full">
                    {criticalCount}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* User Role Badge, IST Clock & Sign In/Out Controls */}
        <div className="hidden lg:flex items-center space-x-2.5 text-xs">
          {/* User Role Badge */}
          {currentUser && (
            <div className="flex items-center gap-2 px-2.5 py-1 rounded-xl bg-slate-900/80 border border-cyan-500/30">
              <User size={13} className="text-cyan-400" />
              <div className="flex flex-col text-left">
                <span className="text-[11px] font-bold text-white leading-tight">
                  {currentUser.name || 'Varshini C.'}
                </span>
                <span className="text-[9px] font-mono text-cyan-300">
                  {roleLabels[currentUser.role] || 'Administrator'}
                </span>
              </div>
              {onOpenAuth && (
                <button
                  onClick={onOpenAuth}
                  className="ml-1 text-[10px] text-slate-400 hover:text-cyan-300 transition"
                  title="Switch Role or Log Out"
                >
                  <LogOut size={12} />
                </button>
              )}
            </div>
          )}

          {/* Clock */}
          <div className="flex items-center space-x-1 text-slate-300 bg-slate-900/80 px-2 py-1 rounded-lg border border-white/10 font-mono text-[11px]">
            <Clock className="w-3 h-3 text-cyan-400" />
            <span>{timeStr}</span>
          </div>
        </div>
      </div>
    </header>
  );
}
