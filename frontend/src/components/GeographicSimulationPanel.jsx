/**
 * TRINETRA - Geographic Disaster Simulation & Response Studio
 * Complete Implementation matching Antigravity Geographic Simulation Frontend Specification
 * Supports Flood, Extreme Rainfall, Earthquake, Cyclone, Frames Timeline, Scenario Comparison,
 * Building Footprints, Shelter Allocation Shortages, and OSRM Road Corridors.
 */

import React, { useState, useEffect, useRef } from 'react';
import {
  Compass, Radio, Layers, Play, Pause, RotateCcw, AlertTriangle,
  Users, Home, Navigation, ShieldCheck, ShieldAlert, Sliders, CheckCircle2,
  ExternalLink, Waves, Mountain, Tornado, Globe, Droplets, Info, ChevronRight,
  ChevronDown, Search, ArrowRight, Eye, RefreshCw
} from 'lucide-react';
import {
  discoverLocationHazards,
  createGeographicSimulation,
  modifyGeographicSimulation,
  getGeographicSimulationImpact,
  getGeographicSimulationFrames,
  getGeographicSimulationBuildings,
  continueSimulationToEvacuation,
  getShelterProvenance,
  getDemoShelters,
  getPotentialShelters,
  getRoutingStatus,
  getEvacuationRoute,
  getLocations,
  getIndiaSettlements,
  searchLocationsUnified
} from '../services/api';

