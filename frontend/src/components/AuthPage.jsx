/**
 * TRINETRA - Role Selection & Authentication Gateway
 * Role-tailored access for Citizens, Disaster Managers, Emergency Responders & Shelter Managers
 */

import React, { useState } from 'react';
import {
  Eye, User, Siren, Shield, Building, ArrowRight,
  CheckCircle2, Mail, Lock, Globe, EyeOff
} from 'lucide-react';

export default function AuthPage({ onSuccess, onBackToLanding }) {
  const [selectedRole, setSelectedRole] = useState('admin');
  const [activeTab, setActiveTab] = useState('login');
  const [email, setEmail] = useState('varshini@trinetra.gov.in');
  const [password, setPassword] = useState('password123');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);

  // Registration specific fields
  const [regName, setRegName] = useState('Varshini C.');
  const [regDistrict, setRegDistrict] = useState('Chennai');

  const roles = [
    {
      key: 'admin',
      title: 'Disaster Administrator',
      desc: 'Command Centre & Multi-Hazard Coordination',
      icon: Shield
    },
    {
      key: 'citizen',
      title: 'Citizen',
      desc: 'Monitor My Home & Safe Relocation',
      icon: User
    },
    {
      key: 'responder',
      title: 'Emergency Responder',
      desc: 'Search & Rescue Tactical Operations',
      icon: Siren
    },
    {
      key: 'shelter_manager',
      title: 'Shelter Manager',
      desc: 'Relief Capacity & Resource Triage',
      icon: Building
    }
  ];

  const handleRoleSelect = (roleKey) => {
    setSelectedRole(roleKey);
    if (roleKey === 'citizen') {
      setEmail('citizen@trinetra.gov.in');
    } else if (roleKey === 'responder') {
      setEmail('responder@trinetra.gov.in');
    } else if (roleKey === 'shelter_manager') {
      setEmail('shelter@trinetra.gov.in');
    } else {
      setEmail('varshini@trinetra.gov.in');
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (onSuccess) {
      onSuccess(selectedRole, {
        email,
        name: activeTab === 'register' ? regName : 'Varshini C.',
        district: regDistrict
      });
    }
  };

  return (
    <div className="min-h-screen bg-[#070D18] text-slate-100 flex flex-col font-sans select-none overflow-x-hidden">
      {/* Top Header */}
      <header className="h-18 px-6 lg:px-12 flex items-center justify-between border-b border-[#1E3A6E]/50 bg-[#0B1322]/85 backdrop-blur-md">
        <button onClick={onBackToLanding} className="flex items-center gap-3 group text-left">
          <div className="w-10 h-10 rounded-xl bg-blue-600/20 border border-cyan-400/50 flex items-center justify-center text-cyan-400 shadow-[0_0_15px_rgba(0,229,255,0.3)]">
            <Eye size={22} className="stroke-[2.2]" />
          </div>
          <div>
            <span className="font-extrabold tracking-wider text-base text-white font-mono group-hover:text-cyan-400 transition">
              TRINETRA
            </span>
            <p className="text-[10px] text-cyan-300 font-medium">Sign in to Continue</p>
          </div>
        </button>

        <button
          onClick={onBackToLanding}
          className="text-xs text-slate-400 hover:text-white transition"
        >
          &larr; Back to Landing Page
        </button>
      </header>

      {/* Main Grid: Left Role Picker + Right Form */}
      <main className="flex-1 max-w-6xl w-full mx-auto p-6 md:p-12 flex flex-col justify-center">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          {/* Left: Role Selection (6 cols) */}
          <div className="lg:col-span-6 space-y-4">
            <div>
              <span className="text-xs font-bold text-cyan-400 uppercase tracking-wider font-mono">
                Authentication Portal
              </span>
              <h2 className="text-2xl sm:text-3xl font-extrabold text-white mt-1">
                Choose Your Role
              </h2>
              <p className="text-xs text-slate-400 mt-1">
                Access is strictly customized: Citizens see actionable home alerts; Commanders access multi-hazard GIS and geographic simulation controls.
              </p>
            </div>

            <div className="space-y-3 pt-2">
              {roles.map((r) => {
                const Icon = r.icon;
                const isSelected = selectedRole === r.key;

                return (
                  <div
                    key={r.key}
                    onClick={() => handleRoleSelect(r.key)}
                    className={`p-4 rounded-2xl border transition-all duration-200 cursor-pointer flex items-center justify-between shadow-xl ${
                      isSelected
                        ? 'bg-blue-600/20 border-cyan-400 shadow-[0_0_20px_rgba(0,229,255,0.2)]'
                        : 'bg-[#0D172B] border-[#1E3A6E]/50 hover:bg-[#13223F]'
                    }`}
                  >
                    <div className="flex items-center gap-4">
                      <div
                        className={`w-11 h-11 rounded-xl flex items-center justify-center transition ${
                          isSelected
                            ? 'bg-blue-600 text-white shadow-lg'
                            : 'bg-[#070D18] text-slate-400'
                        }`}
                      >
                        <Icon size={20} />
                      </div>
                      <div>
                        <h4 className="font-bold text-sm text-white">{r.title}</h4>
                        <p className="text-xs text-slate-400">{r.desc}</p>
                      </div>
                    </div>
                    {isSelected && (
                      <CheckCircle2 size={18} className="text-cyan-400" />
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Right: Login & Registration Form (6 cols) */}
          <div className="lg:col-span-6 bg-[#0D172B] border border-[#1E3A6E] rounded-3xl p-6 sm:p-8 shadow-2xl">
            {/* Tabs: Login vs Register */}
            <div className="flex items-center bg-[#070D18] p-1 rounded-2xl border border-[#1E3A6E]/60 mb-6">
              <button
                type="button"
                onClick={() => setActiveTab('login')}
                className={`flex-1 py-2 text-xs font-bold rounded-xl transition ${
                  activeTab === 'login'
                    ? 'bg-blue-600 text-white shadow-md'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                Sign In
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('register')}
                className={`flex-1 py-2 text-xs font-bold rounded-xl transition ${
                  activeTab === 'register'
                    ? 'bg-blue-600 text-white shadow-md'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                Create Account
              </button>
            </div>

            <form onSubmit={handleSubmit} className="space-y-4">
              {activeTab === 'register' && (
                <>
                  <div>
                    <label className="text-xs font-semibold text-slate-300 block mb-1">Full Name</label>
                    <input
                      type="text"
                      value={regName}
                      onChange={(e) => setRegName(e.target.value)}
                      required
                      placeholder="e.g. Varshini C."
                      className="w-full bg-[#070D18] border border-[#1E3A6E] rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-400"
                    />
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-slate-300 block mb-1">Target District / Village</label>
                    <input
                      type="text"
                      value={regDistrict}
                      onChange={(e) => setRegDistrict(e.target.value)}
                      required
                      placeholder="e.g. Chennai / Chamoli"
                      className="w-full bg-[#070D18] border border-[#1E3A6E] rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-400"
                    />
                  </div>
                </>
              )}

              <div>
                <label className="text-xs font-semibold text-slate-300 block mb-1">Email Address</label>
                <div className="relative">
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                    placeholder="user@trinetra.gov.in"
                    className="w-full bg-[#070D18] border border-[#1E3A6E] rounded-xl pl-9 pr-3.5 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-400 font-mono"
                  />
                  <Mail size={15} className="absolute left-3 top-3 text-slate-500" />
                </div>
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-300 block mb-1">Password</label>
                <div className="relative">
                  <input
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                    placeholder="••••••••••••"
                    className="w-full bg-[#070D18] border border-[#1E3A6E] rounded-xl pl-9 pr-9 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-400 font-mono"
                  />
                  <Lock size={15} className="absolute left-3 top-3 text-slate-500" />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-3 text-slate-500 hover:text-white"
                  >
                    {showPassword ? <EyeOff size={15} /> : <Eye size={15} />}
                  </button>
                </div>
              </div>

              <div className="flex items-center justify-between text-xs text-slate-400 pt-1">
                <label className="flex items-center gap-2 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={rememberMe}
                    onChange={(e) => setRememberMe(e.target.checked)}
                    className="rounded bg-[#070D18] border-[#1E3A6E] text-blue-600 focus:ring-0"
                  />
                  <span>Remember session</span>
                </label>
                <a href="#forgot" className="text-cyan-400 hover:underline">Forgot password?</a>
              </div>

              <button
                type="submit"
                className="w-full py-3 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs rounded-xl shadow-[0_0_20px_rgba(37,99,235,0.4)] transition flex items-center justify-center gap-2 mt-4"
              >
                <span>{activeTab === 'login' ? `Enter as ${roles.find(r => r.key === selectedRole)?.title}` : 'Complete Registration'}</span>
                <ArrowRight size={15} />
              </button>

              <div className="pt-3 border-t border-white/10 mt-4 text-center">
                <button
                  type="button"
                  onClick={() => {
                    if (onSuccess) {
                      onSuccess(selectedRole, {
                        email: `${selectedRole}@trinetra.gov.in`,
                        name: 'Varshini C. (Command Centre)',
                        district: 'National Operations HQ'
                      });
                    }
                  }}
                  className="w-full py-2.5 bg-gradient-to-r from-cyan-600/30 to-blue-600/30 hover:from-cyan-600/50 hover:to-blue-600/50 border border-cyan-400/50 text-cyan-300 font-bold text-xs rounded-xl transition flex items-center justify-center gap-2"
                >
                  <span>🚀 Instant Demo Access (Bypass Form)</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      </main>
    </div>
  );
}
