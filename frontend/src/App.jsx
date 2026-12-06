import React, { useState, useEffect, useCallback, useRef } from 'react';
import Navbar from './components/Navbar';
import StatCards from './components/StatCards';
import GisMap from './components/GisMap';
import LocationDrawer from './components/LocationDrawer';
import GeographicSimulationPanel from './components/GeographicSimulationPanel';
import WhatIfSimulator from './components/WhatIfSimulator';
import CarryingCapacity from './components/CarryingCapacity';
import RelocationMatrix from './components/RelocationMatrix';
import AnalyticsCharts from './components/AnalyticsCharts';
import AlertsFeed from './components/AlertsFeed';
import GlofViewer from './components/GlofViewer';
import AuthPage from './components/AuthPage';
import AiDisasterInsightCard from './components/AiDisasterInsightCard';
import SafeZoneShelterSearch from './components/SafeZoneShelterSearch';
import SimulationVideoPlayer from './components/SimulationVideoPlayer';
import LocationSearchTriage from './components/LocationSearchTriage';

import { 
  getDashboardSummary, 
  getLocations, 
  getLocationById, 
  getIndiaCoverage,
  getIndiaSettlements,
  getIndiaSettlementById,
  getIndiaBoundaries,
  getRiverNetwork, 
  getShelterCapacitySummary, 
  getAlerts, 
  getGlofLakes,
  discoverLocationHazards,
  searchLocationsUnified
} from './services/api';

import { 
  RefreshCw, 
  Layers, 
  AlertTriangle, 
  Sliders, 
  Info, 
  Radio, 
  ShieldAlert,
  ExternalLink,
  Search,
  Sparkles,
  Compass,
  MapPin,
  Bot
} from 'lucide-react';