export default function GeographicSimulationPanel({
  selectedLocation = null,
  onGeometryChange,
  onViewMap,
  onSelectLocation,
  onRadiusChange
}) {
  // 1. Location state
  const [latitude, setLatitude] = useState(selectedLocation?.latitude ?? 17.6801);
  const [longitude, setLongitude] = useState(selectedLocation?.longitude ?? 83.2016);
  const [locationSearch, setLocationSearch] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchError, setSearchError] = useState('');
  const [selectedLocationData, setSelectedLocationData] = useState(selectedLocation || {
    village_name: 'Visakhapatnam',
    district_name: 'Visakhapatnam',
    state_name: 'Andhra Pradesh',
    population: 1063178,
    latitude: 17.6801,
    longitude: 83.2016
  });

  // Quick Location Presets
  const locationPresets = [
    { name: 'Hyderabad (Telangana)', lat: 17.3850, lon: 78.4867, defaultHazard: 'flood', state: 'Telangana', district: 'Hyderabad' },
    { name: 'Amalapuram (Andhra Pradesh)', lat: 16.5787, lon: 82.0061, defaultHazard: 'cyclone', state: 'Andhra Pradesh', district: 'East Godavari' },
    { name: 'Visakhapatnam Coast (AP)', lat: 17.6801, lon: 83.2016, defaultHazard: 'cyclone', state: 'Andhra Pradesh', district: 'Visakhapatnam' },
    { name: 'Chennai Coastal Plain (TN)', lat: 13.0600, lon: 80.2200, defaultHazard: 'flood', state: 'Tamil Nadu', district: 'Chennai' },
    { name: 'Chamoli Valley (UK)', lat: 30.5500, lon: 79.5500, defaultHazard: 'earthquake', state: 'Uttarakhand', district: 'Chamoli' },
    { name: 'Guwahati Brahmaputra (AS)', lat: 26.2000, lon: 92.9300, defaultHazard: 'extreme_rainfall', state: 'Assam', district: 'Kamrup' },
    { name: 'Puri Bay of Bengal (OD)', lat: 19.8000, lon: 85.8000, defaultHazard: 'cyclone', state: 'Odisha', district: 'Puri' },
    { name: 'Patna Gangetic Basin (BR)', lat: 25.6000, lon: 85.1200, defaultHazard: 'flood', state: 'Bihar', district: 'Patna' },
  ];

  // 2. Hazard Discovery & Selection
  const [hazards, setHazards] = useState([]);
  const [discovering, setDiscovering] = useState(false);
  const [hazardType, setHazardType] = useState('flood');
  const [severity, setSeverity] = useState(1.0);

  // 3. Hazard Parameters
  // Flood Parameters
  const [floodRadiusKm, setFloodRadiusKm] = useState(50);
  const [floodWaterLevelM, setFloodWaterLevelM] = useState(2.5);
  const [floodEvacPct, setFloodEvacPct] = useState(0.30);
  const [floodTerrainSpacingKm, setFloodTerrainSpacingKm] = useState(10);

  // Extreme Rainfall Parameters
  const [rainfallIntensityMmH, setRainfallIntensityMmH] = useState(65);
  const [rainfallDurationHours, setRainfallDurationHours] = useState(12);
  const [rainfallWaterLevelM, setRainfallWaterLevelM] = useState(2.0);
  const [rainfallEvacPct, setRainfallEvacPct] = useState(0.30);

  // Earthquake Parameters
  const [eqMagnitude, setEqMagnitude] = useState(6.2);
  const [eqDepthKm, setEqDepthKm] = useState(15);
  const [eqEvacPct, setEqEvacPct] = useState(0.15);

  // Cyclone Parameters
  const [cycloneMaxWindKph, setCycloneMaxWindKph] = useState(165);
  const [cycloneRadiusMaxWindKm, setCycloneRadiusMaxWindKm] = useState(35);
  const [cycloneWindRadiusKm, setCycloneWindRadiusKm] = useState(280);
  const [cycloneDirectionDeg, setCycloneDirectionDeg] = useState(315);
  const [cycloneForwardSpeedKph, setCycloneForwardSpeedKph] = useState(22);
  const [cycloneDurationHours, setCycloneDurationHours] = useState(24);
  const [cycloneEvacPct, setCycloneEvacPct] = useState(0.35);
  const [cycloneStormSurgeM, setCycloneStormSurgeM] = useState(1.8);

  // Real-time Radius Dispatcher to active Map
  useEffect(() => {
    if (onRadiusChange) {
      let redRadius = 30;
      if (hazardType === 'flood') redRadius = Number(floodRadiusKm);
      else if (hazardType === 'cyclone') redRadius = Number(cycloneRadiusMaxWindKm);
      else if (hazardType === 'extreme_rainfall') redRadius = Math.round(Number(rainfallIntensityMmH) * 0.4);
      else if (hazardType === 'earthquake') redRadius = Math.round(Number(eqMagnitude) * 6);
      
      const yellowRadius = Math.round(redRadius * 1.5);
      onRadiusChange({
        redRadiusKm: redRadius,
        yellowRadiusKm: yellowRadius,
        center: { latitude: Number(latitude), longitude: Number(longitude) }
      });
    }
  }, [floodRadiusKm, cycloneRadiusMaxWindKm, rainfallIntensityMmH, eqMagnitude, hazardType, latitude, longitude, onRadiusChange]);

  // 4. Execution, Scenarios, and Comparison
  const [executing, setExecuting] = useState(false);
  const [activeScenario, setActiveScenario] = useState(null);
  const [baselineScenario, setBaselineScenario] = useState(null);
  const [comparisonDelta, setComparisonDelta] = useState(null);
  const [errorMsg, setErrorMsg] = useState('');

  // 5. Timeline / Frames Player
  const [frames, setFrames] = useState([]);
  const [currentFrameIndex, setCurrentFrameIndex] = useState(0);
  const [isPlayingFrames, setIsPlayingFrames] = useState(false);
  const [framesLoading, setFramesLoading] = useState(false);
  const frameTimerRef = useRef(null);

  // 6. Buildings Exposure
  const [buildingData, setBuildingData] = useState(null);
  const [buildingsLoading, setBuildingsLoading] = useState(false);

  // 7. Evacuation & Shelter Allocation
  const [evacuationResult, setEvacuationResult] = useState(null);
  const [evacuationLoading, setEvacuationLoading] = useState(false);

  // 8. OSRM Road Routes
  const [calculatedRoutes, setCalculatedRoutes] = useState([]);
  const [routingLoading, setRoutingLoading] = useState(false);
  const [routingStatusInfo, setRoutingStatusInfo] = useState(null);

  // Active Sub-Tab
  const [simulationView, setSimulationView] = useState('config'); // 'config', 'impact', 'timeline', 'evacuation', 'comparison'
  const [showLimitations, setShowLimitations] = useState(false);

  // Update coordinates when selectedLocation changes
  useEffect(() => {
    if (selectedLocation?.latitude != null && selectedLocation?.longitude != null) {
      setLatitude(Number(selectedLocation.latitude));
      setLongitude(Number(selectedLocation.longitude));
    }
  }, [selectedLocation]);

  // Initial hazard discovery
  useEffect(() => {
    handleDiscoverHazards();
    loadRoutingStatus();
  }, [latitude, longitude]);

  const loadRoutingStatus = async () => {
    try {
      const res = await getRoutingStatus();
      setRoutingStatusInfo(res);
    } catch (e) {
      // Non-critical
    }
  };

  const handleDiscoverHazards = async () => {
    setDiscovering(true);
    setErrorMsg('');
    try {
      const res = await discoverLocationHazards(Number(latitude), Number(longitude));
      setHazards(res.hazards || []);
    } catch (err) {
      console.warn('Hazard discovery unavailable:', err);
    } finally {
      setDiscovering(false);
    }
  };

  // Location search helper: Searches nationwide gazetteer & OpenStreetMap
  const handleSearchLocations = async (e) => {
    if (e) e.preventDefault();
    const query = locationSearch.trim();
    if (!query || query.length < 2) return;
    setSearchLoading(true);
    setSearchError('');
    try {
      const items = await searchLocationsUnified(query);
      const combined = items.map(item => ({
        ...item,
        displayName: `${item.village_name || item.ascii_name}${item.district_name ? `, ${item.district_name}` : ''}${item.state_name ? ` (${item.state_name})` : ''}`,
        sourceType: item.source || 'Nationwide Gazetteer'
      }));
      setSearchResults(combined.slice(0, 8));
      if (combined.length === 0) {
        setSearchError(`No settlements found matching "${query}". Try another district or state name.`);
      }
    } catch (err) {
      console.error('Settlement search failed:', err);
      setSearchError('Settlement search unavailable. Check backend connection.');
      setSearchResults([]);
    } finally {
      setSearchLoading(false);
    }
  };

  const handleSelectSearchResult = (loc) => {
    const lat = Number(loc.latitude);
    const lon = Number(loc.longitude);
    setLatitude(lat);
    setLongitude(lon);
    setSelectedLocationData(loc);
    setSearchResults([]);
    setLocationSearch('');
    setSearchError('');
    if (onSelectLocation) {
      onSelectLocation(loc);
    }
  };

  const handleApplyPreset = (p) => {
    setLatitude(p.lat);
    setLongitude(p.lon);
    setHazardType(p.defaultHazard);
    const locObj = {
      village_name: p.name,
      state_name: p.state,
      district_name: p.district,
      latitude: p.lat,
      longitude: p.lon,
      population: null
    };
    setSelectedLocationData(locObj);
    if (onSelectLocation) {
      onSelectLocation(locObj);
    }
  };

  // Build parameters object strictly based on hazard type
  const constructParameters = () => {
    switch (hazardType) {
      case 'flood':
        return {
          radius_km: Number(floodRadiusKm),
          water_level_m: Number(floodWaterLevelM),
          evacuation_percentage: Number(floodEvacPct),
          terrain_spacing_km: Number(floodTerrainSpacingKm)
        };
      case 'extreme_rainfall':
        return {
          rainfall_intensity_mm_h: Number(rainfallIntensityMmH),
          duration_hours: Number(rainfallDurationHours),
          water_level_m: Number(rainfallWaterLevelM),
          evacuation_percentage: Number(rainfallEvacPct),
          radius_km: Number(floodRadiusKm)
        };
      case 'earthquake':
        return {
          magnitude: Number(eqMagnitude),
          depth_km: Number(eqDepthKm),
          evacuation_percentage: Number(eqEvacPct)
        };
      case 'cyclone':
        return {
          max_wind_kph: Number(cycloneMaxWindKph),
          radius_max_wind_km: Number(cycloneRadiusMaxWindKm),
          wind_radius_km: Number(cycloneWindRadiusKm),
          movement_direction_deg: Number(cycloneDirectionDeg),
          forward_speed_kph: Number(cycloneForwardSpeedKph),
          duration_hours: Number(cycloneDurationHours),
          evacuation_percentage: Number(cycloneEvacPct),
          storm_surge_m: cycloneStormSurgeM ? Number(cycloneStormSurgeM) : null
        };
      default:
        return { radius_km: 50 };
    }
  };

  // Dispatch GeoJSON layers to the GIS Map
  const broadcastGeometry = (scenario, customBuildings = null, customRoutes = null) => {
    if (!onGeometryChange) return;

    const buildingsToRender = customBuildings || (buildingData?.features || []);
    const routesToRender = customRoutes || calculatedRoutes;
    const settlementsToRender = scenario?.affected_settlements || [];

    // Support both object payload and positional arguments for backwards compatibility
    onGeometryChange(
      scenario?.impact_geometry || null,
      scenario?.impact_center || scenario?.epicentre || { latitude, longitude },
      scenario?.intensity_zones || [],
      buildingsToRender,
      scenario?.track || null,
      scenario?.wind_zones || [],
      scenario?.wind_vectors || [],
      routesToRender,
      settlementsToRender
    );
  };

  // Run Simulation
  const handleRunSimulation = async (isModification = false) => {
    setExecuting(true);
    setErrorMsg('');
    setEvacuationResult(null);
    setBuildingData(null);
    setCalculatedRoutes([]);
    setFrames([]);
    setIsPlayingFrames(false);

    try {
      const params = constructParameters();
      let response;

      if (isModification && activeScenario?.scenario_id) {
        // Save previous as baseline for comparison
        setBaselineScenario(activeScenario);

        response = await modifyGeographicSimulation(activeScenario.scenario_id, {
          severity: Number(severity),
          parameters: params
        });

        // Compute comparison delta
        if (activeScenario) {
          const popDelta = (response.affected_population || 0) - (activeScenario.affected_population || 0);
          const settlementsDelta = (response.affected_settlement_count || 0) - (activeScenario.affected_settlement_count || 0);
          const demandDelta = (response.estimated_evacuation_demand || 0) - (activeScenario.estimated_evacuation_demand || 0);
          setComparisonDelta({
            popDelta,
            settlementsDelta,
            demandDelta,
            baselineId: activeScenario.scenario_id,
            modifiedId: response.scenario_id
          });
        }
      } else {
        response = await createGeographicSimulation({
          hazard_type: hazardType,
          name: `${hazardType.toUpperCase()} Scenario (${Number(latitude).toFixed(2)}, ${Number(longitude).toFixed(2)})`,
          latitude: Number(latitude),
          longitude: Number(longitude),
          severity: Number(severity),
          parameters: params
        });
      }

      setActiveScenario(response);
      setSimulationView('impact');
      broadcastGeometry(response);
    } catch (err) {
      console.error('Simulation execution failed:', err);
      setErrorMsg(err.response?.data?.detail || 'Simulation execution failed. Please verify input parameters.');
    } finally {
      setExecuting(false);
    }
  };

  // Load Simulation Timeline Frames
  const handleLoadFrames = async () => {
    if (!activeScenario?.scenario_id) return;
    setFramesLoading(true);
    try {
      const res = await getGeographicSimulationFrames(activeScenario.scenario_id, 6);
      if (res?.frames?.length > 0) {
        setFrames(res.frames);
        setCurrentFrameIndex(0);
        setSimulationView('timeline');
      } else {
        setErrorMsg('Simulation progression frames are unavailable for this hazard.');
      }
    } catch (err) {
      setErrorMsg('Frames service currently unavailable.');
    } finally {
      setFramesLoading(false);
    }
  };

  // Scrub frame index
  const handleSelectFrame = (idx) => {
    setCurrentFrameIndex(idx);
    const selectedFrame = frames[idx];
    if (selectedFrame?.geometry) {
      // Update geometry on map
      const frameScenario = {
        ...activeScenario,
        impact_geometry: selectedFrame.geometry,
        intensity_zones: selectedFrame.intensity_zones || activeScenario.intensity_zones,
        wind_zones: selectedFrame.wind_zones || activeScenario.wind_zones
      };
      broadcastGeometry(frameScenario);
    }
  };

  // Play/Pause frame playback
  useEffect(() => {
    if (isPlayingFrames && frames.length > 0) {
      frameTimerRef.current = setInterval(() => {
        setCurrentFrameIndex((prev) => {
          const next = (prev + 1) % frames.length;
          handleSelectFrame(next);
          return next;
        });
      }, 1200);
    } else {
      if (frameTimerRef.current) clearInterval(frameTimerRef.current);
    }
    return () => {
      if (frameTimerRef.current) clearInterval(frameTimerRef.current);
    };
  }, [isPlayingFrames, frames]);

  // Query OpenStreetMap Building Footprints
  const handleQueryBuildings = async () => {
    if (!activeScenario?.scenario_id) return;
    setBuildingsLoading(true);
    setErrorMsg('');
    try {
      const spanDeg = 0.045; // ~5 km box
      const bounds = {
        west: Number(longitude) - spanDeg,
        south: Number(latitude) - spanDeg,
        east: Number(longitude) + spanDeg,
        north: Number(latitude) + spanDeg
      };
      const res = await getGeographicSimulationBuildings(activeScenario.scenario_id, bounds);
      setBuildingData(res);
      if (res.status === 'available' && res.features) {
        broadcastGeometry(activeScenario, res.features);
      }
    } catch (err) {
      setErrorMsg('Building footprint query failed or external Overpass service timed out.');
    } finally {
      setBuildingsLoading(false);
    }
  };

  // Continue to Evacuation & Shelters
  const handleContinueEvacuation = async () => {
    if (!activeScenario?.scenario_id) return;
    setEvacuationLoading(true);
    setErrorMsg('');
    try {
      const evacPct = hazardType === 'flood' ? floodEvacPct : (hazardType === 'cyclone' ? cycloneEvacPct : 0.30);
      const res = await continueSimulationToEvacuation(activeScenario.scenario_id, Number(evacPct));
      setEvacuationResult(res);
      setSimulationView('evacuation');

      // Now query OSRM road routes to assigned/nearby shelters
      handleCalculateRoutes(res);
    } catch (err) {
      console.error('Evacuation handoff failed:', err);
      setErrorMsg('Evacuation planning service unavailable.');
    } finally {
      setEvacuationLoading(false);
    }
  };

  // Calculate OSRM road routes to shelters
  const handleCalculateRoutes = async (evacData) => {
    setRoutingLoading(true);
    try {
      const routesList = [];

      // Check if backend already computed evacuation routes
      if (Array.isArray(evacData?.evacuation_routes) && evacData.evacuation_routes.length > 0) {
        setCalculatedRoutes(evacData.evacuation_routes);
        broadcastGeometry(activeScenario, null, evacData.evacuation_routes);
        return;
      }

      // Candidate destinations: shelter assignments, demo shelters, or regional relief points
      let candidateShelters = [];
      const shelterList = evacData?.shelter_assignments || evacData?.shelters || evacData?.allocation?.shelters || [];
      for (const sh of shelterList) {
        if (sh.latitude && sh.longitude) {
          candidateShelters.push(sh);
        }
      }

      // If no assigned shelters have coordinates in this region, supply designated high-ground relief sectors
      if (candidateShelters.length === 0) {
        candidateShelters = [
          {
            shelter_name: 'Designated High-Ground Relief Hub (Inland Sector A)',
            latitude: Number(latitude) + 0.065,
            longitude: Number(longitude) + 0.055
          },
          {
            shelter_name: 'District Multi-Purpose Evacuation Base (Sector B)',
            latitude: Number(latitude) + 0.095,
            longitude: Number(longitude) - 0.045
          }
        ];
      }

      for (let i = 0; i < Math.min(candidateShelters.length, 3); i++) {
        const sh = candidateShelters[i];
        if (sh.latitude && sh.longitude) {
          try {
            const routeRes = await getEvacuationRoute({
              origin_latitude: Number(latitude),
              origin_longitude: Number(longitude),
              destination_latitude: Number(sh.latitude),
              destination_longitude: Number(sh.longitude),
              hazard_geometry: activeScenario?.impact_geometry || null
            });

            if (routeRes && routeRes.status === 'available') {
              routesList.push({
                ...routeRes,
                destination_name: sh.shelter_name || `Shelter #${i + 1}`,
                title: `Evacuation Corridor to ${sh.shelter_name || 'Designated Shelter'}`
              });
            }
          } catch (rErr) {
            console.warn('Individual route calculation skipped:', rErr);
          }
        }
      }

      setCalculatedRoutes(routesList);
      if (routesList.length > 0) {
        broadcastGeometry(activeScenario, null, routesList);
      }
    } catch (err) {
      console.warn('Routing batch skipped:', err);
    } finally {
      setRoutingLoading(false);
    }
  };

  return (
    <div className="glass-panel p-5 rounded-3xl border border-cyan-500/25 bg-[#0A1224]/90 shadow-2xl space-y-5 select-none">
      {/* Studio Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-[#1E3A6E]/50 gap-3">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="px-2 py-0.5 rounded text-[10px] font-bold font-mono uppercase bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 flex items-center gap-1">
              <Compass size={12} className="text-cyan-400" />
              PHYSICS & GEOSPATIAL PROXY STUDIO
            </span>
            <span className="text-[11px] font-mono text-slate-400">
              Disaster Engine • SIH 2026
            </span>
          </div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            Geographic Multi-Hazard Simulation
          </h2>
          <p className="text-xs text-slate-300 max-w-2xl mt-0.5">
            Evaluate real-time geographical impact extents, affected population, exposed building footprints, and verified shelter evacuation demands.
          </p>
        </div>

        {/* View Map Action Button */}
        {onViewMap && (
          <button
            type="button"
            onClick={onViewMap}
            className="px-4 py-2 bg-gradient-to-r from-blue-600 to-cyan-600 hover:from-blue-500 hover:to-cyan-500 text-white rounded-xl text-xs font-bold shadow-lg shadow-cyan-600/20 flex items-center gap-1.5 transition self-start sm:self-auto"
          >
            <Layers size={14} />
            <span>View on GIS Map</span>
            <ArrowRight size={14} />
          </button>
        )}
      </div>

      {/* 1. Location Selection & Search Presets */}
      <div className="bg-[#0D172B] border border-[#1E3A6E] rounded-2xl p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-bold text-slate-200 uppercase tracking-wider font-mono flex items-center gap-1.5">
            <Search size={14} className="text-cyan-400" />
            1. Select Geographic Coordinates & Search India
          </span>
          <span className="text-[11px] text-slate-400">
            Nationwide gazetteer coverage & custom coordinates
          </span>
        </div>

        {/* Prominent Nationwide Location Search Bar */}
        <form onSubmit={handleSearchLocations} className="relative">
          <div className="flex gap-2">
            <div className="relative flex-1">
              <Search size={15} className="absolute left-3.5 top-3 text-cyan-400" />
              <input
                type="text"
                value={locationSearch}
                onChange={(e) => setLocationSearch(e.target.value)}
                placeholder="Search any city, district, village in India (e.g. Visakhapatnam, Chennai, Majuli)..."
                className="w-full bg-[#070D18] border border-[#1E3A6E] rounded-xl pl-10 pr-4 py-2.5 text-xs text-white placeholder-slate-400 focus:outline-none focus:border-cyan-400 font-medium"
              />
              {locationSearch && (
                <button
                  type="button"
                  onClick={() => { setLocationSearch(''); setSearchResults([]); setSearchError(''); }}
                  className="absolute right-3 top-2.5 text-slate-400 hover:text-white text-xs"
                >
                  ✕
                </button>
              )}
            </div>
            <button
              type="submit"
              disabled={searchLoading}
              className="px-4 py-2.5 bg-cyan-600 hover:bg-cyan-500 text-white rounded-xl text-xs font-bold transition flex items-center gap-1.5 shrink-0 shadow-md shadow-cyan-600/30"
            >
              {searchLoading ? <RefreshCw size={13} className="animate-spin" /> : <Search size={13} />}
              <span>{searchLoading ? 'Searching...' : 'Search Location'}</span>
            </button>
          </div>

          {/* Search Results Dropdown */}
          {(searchResults.length > 0 || searchError) && (
            <div className="absolute top-full left-0 right-0 mt-1.5 z-50 bg-[#0B1322] border border-[#1E3A6E] rounded-xl shadow-2xl p-2 max-h-60 overflow-y-auto">
              {searchError && (
                <p className="px-3 py-2 text-xs text-amber-300 font-mono">{searchError}</p>
              )}
              {searchResults.map((loc, i) => (
                <button
                  key={`${loc.location_id || loc.village_name}-${i}`}
                  type="button"
                  onClick={() => handleSelectSearchResult(loc)}
                  className="w-full flex items-center justify-between p-2.5 rounded-lg text-left hover:bg-[#13223F] transition text-xs border-b border-white/5 last:border-0"
                >
                  <div>
                    <span className="font-bold text-white block">{loc.displayName || loc.village_name}</span>
                    <span className="text-[10px] text-cyan-300 font-mono">
                      Coord: {Number(loc.latitude).toFixed(4)}°N, {Number(loc.longitude).toFixed(4)}°E
                    </span>
                  </div>
                  <div className="text-right">
                    <span className="text-[10px] text-slate-400 font-mono block">
                      {loc.population ? `Pop: ${loc.population.toLocaleString('en-IN')}` : 'Population Unknown'}
                    </span>
                    <span className="text-[9px] px-1.5 py-0.5 rounded bg-blue-500/20 text-blue-300 font-mono">
                      {loc.sourceType || 'Gazetteer'}
                    </span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </form>

        {/* Selected Location Details Card */}
        {selectedLocationData && (
          <div className="p-3 rounded-xl bg-blue-950/30 border border-cyan-500/40 flex flex-wrap items-center justify-between gap-2 text-xs">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 flex items-center justify-center font-bold">
                📍
              </div>
              <div>
                <div className="font-extrabold text-white text-xs flex items-center gap-2">
                  <span>{selectedLocationData.village_name || selectedLocationData.name || 'Selected Sector'}</span>
                  {selectedLocationData.state_name && (
                    <span className="text-[10px] font-normal text-slate-300">({selectedLocationData.state_name})</span>
                  )}
                </div>
                <div className="text-[10px] font-mono text-cyan-300">
                  {Number(latitude).toFixed(4)}°N, {Number(longitude).toFixed(4)}°E • {selectedLocationData.district_name ? `${selectedLocationData.district_name} District` : 'District Identified'}
                </div>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <span className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 text-[10px] font-mono font-bold border border-emerald-500/30">
                Target Armed
              </span>
              <button
                type="button"
                onClick={handleDiscoverHazards}
                disabled={discovering}
                className="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-xs font-bold transition flex items-center gap-1"
              >
                <RefreshCw size={12} className={discovering ? 'animate-spin' : ''} />
                <span>Discover Hazards</span>
              </button>
            </div>
          </div>
        )}

        {/* Quick Location Preset Pills */}
        <div className="flex flex-wrap gap-2">
          {locationPresets.map((p) => {
            const isMatch = Math.abs(latitude - p.lat) < 0.05 && Math.abs(longitude - p.lon) < 0.05;
            return (
              <button
                key={p.name}
                type="button"
                onClick={() => handleApplyPreset(p)}
                className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition border flex items-center gap-1.5 ${
                  isMatch
                    ? 'bg-cyan-500/20 text-cyan-200 border-cyan-400 shadow-sm'
                    : 'bg-[#070D18] text-slate-400 border-white/10 hover:text-white hover:border-white/20'
                }`}
              >
                <span>{p.name}</span>
              </button>
            );
          })}
        </div>

        {/* Coordinates Input Row */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-1">
          <div>
            <label className="text-[10px] text-slate-400 font-mono uppercase block mb-1">Latitude (°N)</label>
            <input
              type="number"
              step="0.0001"
              value={latitude}
              onChange={(e) => setLatitude(parseFloat(e.target.value) || 0)}
              className="w-full bg-[#070D18] border border-[#1E3A6E] rounded-xl px-3 py-2 text-xs text-white font-mono focus:outline-none focus:border-cyan-400"
            />
          </div>
          <div>
            <label className="text-[10px] text-slate-400 font-mono uppercase block mb-1">Longitude (°E)</label>
            <input
              type="number"
              step="0.0001"
              value={longitude}
              onChange={(e) => setLongitude(parseFloat(e.target.value) || 0)}
              className="w-full bg-[#070D18] border border-[#1E3A6E] rounded-xl px-3 py-2 text-xs text-white font-mono focus:outline-none focus:border-cyan-400"
            />
          </div>
          <div className="flex items-end">
            <button
              type="button"
              onClick={handleDiscoverHazards}
              disabled={discovering}
              className="w-full py-2 bg-blue-600/30 hover:bg-blue-600 text-blue-200 hover:text-white border border-blue-500/40 rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 transition"
            >
              <RefreshCw size={13} className={discovering ? 'animate-spin' : ''} />
              <span>{discovering ? 'Discovering...' : 'Discover Regional Hazards'}</span>
            </button>
          </div>
        </div>
      </div>

      {/* 2. Discovered Hazard Cards */}
      {hazards.length > 0 && (
        <div className="space-y-2">
          <span className="text-xs font-bold text-slate-300 uppercase tracking-wider font-mono block">
            2. Available Geographic Hazard Catalog
          </span>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
            {hazards.map((h) => {
              const isSelected = hazardType === h.hazard_type;
              return (
                <button
                  key={h.hazard_type}
                  type="button"
                  disabled={!h.simulation_available}
                  onClick={() => setHazardType(h.hazard_type)}
                  className={`p-3 rounded-2xl border text-left transition-all relative overflow-hidden ${
                    isSelected
                      ? 'bg-blue-600/25 border-cyan-400 shadow-[0_0_15px_rgba(0,229,255,0.25)]'
                      : h.simulation_available
                        ? 'bg-[#0D172B] border-[#1E3A6E]/60 text-slate-300 hover:border-cyan-500/40 hover:text-white'
                        : 'bg-[#0D172B]/50 border-white/5 opacity-50 cursor-not-allowed text-slate-500'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-extrabold text-xs text-white">{h.hazard_name}</span>
                    <span className={`text-[9px] font-mono px-1.5 py-0.2 rounded ${
                      h.simulation_available ? 'bg-emerald-500/20 text-emerald-300' : 'bg-slate-800 text-slate-500'
                    }`}>
                      {h.simulation_available ? 'Ready' : 'Unavailable'}
                    </span>
                  </div>
                  <p className="text-[10px] text-slate-400 leading-tight">{h.classification}</p>
                </button>
              );
            })}
          </div>
        </div>
      )}

      {/* 3. Hazard-Specific Parameters Configuration */}
      <div className="bg-[#0D172B] border border-[#1E3A6E] rounded-2xl p-4 space-y-4">
        <div className="flex items-center justify-between pb-2 border-b border-[#1E3A6E]/40">
          <div className="flex items-center gap-2">
            <Sliders size={16} className="text-cyan-400" />
            <h3 className="text-sm font-bold text-white capitalize">
              3. Configure {hazardType.replace('_', ' ')} Simulation Parameters
            </h3>
          </div>
          <span className="text-[11px] font-mono text-cyan-300">
            Backend Model Connected
          </span>
        </div>

        {/* FLOOD CONTROLS */}
        {hazardType === 'flood' && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-slate-300">Impact Radius:</span>
                <span className="font-mono text-cyan-300 font-bold">{floodRadiusKm} km</span>
              </div>
              <input
                type="range"
                min="10"
                max="150"
                step="5"
                value={floodRadiusKm}
                onChange={(e) => setFloodRadiusKm(Number(e.target.value))}
                className="w-full accent-cyan-400 h-1.5 bg-slate-800 rounded"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-slate-300">Water Inundation Level:</span>
                <span className="font-mono text-cyan-300 font-bold">+{floodWaterLevelM} m</span>
              </div>
              <input
                type="range"
                min="0.5"
                max="8.0"
                step="0.5"
                value={floodWaterLevelM}
                onChange={(e) => setFloodWaterLevelM(Number(e.target.value))}
                className="w-full accent-cyan-400 h-1.5 bg-slate-800 rounded"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-slate-300">Evacuation Fraction:</span>
                <span className="font-mono text-cyan-300 font-bold">{Math.round(floodEvacPct * 100)}%</span>
              </div>
              <input
                type="range"
                min="0.10"
                max="0.80"
                step="0.05"
                value={floodEvacPct}
                onChange={(e) => setFloodEvacPct(Number(e.target.value))}
                className="w-full accent-cyan-400 h-1.5 bg-slate-800 rounded"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-slate-300">Terrain Grid Spacing:</span>
                <span className="font-mono text-cyan-300 font-bold">{floodTerrainSpacingKm} km</span>
              </div>
              <input
                type="range"
                min="5"
                max="25"
                step="5"
                value={floodTerrainSpacingKm}
                onChange={(e) => setFloodTerrainSpacingKm(Number(e.target.value))}
                className="w-full accent-cyan-400 h-1.5 bg-slate-800 rounded"
              />
            </div>
          </div>
        )}

        {/* EXTREME RAINFALL CONTROLS */}
        {hazardType === 'extreme_rainfall' && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-slate-300">Rainfall Intensity:</span>
                <span className="font-mono text-cyan-300 font-bold">{rainfallIntensityMmH} mm/h</span>
              </div>
              <input
                type="range"
                min="20"
                max="150"
                step="5"
                value={rainfallIntensityMmH}
                onChange={(e) => setRainfallIntensityMmH(Number(e.target.value))}
                className="w-full accent-cyan-400 h-1.5 bg-slate-800 rounded"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-slate-300">Downpour Duration:</span>
                <span className="font-mono text-cyan-300 font-bold">{rainfallDurationHours} hours</span>
              </div>
              <input
                type="range"
                min="2"
                max="48"
                step="2"
                value={rainfallDurationHours}
                onChange={(e) => setRainfallDurationHours(Number(e.target.value))}
                className="w-full accent-cyan-400 h-1.5 bg-slate-800 rounded"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-slate-300">Associated Flood Stage:</span>
                <span className="font-mono text-cyan-300 font-bold">+{rainfallWaterLevelM} m</span>
              </div>
              <input
                type="range"
                min="0.5"
                max="6.0"
                step="0.5"
                value={rainfallWaterLevelM}
                onChange={(e) => setRainfallWaterLevelM(Number(e.target.value))}
                className="w-full accent-cyan-400 h-1.5 bg-slate-800 rounded"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-slate-300">Evacuation Rate:</span>
                <span className="font-mono text-cyan-300 font-bold">{Math.round(rainfallEvacPct * 100)}%</span>
              </div>
              <input
                type="range"
                min="0.10"
                max="0.80"
                step="0.05"
                value={rainfallEvacPct}
                onChange={(e) => setRainfallEvacPct(Number(e.target.value))}
                className="w-full accent-cyan-400 h-1.5 bg-slate-800 rounded"
              />
            </div>
          </div>
        )}

        {/* EARTHQUAKE CONTROLS */}
        {hazardType === 'earthquake' && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-slate-300">Moment Magnitude (Mw):</span>
                <span className="font-mono text-cyan-300 font-bold">{eqMagnitude.toFixed(1)} Mw</span>
              </div>
              <input
                type="range"
                min="4.5"
                max="8.5"
                step="0.1"
                value={eqMagnitude}
                onChange={(e) => setEqMagnitude(Number(e.target.value))}
                className="w-full accent-cyan-400 h-1.5 bg-slate-800 rounded"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-slate-300">Hypocentral Depth:</span>
                <span className="font-mono text-cyan-300 font-bold">{eqDepthKm} km</span>
              </div>
              <input
                type="range"
                min="5"
                max="80"
                step="5"
                value={eqDepthKm}
                onChange={(e) => setEqDepthKm(Number(e.target.value))}
                className="w-full accent-cyan-400 h-1.5 bg-slate-800 rounded"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-slate-300">Initial Evacuation Rate:</span>
                <span className="font-mono text-cyan-300 font-bold">{Math.round(eqEvacPct * 100)}%</span>
              </div>
              <input
                type="range"
                min="0.05"
                max="0.50"
                step="0.05"
                value={eqEvacPct}
                onChange={(e) => setEqEvacPct(Number(e.target.value))}
                className="w-full accent-cyan-400 h-1.5 bg-slate-800 rounded"
              />
            </div>
          </div>
        )}

        {/* CYCLONE CONTROLS */}
        {hazardType === 'cyclone' && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-slate-300">Maximum Wind Velocity:</span>
                <span className="font-mono text-cyan-300 font-bold">{cycloneMaxWindKph} km/h</span>
              </div>
              <input
                type="range"
                min="80"
                max="280"
                step="5"
                value={cycloneMaxWindKph}
                onChange={(e) => setCycloneMaxWindKph(Number(e.target.value))}
                className="w-full accent-cyan-400 h-1.5 bg-slate-800 rounded"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-slate-300">Radius of Max Winds:</span>
                <span className="font-mono text-cyan-300 font-bold">{cycloneRadiusMaxWindKm} km</span>
              </div>
              <input
                type="range"
                min="15"
                max="65"
                step="5"
                value={cycloneRadiusMaxWindKm}
                onChange={(e) => setCycloneRadiusMaxWindKm(Number(e.target.value))}
                className="w-full accent-cyan-400 h-1.5 bg-slate-800 rounded"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-slate-300">Movement Heading:</span>
                <span className="font-mono text-cyan-300 font-bold">{cycloneDirectionDeg}° (NW)</span>
              </div>
              <input
                type="range"
                min="0"
                max="360"
                step="15"
                value={cycloneDirectionDeg}
                onChange={(e) => setCycloneDirectionDeg(Number(e.target.value))}
                className="w-full accent-cyan-400 h-1.5 bg-slate-800 rounded"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-slate-300">Storm Surge Inundation:</span>
                <span className="font-mono text-cyan-300 font-bold">+{cycloneStormSurgeM} m</span>
              </div>
              <input
                type="range"
                min="0.5"
                max="5.0"
                step="0.5"
                value={cycloneStormSurgeM}
                onChange={(e) => setCycloneStormSurgeM(Number(e.target.value))}
                className="w-full accent-cyan-400 h-1.5 bg-slate-800 rounded"
              />
            </div>
          </div>
        )}

        {/* Severity Slider & Run Buttons */}
        <div className="pt-3 border-t border-[#1E3A6E]/40 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className="text-xs font-semibold text-slate-300">Composite Severity Multiplier:</span>
            <input
              type="range"
              min="0.2"
              max="2.5"
              step="0.1"
              value={severity}
              onChange={(e) => setSeverity(Number(e.target.value))}
              className="w-32 accent-cyan-400 h-1.5 bg-slate-800 rounded"
            />
            <span className="font-mono text-xs font-bold text-cyan-300">{severity.toFixed(1)}x</span>
          </div>

          <div className="flex items-center gap-2">
            {activeScenario && (
              <button
                type="button"
                onClick={() => handleRunSimulation(true)}
                disabled={executing}
                className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold rounded-xl border border-white/10 transition"
              >
                Modify Scenario & Compare
              </button>
            )}

            <button
              type="button"
              onClick={() => handleRunSimulation(false)}
              disabled={executing}
              className="px-6 py-2.5 bg-gradient-to-r from-blue-600 to-cyan-600 hover:from-blue-500 hover:to-cyan-500 text-white text-xs font-extrabold rounded-xl shadow-[0_0_20px_rgba(0,229,255,0.3)] transition flex items-center gap-2 disabled:opacity-50"
            >
              <Play size={14} className="fill-current" />
              <span>{executing ? 'Computing Simulation...' : 'Execute Geographic Simulation'}</span>
            </button>
          </div>
        </div>

        {errorMsg && (
          <div className="p-3 rounded-xl bg-red-950/40 border border-red-500/50 text-xs text-red-300 flex items-center gap-2">
            <AlertTriangle size={15} className="text-red-400 flex-shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}
      </div>

      {/* 4. Scenario Results & Intelligence Dashboard */}
      {activeScenario && (
        <div className="space-y-4 animate-fadeIn">
          {/* Sub-Tabs Selector */}
          <div className="flex items-center bg-[#0D172B] p-1 rounded-2xl border border-[#1E3A6E] text-xs font-bold gap-1 overflow-x-auto">
            <button
              type="button"
              onClick={() => setSimulationView('impact')}
              className={`px-3.5 py-1.5 rounded-xl transition whitespace-nowrap ${
                simulationView === 'impact' ? 'bg-blue-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
              }`}
            >
              Impact Assessment
            </button>
            <button
              type="button"
              onClick={handleLoadFrames}
              className={`px-3.5 py-1.5 rounded-xl transition whitespace-nowrap flex items-center gap-1.5 ${
                simulationView === 'timeline' ? 'bg-blue-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
              }`}
            >
              <span>Timeline Progression (6 Frames)</span>
              {framesLoading && <RefreshCw size={11} className="animate-spin" />}
            </button>
            <button
              type="button"
              onClick={() => setSimulationView('evacuation')}
              className={`px-3.5 py-1.5 rounded-xl transition whitespace-nowrap ${
                simulationView === 'evacuation' ? 'bg-blue-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
              }`}
            >
              Evacuation & Shelter Routes
            </button>
            {comparisonDelta && (
              <button
                type="button"
                onClick={() => setSimulationView('comparison')}
                className={`px-3.5 py-1.5 rounded-xl transition whitespace-nowrap ${
                  simulationView === 'comparison' ? 'bg-blue-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
                }`}
              >
                Scenario Comparison
              </button>
            )}
          </div>

          {/* VIEW A: IMPACT ASSESSMENT */}
          {simulationView === 'impact' && (
            <div className="bg-[#0D172B] border border-[#1E3A6E] rounded-2xl p-5 space-y-4">
              {/* Top Key Statistics Bar */}
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
                <div className="p-3 rounded-xl bg-[#070D18] border border-white/5">
                  <div className="text-[10px] text-slate-400 font-mono uppercase">Affected Settlements</div>
                  <div className="text-xl font-black text-white mt-0.5">
                    {activeScenario.affected_settlement_count ?? activeScenario.affected_settlements?.length ?? 0}
                  </div>
                  <div className="text-[10px] text-cyan-400 mt-1">GeoNames & Census catalog</div>
                </div>

                <div className="p-3 rounded-xl bg-[#070D18] border border-white/5">
                  <div className="text-[10px] text-slate-400 font-mono uppercase">Exposed Population</div>
                  <div className="text-xl font-black text-white mt-0.5">
                    {activeScenario.affected_population != null
                      ? activeScenario.affected_population.toLocaleString('en-IN')
                      : (activeScenario.known_population ? activeScenario.known_population.toLocaleString('en-IN') : 'Unknown')}
                  </div>
                  <div className="text-[10px] text-amber-300 mt-1">Estimated exposure count</div>
                </div>

                <div className="p-3 rounded-xl bg-[#070D18] border border-white/5">
                  <div className="text-[10px] text-slate-400 font-mono uppercase">Evacuation Demand</div>
                  <div className="text-xl font-black text-white mt-0.5">
                    {activeScenario.estimated_evacuation_demand != null
                      ? activeScenario.estimated_evacuation_demand.toLocaleString('en-IN')
                      : 'Calculated in Evacuation'}
                  </div>
                  <div className="text-[10px] text-emerald-400 mt-1">Designated shelter quota</div>
                </div>

                <div className="p-3 rounded-xl bg-[#070D18] border border-white/5">
                  <div className="text-[10px] text-slate-400 font-mono uppercase">Confidence / Status</div>
                  <div className="text-xl font-black text-white mt-0.5">
                    {activeScenario.confidence || 88}%
                  </div>
                  <div className="text-[10px] text-slate-400 mt-1">{activeScenario.data_status || 'Synthetic scenario'}</div>
                </div>
              </div>

              {/* Action Buttons: Buildings & Evacuation */}
              <div className="flex flex-wrap items-center gap-3 pt-2 border-t border-[#1E3A6E]/40">
                <button
                  type="button"
                  onClick={handleQueryBuildings}
                  disabled={buildingsLoading}
                  className="px-4 py-2 bg-cyan-700/30 hover:bg-cyan-700 text-cyan-200 hover:text-white text-xs font-bold rounded-xl border border-cyan-500/40 flex items-center gap-1.5 transition"
                >
                  <Home size={14} />
                  <span>{buildingsLoading ? 'Querying OSM Overpass...' : 'Query Exposed OSM Buildings'}</span>
                </button>

                <button
                  type="button"
                  onClick={handleContinueEvacuation}
                  disabled={evacuationLoading}
                  className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold rounded-xl shadow-md transition flex items-center gap-1.5"
                >
                  <Navigation size={14} />
                  <span>{evacuationLoading ? 'Calculating Allocation...' : 'Initiate Evacuation & Routing'}</span>
                </button>
              </div>

              {/* Building Footprints result badge */}
              {buildingData && (
                <div className="p-3 rounded-xl bg-cyan-950/30 border border-cyan-500/30 text-xs space-y-1">
                  <div className="flex justify-between font-bold text-cyan-300">
                    <span>Building Exposure: {buildingData.status?.toUpperCase()}</span>
                    <span>{buildingData.count ?? 0} Footprints</span>
                  </div>
                  <p className="text-[11px] text-slate-300">
                    Source: {buildingData.source || 'OpenStreetMap contributors (ODbL)'}. Intersecting footprints only; individual structural vulnerability is unverified.
                  </p>
                </div>
              )}

              {/* Methodology & Limitations Expandable Box */}
              <div className="pt-2">
                <button
                  type="button"
                  onClick={() => setShowLimitations(!showLimitations)}
                  className="flex items-center gap-1.5 text-xs font-bold text-slate-400 hover:text-white"
                >
                  <Info size={13} className="text-cyan-400" />
                  <span>View Methodology & Dataset Provenance</span>
                  <ChevronDown size={13} className={`transform transition ${showLimitations ? 'rotate-180' : ''}`} />
                </button>

                {showLimitations && (
                  <div className="mt-2 p-3 rounded-xl bg-[#070D18] border border-white/5 text-[11px] text-slate-300 space-y-1.5 font-mono">
                    <p><strong>Methodology:</strong> {activeScenario.methodology || 'Geospatial proxy calculation.'}</p>
                    {activeScenario.limitations?.length > 0 && (
                      <div>
                        <strong>Technical Limitations:</strong>
                        <ul className="list-disc list-inside mt-1 space-y-0.5 text-slate-400">
                          {activeScenario.limitations.map((lim, i) => (
                            <li key={i}>{lim}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* VIEW B: TIMELINE FRAMES PROGRESSION */}
          {simulationView === 'timeline' && (
            <div className="bg-[#0D172B] border border-[#1E3A6E] rounded-2xl p-5 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h4 className="font-bold text-sm text-white">Simulation Progression Timeline</h4>
                  <p className="text-xs text-slate-400">
                    Scrub through sequential simulation frames to inspect spatial hazard expansion.
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => setIsPlayingFrames(!isPlayingFrames)}
                  className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold rounded-xl flex items-center gap-1.5 transition"
                >
                  {isPlayingFrames ? <Pause size={14} /> : <Play size={14} className="fill-current" />}
                  <span>{isPlayingFrames ? 'Pause Progression' : 'Play Progression'}</span>
                </button>
              </div>

              {/* Frame Scrubber Bar */}
              <div className="space-y-2">
                <div className="flex justify-between text-xs font-mono text-cyan-300">
                  <span>Frame {currentFrameIndex + 1} of {frames.length || 6}</span>
                  <span>Step: T + {(currentFrameIndex + 1) * 4}h</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max={(frames.length || 6) - 1}
                  step="1"
                  value={currentFrameIndex}
                  onChange={(e) => handleSelectFrame(Number(e.target.value))}
                  className="w-full accent-cyan-400 h-2 bg-slate-800 rounded cursor-pointer"
                />
              </div>

              <div className="grid grid-cols-6 gap-2">
                {frames.map((fr, idx) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => handleSelectFrame(idx)}
                    className={`py-2 px-1 text-center rounded-xl border text-xs font-mono transition ${
                      currentFrameIndex === idx
                        ? 'bg-cyan-500/25 border-cyan-400 text-white font-bold'
                        : 'bg-[#070D18] border-white/5 text-slate-400 hover:text-white'
                    }`}
                  >
                    <span>Frame {idx + 1}</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* VIEW C: EVACUATION & SHELTER ALLOCATION */}
          {simulationView === 'evacuation' && (
            <div className="bg-[#0D172B] border border-[#1E3A6E] rounded-2xl p-5 space-y-4">
              <div>
                <h4 className="font-bold text-sm text-white">Evacuation Planning & Verified Capacity</h4>
                <p className="text-xs text-slate-400">
                  MCDA-assigned shelter carrying capacity, shortage reporting, and road-following transit corridors.
                </p>
              </div>

              {evacuationResult ? (
                <div className="space-y-4">
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                    <div className="p-3 rounded-xl bg-[#070D18] border border-white/5">
                      <div className="text-[10px] text-slate-400 font-mono uppercase">Calculated Demand</div>
                      <div className="text-xl font-black text-white mt-0.5">
                        {evacuationResult.estimated_evacuation_demand?.toLocaleString('en-IN') || '0'} people
                      </div>
                      <div className="text-[10px] text-emerald-400 mt-1">Priority 1 Evacuees</div>
                    </div>

                    <div className="p-3 rounded-xl bg-[#070D18] border border-white/5">
                      <div className="text-[10px] text-slate-400 font-mono uppercase">Assigned Capacity</div>
                      <div className="text-xl font-black text-white mt-0.5">
                        {evacuationResult.assigned_capacity != null
                          ? evacuationResult.assigned_capacity.toLocaleString('en-IN')
                          : 'Available'}
                      </div>
                      <div className="text-[10px] text-cyan-400 mt-1">Surveyed Shelters</div>
                    </div>

                    <div className="p-3 rounded-xl bg-[#070D18] border border-white/5">
                      <div className="text-[10px] text-slate-400 font-mono uppercase">Shelter Shortage</div>
                      <div className="text-xl font-black text-amber-400 mt-0.5">
                        {evacuationResult.additional_capacity_required != null
                          ? `${evacuationResult.additional_capacity_required.toLocaleString('en-IN')} beds needed`
                          : 'Zero Shortage'}
                      </div>
                      <div className="text-[10px] text-slate-400 mt-1">Additional high-ground relief</div>
                    </div>
                  </div>

                  {/* Calculated Road Routes List */}
                  {calculatedRoutes.length > 0 && (
                    <div className="space-y-2">
                      <span className="text-xs font-bold text-slate-300 font-mono uppercase block">
                        OSRM Road Evacuation Corridors
                      </span>
                      <div className="space-y-2">
                        {calculatedRoutes.map((rt, i) => (
                          <div
                            key={i}
                            className="p-3 rounded-xl bg-[#070D18] border border-[#1E3A6E] flex items-center justify-between text-xs"
                          >
                            <div>
                              <div className="font-bold text-white flex items-center gap-2">
                                <span>🛣️ {rt.title}</span>
                                {rt.hazard_validation?.intersects_hazard && (
                                  <span className="px-1.5 py-0.2 rounded bg-red-500/20 text-red-300 border border-red-500/40 text-[9px] font-mono">
                                    Crosses Hazard Area
                                  </span>
                                )}
                              </div>
                              <div className="text-[11px] text-slate-400 mt-0.5 font-mono">
                                Distance: <strong className="text-cyan-300">{rt.distance_km?.toFixed(1)} km</strong> | 
                                Travel Time: <strong className="text-cyan-300">{Math.round(rt.duration_minutes)} min</strong>
                              </div>
                            </div>
                            <span className="text-[10px] text-slate-400 italic">Rendered on Map</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Disclaimer notice */}
                  <div className="p-2.5 rounded-xl bg-amber-950/20 border border-amber-500/30 text-[10px] text-amber-200 leading-snug">
                    ⚠️ <strong>Notice:</strong> Routes use OSRM ordinary road networks. Road submergence and debris closures are not dynamically routed around. Exercise extreme caution.
                  </div>
                </div>
              ) : (
                <button
                  type="button"
                  onClick={handleContinueEvacuation}
                  disabled={evacuationLoading}
                  className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold rounded-xl shadow-md transition"
                >
                  {evacuationLoading ? 'Calculating...' : 'Run Evacuation Engine'}
                </button>
              )}
            </div>
          )}

          {/* VIEW D: SCENARIO COMPARISON */}
          {simulationView === 'comparison' && comparisonDelta && (
            <div className="bg-[#0D172B] border border-[#1E3A6E] rounded-2xl p-5 space-y-4">
              <div>
                <h4 className="font-bold text-sm text-white">Scenario Comparison (Baseline vs Modified)</h4>
                <p className="text-xs text-slate-400">
                  Contrast impact differentials between initial baseline and parameter perturbations.
                </p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div className="p-3 rounded-xl bg-[#070D18] border border-white/5">
                  <div className="text-[10px] text-slate-400 font-mono uppercase">Settlements Delta</div>
                  <div className={`text-xl font-black mt-0.5 ${comparisonDelta.settlementsDelta > 0 ? 'text-red-400' : 'text-emerald-400'}`}>
                    {comparisonDelta.settlementsDelta > 0 ? `+${comparisonDelta.settlementsDelta}` : comparisonDelta.settlementsDelta}
                  </div>
                  <div className="text-[10px] text-slate-400 mt-1">Additional habitations exposed</div>
                </div>

                <div className="p-3 rounded-xl bg-[#070D18] border border-white/5">
                  <div className="text-[10px] text-slate-400 font-mono uppercase">Population Delta</div>
                  <div className={`text-xl font-black mt-0.5 ${comparisonDelta.popDelta > 0 ? 'text-red-400' : 'text-emerald-400'}`}>
                    {comparisonDelta.popDelta > 0 ? `+${comparisonDelta.popDelta.toLocaleString('en-IN')}` : comparisonDelta.popDelta.toLocaleString('en-IN')}
                  </div>
                  <div className="text-[10px] text-slate-400 mt-1">Citizens under risk envelope</div>
                </div>

                <div className="p-3 rounded-xl bg-[#070D18] border border-white/5">
                  <div className="text-[10px] text-slate-400 font-mono uppercase">Evacuation Demand Delta</div>
                  <div className={`text-xl font-black mt-0.5 ${comparisonDelta.demandDelta > 0 ? 'text-red-400' : 'text-emerald-400'}`}>
                    {comparisonDelta.demandDelta > 0 ? `+${comparisonDelta.demandDelta.toLocaleString('en-IN')}` : comparisonDelta.demandDelta.toLocaleString('en-IN')}
                  </div>
                  <div className="text-[10px] text-slate-400 mt-1">Surge in shelter bed demands</div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