export default function App() {
  // Authentication & Role State - null by default to show Login Gateway as requested
  const [currentUser, setCurrentUser] = useState(() => {
    try {
      const saved = sessionStorage.getItem('trinetra_user');
      return saved ? JSON.parse(saved) : null;
    } catch (e) {
      return null;
    }
  });
  const [isAuthOpen, setIsAuthOpen] = useState(false);

  // Active Navigation Tab: 'dashboard' is primary executive overview
  const [activeTab, setActiveTab] = useState('dashboard'); // 'dashboard', 'map', 'simulation', 'relocation', 'simulate', 'analytics', 'glof', 'alerts'
  
  // Core Telemetry State
  const [summary, setSummary] = useState(null);
  const [locations, setLocations] = useState([]);
  const [indiaLocations, setIndiaLocations] = useState([]);
  const [indiaCoverage, setIndiaCoverage] = useState(null);
  const [mapViewportTotal, setMapViewportTotal] = useState(0);
  const [stateBoundaries, setStateBoundaries] = useState([]);
  const [mapDataMode, setMapDataMode] = useState('india');
  const mapDataModeRef = useRef('india');
  const viewportRequestRef = useRef(0);
  const lastViewportRef = useRef(null);
  const [rivers, setRivers] = useState([]);
  const [shelters, setShelters] = useState([]);
  const [shelterSummary, setShelterSummary] = useState(null);
  const [glofLakes, setGlofLakes] = useState([]);
  const [alerts, setAlerts] = useState([]);

  // Selected Location for Deep Dives & GIS Focus
  const [selectedLocation, setSelectedLocation] = useState({
    location_id: 'GN:1253102',
    village_name: 'Visakhapatnam',
    district_name: 'Visakhapatnam',
    state_name: 'Andhra Pradesh',
    latitude: 17.6801,
    longitude: 83.2016,
    population: 1063178,
    risk_level: 'Critical',
    risk_score: 86
  });

  // AI / LLM Natural Language Disaster Intelligence State
  const [aiInsight, setAiInsight] = useState(null);
  const [isAiLoading, setIsAiLoading] = useState(false);

  const [drawerLocation, setDrawerLocation] = useState(null);
  const [workspaceView, setWorkspaceView] = useState('split'); // 'split', 'map', 'studio'
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [selectedStatFilter, setSelectedStatFilter] = useState('ALL');
  
  // Search State
  const [indiaSearch, setIndiaSearch] = useState('');
  const [indiaSearchResults, setIndiaSearchResults] = useState([]);
  const [indiaSearchError, setIndiaSearchError] = useState('');
  
  // Geographic Simulation Perimeters & Overlays
  const [geographicGeometry, setGeographicGeometry] = useState(null);
  const [geographicCenter, setGeographicCenter] = useState({ latitude: 17.6801, longitude: 83.2016 });
  const [geographicZones, setGeographicZones] = useState([]);
  const [geographicBuildings, setGeographicBuildings] = useState([]);
  const [cycloneTrack, setCycloneTrack] = useState(null);
  const [cycloneWindZones, setCycloneWindZones] = useState([]);
  const [cycloneWindVectors, setCycloneWindVectors] = useState([]);
  const [evacuationRoutes, setEvacuationRoutes] = useState([]);
  const [exposedSettlements, setExposedSettlements] = useState([]);

  // Real-time Dynamic Simulation Zone State (Driven by Video Player / Interactive Sliders)
  const [dynamicZones, setDynamicZones] = useState({
    redRadiusKm: 0,
    yellowRadiusKm: 0
  });

  const handleDynamicZoneChange = useCallback((zones) => {
    setDynamicZones({
      redRadiusKm: zones.redRadiusKm || 0,
      yellowRadiusKm: zones.yellowRadiusKm || 0
    });
  }, []);

  // Curated Multi-Hazard Scenarios for instant evaluation
  const locationPresets = [
    { name: 'Visakhapatnam', state: 'Andhra Pradesh', district: 'Visakhapatnam', lat: 17.6801, lon: 83.2016, hazard: 'Cyclone', icon: '🌀' },
    { name: 'Chennai', state: 'Tamil Nadu', district: 'Chennai', lat: 13.0600, lon: 80.2200, hazard: 'Flood', icon: '🌊' },
    { name: 'Chamoli', state: 'Uttarakhand', district: 'Chamoli', lat: 30.5500, lon: 79.5500, hazard: 'Landslide', icon: '🏔️' },
    { name: 'Guwahati', state: 'Assam', district: 'Kamrup', lat: 26.2000, lon: 92.9300, hazard: 'Rainfall', icon: '🌧️' },
    { name: 'Puri', state: 'Odisha', district: 'Puri', lat: 19.8000, lon: 85.8000, hazard: 'Cyclone', icon: '🌀' },
    { name: 'Patna', state: 'Bihar', district: 'Patna', lat: 25.6000, lon: 85.1200, hazard: 'Flood', icon: '🌊' },
  ];

  // Fetch all initial data using allSettled for rock-solid resilience
  const fetchData = async () => {
    try {
      setRefreshing(true);
      const results = await Promise.allSettled([
        getDashboardSummary(),
        getLocations(),
        getRiverNetwork(),
        getShelterCapacitySummary(),
        getGlofLakes(),
        getAlerts(),
        getIndiaCoverage(),
        getIndiaBoundaries({ level: 'state' }),
        discoverLocationHazards(17.6801, 83.2016)
      ]);

      const [sumRes, locRes, rivRes, shRes, glofRes, altRes, coverageRes, boundariesRes, initHazardRes] = results;

      if (sumRes.status === 'fulfilled') setSummary(sumRes.value);
      if (locRes.status === 'fulfilled') setLocations(locRes.value || []);
      if (rivRes.status === 'fulfilled') setRivers(rivRes.value?.features || []);
      if (shRes.status === 'fulfilled') {
        setShelters(shRes.value?.shelters || []);
        setShelterSummary(shRes.value);
      }
      if (glofRes.status === 'fulfilled') setGlofLakes(glofRes.value || []);
      if (altRes.status === 'fulfilled') setAlerts(altRes.value || []);
      if (coverageRes.status === 'fulfilled') setIndiaCoverage(coverageRes.value);
      if (boundariesRes.status === 'fulfilled') setStateBoundaries(boundariesRes.value?.features || []);
    } catch (err) {
      console.warn('Telemetry sync notice:', err);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleMapViewportChange = useCallback(async (bounds) => {
    lastViewportRef.current = bounds;
    if (mapDataModeRef.current !== 'india') return;
    const requestId = ++viewportRequestRef.current;
    try {
      const response = await getIndiaSettlements({
        west: bounds.west,
        south: bounds.south,
        east: bounds.east,
        north: bounds.north,
        limit: bounds.zoom < 6 ? 500 : 1000
      });
      if (requestId === viewportRequestRef.current) {
        setIndiaLocations(response.items);
        setMapViewportTotal(response.total);
      }
    } catch (err) {
      console.error('Error fetching nationwide map settlements:', err);
    }
  }, []);

  const handleShowIndiaData = () => {
    mapDataModeRef.current = 'india';
    setMapDataMode('india');
    if (lastViewportRef.current) {
      handleMapViewportChange(lastViewportRef.current);
    }
  };

  // AI-Powered Location Selector & Hazard Discoverer
  const triggerAiDisasterInsight = async (loc) => {
    setIsAiLoading(true);
    try {
      const lat = Number(loc.latitude || 0);
      const lon = Number(loc.longitude || 0);
      const hazardData = await discoverLocationHazards(lat, lon);
      setAiInsight({ settlement: loc, hazardData });
    } catch (err) {
      console.warn('Hazard discovery fallback:', err);
      setAiInsight({ settlement: loc, hazardData: null });
    } finally {
      setIsAiLoading(false);
    }
  };

  const handleSearchAutocomplete = async (text) => {
    const query = text.trim();
    if (query.length < 2) {
      setIndiaSearchResults([]);
      return;
    }
    try {
      const items = await searchLocationsUnified(query);
      setIndiaSearchResults(items.slice(0, 8));
      setIndiaSearchError(items.length === 0 ? `No settlements found matching "${query}".` : '');
    } catch (e) {
      // ignore
    }
  };

  const handleIndiaSearch = async (event) => {
    if (event) event.preventDefault();
    const query = indiaSearch.trim();
    if (query.length < 2) return;
    try {
      setIndiaSearchError('');
      const items = await searchLocationsUnified(query);
      setIndiaSearchResults(items.slice(0, 10));
      if (!items || items.length === 0) {
        setIndiaSearchError(`No settlements found matching "${query}". Try searching by major district or city name.`);
      } else if (items.length === 1) {
        handleSelectLocation(items[0]);
        setIndiaSearchResults([]);
        setIndiaSearch('');
      }
    } catch (err) {
      console.error('Error searching nationwide settlements:', err);
      setIndiaSearchError('Nationwide settlement search is currently offline.');
      setIndiaSearchResults([]);
    }
  };

  // Handle marker/table click to open detailed deep-dive
  const handleSelectLocation = async (loc) => {
    try {
      if (loc.location_id?.startsWith('GN:')) {
        mapDataModeRef.current = 'india';
        setMapDataMode('india');
      }
      const detailed = loc.location_id?.startsWith('GN:')
        ? await getIndiaSettlementById(loc.location_id)
        : await getLocationById(loc.location_id);
      const target = detailed || loc;
      setSelectedLocation(target);
      if (target?.latitude != null && target?.longitude != null) {
        setGeographicCenter({ latitude: Number(target.latitude), longitude: Number(target.longitude) });
      }
      // Trigger AI Disaster Insight
      triggerAiDisasterInsight(target);
    } catch (err) {
      setSelectedLocation(loc);
      if (loc?.latitude != null && loc?.longitude != null) {
        setGeographicCenter({ latitude: Number(loc.latitude), longitude: Number(loc.longitude) });
      }
      triggerAiDisasterInsight(loc);
    }
  };

  const handleFlyToMap = (loc) => {
    setSelectedLocation(loc);
    if (loc?.latitude != null && loc?.longitude != null) {
      setGeographicCenter({ latitude: Number(loc.latitude), longitude: Number(loc.longitude) });
    }
    setActiveTab('map');
  };

  const handleLaunchSimulation = (loc) => {
    setSelectedLocation(loc);
    if (loc?.latitude != null && loc?.longitude != null) {
      setGeographicCenter({ latitude: Number(loc.latitude), longitude: Number(loc.longitude) });
    }
    setActiveTab('simulation');
  };

  // Apply simulated scores onto active GIS map
  const handleApplySimulatedToMap = (simulatedList) => {
    mapDataModeRef.current = 'simulation';
    setMapDataMode('simulation');
    setLocations(simulatedList);
    setActiveTab('map');
  };

  // Geographic geometry dispatcher from simulation panel
  const handleGeographicGeometryChange = (
    geometry,
    center,
    zones,
    buildings,
    track,
    windZones,
    windVectors,
    routes,
    settlements
  ) => {
    setGeographicGeometry(geometry || null);
    if (center) setGeographicCenter(center);
    setGeographicZones(zones || []);
    setGeographicBuildings(buildings || []);
    setCycloneTrack(track || null);
    setCycloneWindZones(windZones || []);
    setCycloneWindVectors(windVectors || []);
    setEvacuationRoutes(routes || []);
    setExposedSettlements(settlements || []);
  };

  const handleFilterChange = (filter) => {
    setSelectedStatFilter(filter);
    if (filter === 'Critical' || filter === 'High') {
      setActiveTab('map');
    }
  };

  // Auth Gateway Modal/Screen
  if (isAuthOpen || !currentUser) {
    return (
      <AuthPage
        onSuccess={(role, profile) => {
          const user = { name: profile?.name || 'Varshini C.', role, email: profile?.email };
          setCurrentUser(user);
          sessionStorage.setItem('trinetra_user', JSON.stringify(user));
          setIsAuthOpen(false);
        }}
        onBackToLanding={() => {
          if (currentUser) setIsAuthOpen(false);
        }}
      />
    );
  }

  return (
    <div className="min-h-screen bg-[#070b14] text-slate-100 flex flex-col selection:bg-cyan-600 selection:text-white font-sans">
      {/* Top Navigation Bar with Role Switcher & Clock */}
      <Navbar 
        activeTab={activeTab} 
        setActiveTab={setActiveTab} 
        criticalCount={summary?.critical_zones || 0}
        currentUser={currentUser}
        onOpenAuth={() => {
          sessionStorage.removeItem('trinetra_user');
          setCurrentUser(null);
          setIsAuthOpen(true);
        }}
      />

      {/* Main Container */}
      <main className="flex-1 max-w-7xl w-full mx-auto p-3 sm:p-5 space-y-4">
        
        {/* ========================================================================= */}
        {/* TAB 1: EXECUTIVE MULTI-HAZARD DASHBOARD (Restored & Highly Integrated)   */}
        {/* ========================================================================= */}
        {activeTab === 'dashboard' && (
          <div className="space-y-4">
            {/* Global Natural Language & AI Search Header */}
            <div className="glass-panel p-4 rounded-2xl border border-cyan-500/30 bg-[#0A1224]/90 shadow-2xl space-y-3">
              <div className="flex flex-col md:flex-row items-center justify-between gap-3">
                {/* Search Input */}
                <div className="relative flex-1 w-full">
                  <form onSubmit={handleIndiaSearch} className="relative w-full">
                    <Search className="absolute left-3.5 top-3 w-4 h-4 text-cyan-400" />
                    <input
                      type="search"
                      value={indiaSearch}
                      onChange={(e) => {
                        setIndiaSearch(e.target.value);
                        handleSearchAutocomplete(e.target.value);
                      }}
                      placeholder="Search any Indian city, district, or disaster scenario (e.g., Visakhapatnam, Chennai flood, Chamoli, Patna...)"
                      className="w-full rounded-xl border border-white/10 bg-slate-900/90 py-2.5 pl-10 pr-28 text-sm text-white placeholder-slate-400 outline-none focus:border-cyan-400 focus:ring-1 focus:ring-cyan-400 font-sans"
                    />
                    <button
                      type="submit"
                      className="absolute right-1.5 top-1.5 bottom-1.5 px-4 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-xs font-bold text-white transition-all shadow-md shadow-cyan-600/30 flex items-center gap-1.5"
                    >
                      <Bot size={13} />
                      <span>AI Analyze</span>
                    </button>
                  </form>

                  {/* Autocomplete Dropdown Overlay */}
                  {(indiaSearchResults.length > 0 || indiaSearchError) && (
                    <div className="absolute left-0 right-0 top-full mt-1.5 z-[500] rounded-xl border border-cyan-500/40 bg-slate-950/98 p-2 shadow-2xl backdrop-blur-md max-h-72 overflow-y-auto">
                      {indiaSearchError && (
                        <p className="px-3 py-2 text-xs text-amber-300 font-medium">{indiaSearchError}</p>
                      )}
                      {indiaSearchResults.map((result) => (
                        <button
                          key={result.location_id}
                          type="button"
                          onClick={() => {
                            setIndiaSearchResults([]);
                            setIndiaSearch('');
                            setIndiaSearchError('');
                            handleSelectLocation(result);
                            setActiveTab('search');
                          }}
                          className="flex w-full items-center justify-between gap-3 rounded-lg border border-white/5 bg-slate-900/60 px-3 py-2.5 text-left text-xs hover:bg-cyan-950/60 hover:border-cyan-500/40 transition-all mb-1"
                        >
                          <div>
                            <span className="font-bold text-white">{result.village_name}</span>
                            <span className="ml-2 text-slate-400">
                              {[result.district_name, result.state_name].filter(Boolean).join(', ') || 'District cataloged'}
                            </span>
                          </div>
                          <div className="text-right shrink-0">
                            <span className="text-[11px] font-mono text-cyan-300">
                              {result.latitude?.toFixed(2)}° N, {result.longitude?.toFixed(2)}° E
                            </span>
                          </div>
                        </button>
                      ))}
                    </div>
                  )}
                </div>

                {/* Quick Action Navigation CTAs */}
                <div className="flex items-center gap-2 shrink-0">
                  <button
                    onClick={() => setActiveTab('search')}
                    className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 text-white text-xs font-bold transition shadow-md shadow-cyan-600/30"
                  >
                    <Search size={14} />
                    <span>Search & Assess Tab</span>
                  </button>
                  <button
                    onClick={() => setActiveTab('map')}
                    className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-cyan-300 border border-cyan-500/30 text-xs font-bold transition shadow-sm"
                  >
                    <Compass size={14} />
                    <span>GIS Command Map</span>
                  </button>
                  <button
                    onClick={() => setActiveTab('simulation')}
                    className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white border border-white/10 text-xs font-bold transition shadow-sm"
                  >
                    <Sliders size={14} />
                    <span>Simulation Studio</span>
                  </button>
                </div>
              </div>

              {/* Quick Scenario Launch Chips */}
              <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs">
                <span className="text-[11px] font-mono text-slate-400 uppercase tracking-wider shrink-0 font-semibold flex items-center gap-1">
                  <Sparkles size={12} className="text-cyan-400" />
                  Quick Hotspots:
                </span>
                {locationPresets.map((preset) => (
                  <button
                    key={preset.name}
                    type="button"
                    onClick={() => {
                      const loc = {
                        location_id: `PRESET:${preset.name}`,
                        village_name: preset.name,
                        district_name: preset.district,
                        state_name: preset.state,
                        latitude: preset.lat,
                        longitude: preset.lon,
                        population: 1000000,
                        hazard_type: preset.hazard.toLowerCase()
                      };
                      handleSelectLocation(loc);
                    }}
                    className={`px-2.5 py-1 rounded-lg border text-xs whitespace-nowrap transition-all flex items-center gap-1.5 ${
                      selectedLocation?.village_name === preset.name
                        ? 'bg-cyan-500/30 border-cyan-400 text-white font-bold shadow-sm shadow-cyan-500/20'
                        : 'bg-white/5 border-white/5 text-slate-300 hover:text-white hover:bg-white/10'
                    }`}
                  >
                    <span>{preset.icon}</span>
                    <span>{preset.name}</span>
                    <span className="text-[10px] text-cyan-300 font-mono">({preset.hazard})</span>
                  </button>
                ))}
              </div>
            </div>

            {/* AI / LLM Natural Language Disaster Briefing Card */}
            {aiInsight && (
              <AiDisasterInsightCard
                settlement={aiInsight.settlement}
                hazardData={aiInsight.hazardData}
                shelters={shelters}
                onFlyToMap={handleFlyToMap}
                onLaunchSimulation={handleLaunchSimulation}
                onClose={() => setAiInsight(null)}
              />
            )}

            {/* Executive KPI Stat Cards */}
            <StatCards 
              summary={summary} 
              selectedFilter={selectedStatFilter}
              onFilterChange={handleFilterChange}
            />

            {/* Executive Split Grid: GIS Map Snapshot & Live Analytics Overview */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
              {/* Left Column: Interactive GIS Map Snapshot (7 cols) */}
              <div className="lg:col-span-7 space-y-2">
                <div className="flex items-center justify-between px-1">
                  <span className="text-xs font-mono font-bold text-cyan-400 uppercase tracking-wider flex items-center gap-1.5">
                    <Compass size={14} />
                    Live Multi-Hazard Command Map (Red, Yellow & Green Zones)
                  </span>
                  <button
                    onClick={() => setActiveTab('map')}
                    className="text-xs font-semibold text-cyan-300 hover:underline flex items-center gap-1"
                  >
                    <span>Expand Full Map</span>
                    <span>&rarr;</span>
                  </button>
                </div>

                <GisMap
                  locations={mapDataMode === 'india' ? indiaLocations : locations}
                  stateBoundaries={stateBoundaries}
                  rivers={rivers}
                  shelters={shelters}
                  glofLakes={glofLakes}
                  selectedLocation={selectedLocation}
                  onSelectLocation={handleSelectLocation}
                  onViewportChange={handleMapViewportChange}
                  onShowIndiaData={handleShowIndiaData}
                  geographicGeometry={geographicGeometry}
                  geographicCenter={geographicCenter}
                  geographicZones={geographicZones}
                  geographicBuildings={geographicBuildings}
                  cycloneTrack={cycloneTrack}
                  cycloneWindZones={cycloneWindZones}
                  cycloneWindVectors={cycloneWindVectors}
                  evacuationRoutes={evacuationRoutes}
                  exposedSettlements={exposedSettlements}
                  dynamicRedRadiusKm={dynamicZones.redRadiusKm}
                  dynamicYellowRadiusKm={dynamicZones.yellowRadiusKm}
                />
              </div>

              {/* Right Column: Shelter Capacity & Real-Time Alerts (5 cols) */}
              <div className="lg:col-span-5 space-y-4">
                <div className="glass-panel p-4 rounded-2xl border border-white/10 space-y-3">
                  <div className="flex items-center justify-between border-b border-white/10 pb-2">
                    <span className="text-xs font-mono font-bold text-cyan-400 uppercase tracking-wider flex items-center gap-1.5">
                      <Radio size={14} />
                      Live Disaster Alerts & Telemetry
                    </span>
                    <button
                      onClick={() => setActiveTab('alerts')}
                      className="text-xs text-slate-400 hover:text-white"
                    >
                      View All
                    </button>
                  </div>
                  <AlertsFeed 
                    alerts={alerts.slice(0, 4)} 
                    onSelectAlertLocation={(locId) => {
                      const found = locations.find(l => l.location_id === locId);
                      if (found) handleSelectLocation(found);
                    }}
                  />
                </div>

                <div className="glass-panel p-4 rounded-2xl border border-white/10 space-y-3">
                  <div className="flex items-center justify-between border-b border-white/10 pb-2">
                    <span className="text-xs font-mono font-bold text-emerald-400 uppercase tracking-wider flex items-center gap-1.5">
                      <ShieldAlert size={14} />
                      Relief Shelter Carrying Capacity
                    </span>
                    <button
                      onClick={() => setActiveTab('relocation')}
                      className="text-xs text-slate-400 hover:text-white"
                    >
                      Triage Matrix &rarr;
                    </button>
                  </div>
                  <CarryingCapacity shelters={shelters} summary={shelterSummary} />
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ========================================================================= */}
        {/* TAB 2: DEDICATED LOCATION SEARCH & MULTI-HAZARD ASSESSMENT (NEW)         */}
        {/* ========================================================================= */}
        {activeTab === 'search' && (
          <LocationSearchTriage
            shelters={shelters}
            stateBoundaries={stateBoundaries}
            onLaunchSimulation={(loc) => {
              setSelectedLocation(loc);
              if (loc?.latitude != null && loc?.longitude != null) {
                setGeographicCenter({ latitude: Number(loc.latitude), longitude: Number(loc.longitude) });
              }
              setActiveTab('simulation');
            }}
            onViewOnMap={(loc) => {
              setSelectedLocation(loc);
              setActiveTab('map');
            }}
          />
        )}

        {/* ========================================================================= */}
        {/* TAB 3: FULL GIS COMMAND MAP                                               */}
        {/* ========================================================================= */}
        {activeTab === 'map' && (
          <div className="space-y-3">
            {/* Map Header with Quick Preset Selectors */}
            <div className="glass-panel p-3.5 rounded-2xl border border-white/10 flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <span className="text-xs font-mono font-bold text-cyan-400 uppercase tracking-wider">
                  Targeted Settlement:
                </span>
                <span className="text-sm font-bold text-white">
                  {selectedLocation?.village_name || 'Visakhapatnam'}
                </span>
                <span className="text-xs text-slate-400">
                  ({[selectedLocation?.district_name, selectedLocation?.state_name].filter(Boolean).join(', ')})
                </span>
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={() => triggerAiDisasterInsight(selectedLocation)}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-cyan-600/30 hover:bg-cyan-600/50 border border-cyan-400/40 text-cyan-300 font-bold text-xs transition"
                >
                  <Bot size={13} />
                  <span>AI Situation Assessment</span>
                </button>
                <button
                  onClick={() => setActiveTab('simulation')}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs transition shadow-md"
                >
                  <Sliders size={13} />
                  <span>Launch Simulation Studio</span>
                </button>
              </div>
            </div>

            {aiInsight && (
              <AiDisasterInsightCard
                settlement={aiInsight.settlement}
                hazardData={aiInsight.hazardData}
                shelters={shelters}
                onFlyToMap={handleFlyToMap}
                onLaunchSimulation={handleLaunchSimulation}
                onClose={() => setAiInsight(null)}
              />
            )}

            <GisMap
              locations={mapDataMode === 'india' ? indiaLocations : locations}
              stateBoundaries={stateBoundaries}
              rivers={rivers}
              shelters={shelters}
              glofLakes={glofLakes}
              selectedLocation={selectedLocation}
              onSelectLocation={(loc) => {
                handleSelectLocation(loc);
                setDrawerLocation(loc);
              }}
              onViewportChange={handleMapViewportChange}
              onShowIndiaData={handleShowIndiaData}
              geographicGeometry={geographicGeometry}
              geographicCenter={geographicCenter}
              geographicZones={geographicZones}
              geographicBuildings={geographicBuildings}
              cycloneTrack={cycloneTrack}
              cycloneWindZones={cycloneWindZones}
              cycloneWindVectors={cycloneWindVectors}
              evacuationRoutes={evacuationRoutes}
              exposedSettlements={exposedSettlements}
              dynamicRedRadiusKm={dynamicZones.redRadiusKm}
              dynamicYellowRadiusKm={dynamicZones.yellowRadiusKm}
            />
          </div>
        )}

        {/* ========================================================================= */}
        {/* TAB 3: DISASTER SIMULATION STUDIO                                         */}
        {/* ========================================================================= */}
        {activeTab === 'simulation' && (
          <div className="space-y-4">
            {/* Simulation Header */}
            <div className="glass-panel p-3.5 sm:p-4 rounded-2xl border border-cyan-500/30 bg-[#0A1224]/90 shadow-2xl space-y-3">
              <div className="flex flex-col md:flex-row items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-xl bg-cyan-600/20 border border-cyan-400/50 flex items-center justify-center text-cyan-400">
                    <Sliders size={18} />
                  </div>
                  <div>
                    <h2 className="text-sm sm:text-base font-bold text-white font-mono">
                      Parametric Disaster Simulation Studio
                    </h2>
                    <p className="text-xs text-slate-400">
                      Configure rainfall, wind-fields, or seismic parameters to model real-time perimeters and evacuation routes.
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-1 bg-slate-950/80 p-1 rounded-xl border border-white/10 shrink-0 text-xs font-medium">
                  <button
                    onClick={() => setWorkspaceView('split')}
                    className={`px-3 py-1.5 rounded-lg transition ${
                      workspaceView === 'split' ? 'bg-cyan-600 text-white font-bold shadow' : 'text-slate-400 hover:text-white'
                    }`}
                  >
                    🖥️ Split View
                  </button>
                  <button
                    onClick={() => setWorkspaceView('map')}
                    className={`px-3 py-1.5 rounded-lg transition ${
                      workspaceView === 'map' ? 'bg-cyan-600 text-white font-bold shadow' : 'text-slate-400 hover:text-white'
                    }`}
                  >
                    🗺️ Map View
                  </button>
                  <button
                    onClick={() => setWorkspaceView('studio')}
                    className={`px-3 py-1.5 rounded-lg transition ${
                      workspaceView === 'studio' ? 'bg-cyan-600 text-white font-bold shadow' : 'text-slate-400 hover:text-white'
                    }`}
                  >
                    ⚡ Studio View
                  </button>
                </div>
              </div>
            </div>

            {/* Split View Canvas */}
            <div className={`gap-5 items-start ${
              workspaceView === 'split' ? 'grid grid-cols-1 xl:grid-cols-12' : 'block'
            }`}>
              {(workspaceView === 'split' || workspaceView === 'map') && (
                <div className={`${workspaceView === 'split' ? 'xl:col-span-7' : 'w-full'} space-y-2`}>
                  <GisMap
                    locations={mapDataMode === 'india' ? indiaLocations : locations}
                    stateBoundaries={stateBoundaries}
                    rivers={mapDataMode === 'india' ? [] : rivers}
                    shelters={mapDataMode === 'india' ? [] : shelters}
                    glofLakes={mapDataMode === 'india' ? [] : glofLakes}
                    selectedLocation={selectedLocation}
                    onSelectLocation={handleSelectLocation}
                    onViewportChange={handleMapViewportChange}
                    onShowIndiaData={handleShowIndiaData}
                    geographicGeometry={geographicGeometry}
                    geographicCenter={geographicCenter}
                    geographicZones={geographicZones}
                    geographicBuildings={geographicBuildings}
                    cycloneTrack={cycloneTrack}
                    cycloneWindZones={cycloneWindZones}
                    cycloneWindVectors={cycloneWindVectors}
                    evacuationRoutes={evacuationRoutes}
                    exposedSettlements={exposedSettlements}
                    dynamicRedRadiusKm={dynamicZones.redRadiusKm}
                    dynamicYellowRadiusKm={dynamicZones.yellowRadiusKm}
                  />
                </div>
              )}

              {(workspaceView === 'split' || workspaceView === 'studio') && (
                <div className={`${workspaceView === 'split' ? 'xl:col-span-5' : 'w-full max-w-4xl mx-auto'}`}>
                  <GeographicSimulationPanel
                    selectedLocation={selectedLocation}
                    onGeometryChange={handleGeographicGeometryChange}
                    onSelectLocation={handleSelectLocation}
                    onRadiusChange={handleDynamicZoneChange}
                    onViewMap={() => {
                      if (workspaceView === 'studio') setWorkspaceView('split');
                      window.scrollTo({ top: 100, behavior: 'smooth' });
                    }}
                  />
                </div>
              )}
            </div>

            {/* Real-Time Dynamic Simulation Video & Radar Player */}
            <SimulationVideoPlayer
              location={selectedLocation}
              onDynamicZoneChange={handleDynamicZoneChange}
              hazardType={selectedLocation?.hazard_type || 'cyclone'}
            />
          </div>
        )}

        {/* ========================================================================= */}
        {/* TAB 4: RELOCATION MATRIX & SHELTERS                                       */}
        {/* ========================================================================= */}
        {activeTab === 'relocation' && (
          <div className="space-y-6">
            <SafeZoneShelterSearch
              shelters={shelters}
              onSelectShelter={(sh) => {
                setSelectedLocation(sh);
              }}
              onSwitchToMap={(sh) => {
                setSelectedLocation(sh);
                setActiveTab('map');
              }}
            />
            <CarryingCapacity shelters={shelters} summary={shelterSummary} />
            <RelocationMatrix 
              locations={locations} 
              onSelectLocation={handleSelectLocation} 
              onSwitchToMap={() => setActiveTab('map')}
            />
          </div>
        )}

        {/* ========================================================================= */}
        {/* TAB 5: WHAT-IF RISK SCENARIOS                                             */}
        {/* ========================================================================= */}
        {activeTab === 'simulate' && (
          <WhatIfSimulator
            locations={locations}
            selectedLocation={selectedLocation}
            onApplySimulatedToMap={handleApplySimulatedToMap}
            onGeographicGeometryChange={handleGeographicGeometryChange}
            onViewGeographicMap={() => setActiveTab('map')}
          />
        )}

        {/* ========================================================================= */}
        {/* TAB 6: RISK ANALYTICS                                                     */}
        {/* ========================================================================= */}
        {activeTab === 'analytics' && (
          <div className="space-y-6">
            <StatCards 
              summary={summary} 
              selectedFilter={selectedStatFilter}
              onFilterChange={handleFilterChange}
            />
            <AnalyticsCharts summary={summary} />
          </div>
        )}

        {/* ========================================================================= */}
        {/* TAB 7: GLOF EARLY WARNING MODULE                                          */}
        {/* ========================================================================= */}
        {activeTab === 'glof' && (
          <GlofViewer lakes={glofLakes} />
        )}

        {/* ========================================================================= */}
        {/* TAB 8: ALERTS & INCIDENT STREAM                                           */}
        {/* ========================================================================= */}
        {activeTab === 'alerts' && (
          <div className="max-w-3xl mx-auto space-y-4">
            <AlertsFeed 
              alerts={alerts} 
              onSelectAlertLocation={(locId) => {
                const found = locations.find(l => l.location_id === locId);
                if (found) {
                  handleSelectLocation(found);
                  setActiveTab('map');
                }
              }}
            />
          </div>
        )}
      </main>

      {/* Slide-Over Location Detail Drawer */}
      {drawerLocation && (
        <LocationDrawer
          location={drawerLocation}
          onClose={() => setDrawerLocation(null)}
          onSimulateLocation={(loc) => {
            setSelectedLocation(loc);
            setActiveTab('simulation');
          }}
        />
      )}

      {/* Footer */}
      <footer className="border-t border-white/10 glass-panel mt-10 py-4 px-6 text-center text-xs text-slate-400 font-mono">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-2">
          <span>Smart India Hackathon 2026 • Problem Statement: SIH26191</span>
          <span className="text-cyan-400 font-semibold">TRINETRA AI Disaster Simulation & Relocation DSS</span>
          <span>Google DeepMind Antigravity Architecture</span>
        </div>
      </footer>
    </div>
  );
}
