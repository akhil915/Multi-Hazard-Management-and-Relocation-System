import React, { useState, useEffect, useRef } from 'react';
import { 
  MapContainer, 
  TileLayer, 
  Marker, 
  Popup, 
  Circle, 
  Polyline, 
  GeoJSON, 
  CircleMarker,
  useMap 
} from 'react-leaflet';
import L from 'leaflet';
import { 
  Layers, 
  ShieldAlert, 
  Compass, 
  Sliders, 
  Activity,
  CheckCircle2,
  AlertTriangle,
  Info
} from 'lucide-react';
import { calculateSettlementRisk } from '../utils/riskClassifier';

// Custom Map Controller to smoothly fly to selected locations
function MapController({ selectedLocation, geographicCenter, geographicGeometry }) {
  const map = useMap();
  useEffect(() => {
    if (geographicGeometry) {
      try {
        const layer = L.geoJSON(geographicGeometry);
        const bounds = layer.getBounds();
        if (bounds.isValid()) {
          map.fitBounds(bounds, { padding: [36, 36], maxZoom: 12 });
          return;
        }
      } catch (e) {
        // Fall back to center
      }
    }
    const center = geographicCenter || selectedLocation;
    if (center && center.latitude != null && center.longitude != null) {
      const lat = Number(center.latitude);
      const lon = Number(center.longitude);
      if (!isNaN(lat) && !isNaN(lon)) {
        const zoom = center.zoom || 9;
        map.flyTo([lat, lon], zoom, {
          duration: 1.2,
          easeLinearity: 0.25
        });
      }
    }
  }, [selectedLocation, geographicCenter, geographicGeometry, map]);
  return null;
}

function MapViewportReporter({ onViewportChange }) {
  const map = useMap();
  useEffect(() => {
    if (!onViewportChange) return undefined;
    const reportViewport = () => {
      const bounds = map.getBounds();
      onViewportChange({
        west: bounds.getWest(),
        south: bounds.getSouth(),
        east: bounds.getEast(),
        north: bounds.getNorth(),
        zoom: map.getZoom()
      });
    };
    reportViewport();
    map.on('moveend', reportViewport);
    return () => map.off('moveend', reportViewport);
  }, [map, onViewportChange]);
  return null;
}

function MapZoomTracker({ onZoomChange }) {
  const map = useMap();
  useEffect(() => {
    if (!onZoomChange) return undefined;
    const reportZoom = () => onZoomChange(map.getZoom());
    reportZoom();
    map.on('zoomend', reportZoom);
    return () => map.off('zoomend', reportZoom);
  }, [map, onZoomChange]);
  return null;
}

function FitMapToIndia({ boundaries }) {
  const map = useMap();
  useEffect(() => {
    if (boundaries.length === 0) return;
    try {
      const bounds = L.geoJSON({
        type: 'FeatureCollection',
        features: boundaries
      }).getBounds();
      if (bounds.isValid()) {
        map.fitBounds(bounds, { padding: [24, 24], maxZoom: 5 });
      }
    } catch (e) {
      // Ignore boundary fit error
    }
  }, [boundaries, map]);
  return null;
}

// Create custom colored div markers for Red, Yellow, and Green zones
const createRiskIcon = (loc, isSelected = false, customRisk = null) => {
  const risk = customRisk || calculateSettlementRisk(loc);
  const pulseClass = risk.tier === 'Critical' ? 'marker-critical shadow-[0_0_15px_rgba(239,68,68,0.85)]' : '';
  const borderClass = risk.tier === 'Critical' ? 'border-red-300' : risk.tier === 'High' ? 'border-orange-300' : risk.tier === 'Moderate' ? 'border-amber-300' : 'border-emerald-300';

  const html = `
    <div class="relative flex items-center justify-center ${isSelected ? 'scale-125 z-50' : ''}">
      <div class="w-8 h-8 rounded-full ${risk.bgClass} ${pulseClass} border-2 ${borderClass} flex items-center justify-center text-white font-black text-[11px] shadow-lg shadow-black/80 cursor-pointer">
        ${risk.score}
      </div>
      ${isSelected ? '<div class="absolute -top-1 -right-1 w-3.5 h-3.5 bg-cyan-400 border-2 border-white rounded-full animate-ping"></div>' : ''}
    </div>
  `;

  return L.divIcon({
    html,
    className: 'custom-risk-icon',
    iconSize: [32, 32],
    iconAnchor: [16, 16],
    popupAnchor: [0, -18]
  });
};

const shelterIcon = L.divIcon({
  html: `
    <div class="w-7 h-7 rounded-lg bg-blue-600 border-2 border-blue-200 flex items-center justify-center text-white text-xs shadow-md shadow-black/50 cursor-pointer">
      ⛺
    </div>
  `,
  className: 'custom-shelter-icon',
  iconSize: [28, 28],
  iconAnchor: [14, 14],
  popupAnchor: [0, -14]
});

const glofIcon = L.divIcon({
  html: `
    <div class="w-8 h-8 rounded-full bg-cyan-600 border-2 border-cyan-200 flex items-center justify-center text-white text-xs shadow-lg animate-pulse cursor-pointer">
      🏔️
    </div>
  `,
  className: 'custom-glof-icon',
  iconSize: [32, 32],
  iconAnchor: [16, 16],
  popupAnchor: [0, -16]
});

export default function GisMap({
  locations = [],
  stateBoundaries = [],
  rivers = [],
  shelters = [],
  glofLakes = [],
  selectedLocation = null,
  onSelectLocation,
  onViewportChange,
  onShowIndiaData,
  onOpenSimulation,
  geographicGeometry = null,
  geographicCenter = null,
  geographicZones = [],
  geographicBuildings = [],
  cycloneTrack = null,
  cycloneWindZones = [],
  cycloneWindVectors = [],
  evacuationRoutes = [],
  exposedSettlements = [],
  dynamicRedRadiusKm = 0,
  dynamicYellowRadiusKm = 0
}) {
  const [showBuffers, setShowBuffers] = useState(true);
  const [showRivers, setShowRivers] = useState(true);
  const [showShelters, setShowShelters] = useState(true);
  const [showGlof, setShowGlof] = useState(true);
  const [showRoutes, setShowRoutes] = useState(true);
  const [showBuildings, setShowBuildings] = useState(true);
  const [showExposed, setShowExposed] = useState(true);
  const [baseMap, setBaseMap] = useState('dark');

  // Tile Providers (High-speed, 100% Watermark-free)
  const tileLayers = {
    dark: {
      url: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}',
      attribution: '&copy; Esri &mdash; Esri, DeLorme, NAVTEQ'
    },
    topo: {
      url: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
      attribution: '&copy; OpenStreetMap contributors'
    },
    satellite: {
      url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
      attribution: '&copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS'
    }
  };

  const defaultCenter = [22.7, 82.5];
  const defaultZoom = 4.5;
  const [currentZoom, setCurrentZoom] = useState(defaultZoom);

  // Real-time Dynamic Risk Evaluator based on live slider expansion
  const getDynamicRisk = (loc) => {
    if (dynamicRedRadiusKm > 0 && geographicCenter?.latitude != null && loc.latitude != null && loc.longitude != null) {
      const lat1 = Number(loc.latitude);
      const lon1 = Number(loc.longitude);
      const lat2 = Number(geographicCenter.latitude);
      const lon2 = Number(geographicCenter.longitude);

      const dLat = (lat1 - lat2) * 111.32;
      const dLon = (lon1 - lon2) * 111.32 * Math.cos(lat2 * Math.PI / 180);
      const distKm = Math.sqrt(dLat * dLat + dLon * dLon);

      if (distKm <= dynamicRedRadiusKm) {
        return {
          tier: 'Critical',
          score: Math.min(99, Math.round(85 + (1 - distKm / Math.max(1, dynamicRedRadiusKm)) * 14)),
          color: '#ef4444',
          bgClass: 'bg-red-600',
          label: 'RED ZONE (Direct Impact)'
        };
      } else if (distKm <= dynamicYellowRadiusKm) {
        return {
          tier: 'High',
          score: Math.round(55 + (1 - (distKm - dynamicRedRadiusKm) / Math.max(1, dynamicYellowRadiusKm - dynamicRedRadiusKm)) * 20),
          color: '#f59e0b',
          bgClass: 'bg-amber-500',
          label: 'YELLOW ZONE (Warning Buffer)'
        };
      } else {
        return {
          tier: 'Low',
          score: 22,
          color: '#10b981',
          bgClass: 'bg-emerald-600',
          label: 'GREEN ZONE (Safe Relocation)'
        };
      }
    }
    return calculateSettlementRisk(loc);
  };

  // At national zoom (< 7), render an evenly distributed sample of ~50-60 key settlements across India
  // (Red, Yellow, and Green zones) PLUS the selected location, so the map displays a vibrant nationwide overview!
  const locationsToRender = (currentZoom < 7 && locations.length > 50)
    ? locations.filter((loc, idx) => {
        if (loc.location_id === selectedLocation?.location_id) return true;
        return idx % 8 === 0;
      })
    : locations;

  return (
    <div className="relative w-full h-[640px] rounded-2xl overflow-hidden glass-panel border border-white/10 shadow-2xl">
      {/* Map Control Overlay Toolbar */}
      <div className="absolute top-3 left-3 z-[400] glass-panel px-3 py-2 rounded-xl flex flex-wrap items-center gap-2 border border-white/15 shadow-xl text-xs max-w-full">
        <div className="flex items-center space-x-1 font-semibold text-slate-200 mr-1">
          <Layers className="w-3.5 h-3.5 text-cyan-400" />
          <span>GIS Layers:</span>
        </div>

        <button
          onClick={() => setShowBuffers(!showBuffers)}
          className={`px-2.5 py-1 rounded-md transition-all ${
            showBuffers 
              ? 'bg-red-500/25 text-red-300 border border-red-500/50 font-semibold' 
              : 'bg-slate-800 text-slate-400 border border-transparent'
          }`}
        >
          🔴 Risk Perimeters
        </button>

        <button
          onClick={() => setShowRivers(!showRivers)}
          className={`px-2.5 py-1 rounded-md transition-all ${
            showRivers 
              ? 'bg-blue-500/25 text-blue-300 border border-blue-500/50 font-semibold' 
              : 'bg-slate-800 text-slate-400 border border-transparent'
          }`}
        >
          🌊 Rivers ({rivers.length})
        </button>

        <button
          onClick={() => setShowShelters(!showShelters)}
          className={`px-2.5 py-1 rounded-md transition-all ${
            showShelters 
              ? 'bg-emerald-500/25 text-emerald-300 border border-emerald-500/50 font-semibold' 
              : 'bg-slate-800 text-slate-400 border border-transparent'
          }`}
        >
          ⛺ Shelters ({shelters.length})
        </button>

        <button
          onClick={() => setShowGlof(!showGlof)}
          className={`px-2.5 py-1 rounded-md transition-all ${
            showGlof 
              ? 'bg-cyan-500/25 text-cyan-300 border border-cyan-500/50 font-semibold' 
              : 'bg-slate-800 text-slate-400 border border-transparent'
          }`}
        >
          🏔️ GLOF Lakes ({glofLakes.length})
        </button>

        {evacuationRoutes.length > 0 && (
          <button
            onClick={() => setShowRoutes(!showRoutes)}
            className={`px-2.5 py-1 rounded-md transition-all ${
              showRoutes
                ? 'bg-cyan-500/25 text-cyan-300 border border-cyan-500/50 font-semibold'
                : 'bg-slate-800 text-slate-400 border border-transparent'
            }`}
          >
            🛣️ Routes ({evacuationRoutes.length})
          </button>
        )}

        {exposedSettlements.length > 0 && (
          <button
            onClick={() => setShowExposed(!showExposed)}
            className={`px-2.5 py-1 rounded-md transition-all ${
              showExposed
                ? 'bg-rose-500/25 text-rose-300 border border-rose-500/50 font-semibold'
                : 'bg-slate-800 text-slate-400 border border-transparent'
            }`}
          >
            📍 Affected ({exposedSettlements.length})
          </button>
        )}

        {geographicBuildings.length > 0 && (
          <button
            onClick={() => setShowBuildings(!showBuildings)}
            className={`px-2.5 py-1 rounded-md transition-all ${
              showBuildings
                ? 'bg-blue-500/25 text-blue-300 border border-blue-500/50 font-semibold'
                : 'bg-slate-800 text-slate-400 border border-transparent'
            }`}
          >
            🏘️ Buildings ({geographicBuildings.length})
          </button>
        )}

        {onShowIndiaData && (
          <button
            onClick={onShowIndiaData}
            className="px-2.5 py-1 rounded-md bg-cyan-500/20 text-cyan-200 border border-cyan-500/40 font-semibold"
          >
            India-wide View
          </button>
        )}

        <div className="h-4 w-px bg-white/10 mx-1 hidden sm:block"></div>

        {/* Base Map Switcher */}
        <div className="flex items-center space-x-1">
          <button
            onClick={() => setBaseMap('dark')}
            className={`px-2.5 py-0.5 rounded text-[11px] font-bold ${baseMap === 'dark' ? 'bg-cyan-600 text-white' : 'bg-slate-800 text-slate-400 hover:text-white'}`}
          >
            Dark
          </button>
          <button
            onClick={() => setBaseMap('topo')}
            className={`px-2.5 py-0.5 rounded text-[11px] font-bold ${baseMap === 'topo' ? 'bg-cyan-600 text-white' : 'bg-slate-800 text-slate-400 hover:text-white'}`}
          >
            Terrain
          </button>
          <button
            onClick={() => setBaseMap('satellite')}
            className={`px-2.5 py-0.5 rounded text-[11px] font-bold ${baseMap === 'satellite' ? 'bg-cyan-600 text-white' : 'bg-slate-800 text-slate-400 hover:text-white'}`}
          >
            Satellite
          </button>
        </div>
      </div>

      {/* Map Legend: Red, Yellow, and Green Zones */}
      <div className="absolute bottom-4 left-4 z-[400] glass-panel p-3.5 rounded-xl border border-white/15 shadow-2xl text-xs max-w-xs pointer-events-auto backdrop-blur-md">
        <h4 className="font-bold text-slate-200 mb-2 flex items-center gap-1.5">
          <ShieldAlert className="w-4 h-4 text-cyan-400" />
          Multi-Hazard Risk Classification
        </h4>
        <div className="space-y-1.5 font-mono text-[11px]">
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1.5 text-red-400 font-bold">
              <span className="w-2.5 h-2.5 rounded-full bg-red-500 animate-ping"></span>
              🔴 RED ZONE (76–100)
            </span>
            <span className="text-slate-300">Critical Threat</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1.5 text-amber-400 font-bold">
              <span className="w-2.5 h-2.5 rounded-full bg-amber-500"></span>
              🟡 YELLOW ZONE (45–75)
            </span>
            <span className="text-slate-300">Moderate Alert</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1.5 text-emerald-400 font-bold">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-500"></span>
              🟢 GREEN ZONE (15–44)
            </span>
            <span className="text-slate-300">Safe Relocation</span>
          </div>
        </div>
      </div>

      {/* Interactive Leaflet Map */}
      <MapContainer
        center={defaultCenter}
        zoom={defaultZoom}
        scrollWheelZoom={true}
        className="w-full h-full"
      >
        <MapController
          selectedLocation={selectedLocation}
          geographicCenter={geographicCenter}
          geographicGeometry={geographicGeometry}
        />
        <MapViewportReporter onViewportChange={onViewportChange} />
        <MapZoomTracker onZoomChange={setCurrentZoom} />
        <FitMapToIndia boundaries={stateBoundaries} />

        <TileLayer
          url={tileLayers[baseMap].url}
          attribution={tileLayers[baseMap].attribution}
          maxZoom={18}
        />

        {/* State Boundaries */}
        {stateBoundaries.length > 0 && (
          <GeoJSON
            data={{ type: 'FeatureCollection', features: stateBoundaries }}
            interactive={false}
            style={{ color: '#22d3ee', weight: 1.2, opacity: 0.5, fillOpacity: 0 }}
          />
        )}

        {/* Dynamic Simulation Impact Geometry */}
        {geographicGeometry && (
          <GeoJSON
            key={`impact-${JSON.stringify(geographicGeometry)}`}
            data={geographicGeometry}
            interactive={false}
            style={{
              color: '#06b6d4',
              weight: 2.5,
              opacity: 0.95,
              fillColor: '#06b6d4',
              fillOpacity: 0.2,
              dashArray: '8, 6'
            }}
          />
        )}

        {geographicZones.map((zone) => (
          <GeoJSON
            key={`zone-${zone.zone}`}
            data={zone.geometry}
            interactive={false}
            style={{
              color: zone.zone === 1 ? '#ef4444' : zone.zone === 2 ? '#f97316' : '#eab308',
              weight: 1.8,
              fillOpacity: 0.12,
              dashArray: '6, 5'
            }}
          />
        ))}

        {/* Parametric Cyclone Track */}
        {cycloneTrack?.coordinates && (
          <Polyline
            positions={cycloneTrack.coordinates.map(([lon, lat]) => [lat, lon])}
            pathOptions={{
              color: '#fb7185',
              weight: 3.5,
              opacity: 0.95,
              dashArray: '8, 6'
            }}
          >
            <Popup>
              <div className="text-xs">
                <strong>Parametric Cyclone Track</strong>
                <div>Simulated landfall vector and forward motion trajectory.</div>
              </div>
            </Popup>
          </Polyline>
        )}

        {cycloneWindZones.map((zone) => (
          <GeoJSON
            key={`wind-zone-${zone.zone}`}
            data={zone.geometry}
            interactive={false}
            style={{
              color: zone.zone === 1 ? '#f43f5e' : zone.zone === 2 ? '#fb923c' : '#fde047',
              weight: 1.5,
              fillOpacity: 0.1,
              dashArray: '5, 5'
            }}
          />
        ))}

        {cycloneWindVectors.map((vector, index) => (
          <Polyline
            key={`wind-vector-${index}`}
            positions={vector.geometry.coordinates.map(([lon, lat]) => [lat, lon])}
            pathOptions={{
              color: '#67e8f9',
              weight: 2,
              opacity: 0.9
            }}
          />
        ))}

        {/* Epicenter Marker */}
        {geographicCenter && (
          <CircleMarker
            center={[geographicCenter.latitude, geographicCenter.longitude]}
            radius={7}
            pathOptions={{
              color: '#ffffff',
              fillColor: '#ef4444',
              fillOpacity: 0.95,
              weight: 2.5
            }}
          >
            <Popup>
              <div className="text-xs text-slate-100">
                <strong className="text-red-400">Hazard Epicentre / Simulation Origin</strong>
                <div>Coordinates: {geographicCenter.latitude.toFixed(4)}° N, {geographicCenter.longitude.toFixed(4)}° E</div>
              </div>
            </Popup>
          </CircleMarker>
        )}

        {/* Exposed Settlement Markers */}
        {showExposed && exposedSettlements.map((s, i) => {
          const lat = s.latitude || s.lat;
          const lon = s.longitude || s.lon;
          if (!lat || !lon) return null;
          return (
            <CircleMarker
              key={`exposed-settlement-${i}`}
              center={[lat, lon]}
              radius={8}
              pathOptions={{
                color: '#ffffff',
                fillColor: '#ef4444',
                fillOpacity: 0.95,
                weight: 2
              }}
            >
              <Popup>
                <div className="p-1 text-xs text-slate-100 font-sans">
                  <div className="font-bold text-red-400">{s.name || s.village_name || 'Exposed Habitation'}</div>
                  <div className="text-[11px] text-slate-300 mt-0.5">
                    District: {s.district_name || s.district || 'Cataloged'}
                  </div>
                  <div className="text-[11px] text-slate-300 mt-0.5">
                    Population: {s.population ? s.population.toLocaleString('en-IN') : 'Unknown'}
                  </div>
                  <div className="text-[10px] text-amber-300 mt-1 font-semibold">
                    ⚠️ Inside Inundation / Wind Field Corridor
                  </div>
                </div>
              </Popup>
            </CircleMarker>
          );
        })}

        {/* Evacuation Routes */}
        {showRoutes && evacuationRoutes.map((r, i) => {
          if (!r.geometry?.coordinates) return null;
          const positions = r.geometry.coordinates.map(([lon, lat]) => [lat, lon]);
          const isIntersects = r.hazard_validation?.intersects_hazard;
          return (
            <Polyline
              key={`evac-route-${i}`}
              positions={positions}
              pathOptions={{
                color: isIntersects ? '#ef4444' : '#00E5FF',
                weight: 4,
                opacity: 0.95,
                dashArray: isIntersects ? '6, 6' : undefined
              }}
            >
              <Popup>
                <div className="p-1.5 text-xs text-slate-100">
                  <div className="font-bold text-cyan-300 text-sm">
                    {r.title || `Evacuation Route to ${r.destination_name || 'Designated Shelter'}`}
                  </div>
                  <div className="text-slate-300 mt-1 font-mono">
                    Distance: <strong>{r.distance_km ? `${r.distance_km.toFixed(1)} km` : 'Calculated'}</strong> | 
                    Est. Duration: <strong>{r.duration_minutes ? `${Math.round(r.duration_minutes)} min` : 'Calculated'}</strong>
                  </div>
                  {isIntersects && (
                    <div className="mt-1.5 text-red-300 text-[11px] font-bold bg-red-950/70 p-1.5 rounded border border-red-500/50">
                      ⚠️ Warning: Route crosses simulated hazard perimeter.
                    </div>
                  )}
                </div>
              </Popup>
            </Polyline>
          );
        })}

        {/* Rivers */}
        {showRivers && rivers.map((river, idx) => {
          if (!river.geometry || !river.geometry.coordinates) return null;
          const latLngs = river.geometry.coordinates.map(coord => [coord[1], coord[0]]);
          return (
            <Polyline
              key={`river-${idx}`}
              positions={latLngs}
              pathOptions={{
                color: '#38bdf8',
                weight: 3.5,
                opacity: 0.85,
                dashArray: '2, 6',
                lineJoin: 'round'
              }}
            >
              <Popup>
                <div className="p-1 text-xs">
                  <div className="font-bold text-blue-400 text-sm">{river.properties?.name}</div>
                  <div className="text-slate-300">Basin: {river.properties?.basin}</div>
                  <div className="text-slate-300">Danger Mark: {river.properties?.danger_mark_m} m</div>
                </div>
              </Popup>
            </Polyline>
          );
        })}

        {/* Designated Shelters */}
        {showShelters && shelters.map((sh, idx) => (
          <Marker
            key={`sh-${sh.shelter_id || idx}`}
            position={[sh.latitude, sh.longitude]}
            icon={shelterIcon}
          >
            <Popup>
              <div className="p-1 text-xs text-slate-100">
                <div className="font-bold text-blue-400 text-sm">{sh.name}</div>
                <div className="text-slate-300 mt-1 font-mono">
                  Capacity: <strong className="text-white">{sh.capacity?.toLocaleString('en-IN')}</strong> | 
                  Status: <strong className="text-emerald-400">{sh.status || 'Active'}</strong>
                </div>
              </div>
            </Popup>
          </Marker>
        ))}

        {/* GLOF Lakes */}
        {showGlof && glofLakes.map((lake, idx) => (
          <Marker
            key={`glof-${lake.lake_id || idx}`}
            position={[lake.latitude, lake.longitude]}
            icon={glofIcon}
          >
            <Popup>
              <div className="p-1 text-xs text-slate-100">
                <div className="font-bold text-cyan-400 text-sm">{lake.name}</div>
                <div className="text-slate-300 mt-1">Area: {lake.area_sq_km} km² | Elevation: {lake.elevation_m} m</div>
                <div className="text-red-400 font-bold mt-0.5">GLOF Risk: {lake.risk_tier}</div>
              </div>
            </Popup>
          </Marker>
        ))}

        {/* Hazard Risk Buffer Circles */}
        {showBuffers && locationsToRender.map((loc) => {
          const risk = getDynamicRisk(loc);
          let bufferRadius = 1200;
          if (risk.tier === 'Critical') bufferRadius = 2500;
          else if (risk.tier === 'High') bufferRadius = 1800;
          else if (risk.tier === 'Moderate') bufferRadius = 1000;

          return (
            <Circle
              key={`buffer-${loc.location_id}`}
              center={[loc.latitude, loc.longitude]}
              radius={bufferRadius}
              pathOptions={{
                color: risk.color,
                fillColor: risk.color,
                fillOpacity: risk.tier === 'Critical' ? 0.22 : 0.12,
                weight: 1.5,
                dashArray: risk.tier === 'Critical' ? '4, 4' : undefined
              }}
            />
          );
        })}

        {/* Real-time Dynamic Red Zone Expanding Circle */}
        {dynamicRedRadiusKm > 0 && geographicCenter && (
          <Circle
            center={[geographicCenter.latitude, geographicCenter.longitude]}
            radius={dynamicRedRadiusKm * 1000}
            pathOptions={{
              color: '#ef4444',
              fillColor: '#ef4444',
              fillOpacity: 0.28,
              weight: 2.5
            }}
          >
            <Popup>
              <div className="text-xs font-mono p-1">
                <strong className="text-red-400">🔴 DYNAMIC IMPACT RED ZONE</strong>
                <div>Radius: {dynamicRedRadiusKm} km</div>
                <div className="text-[11px] text-slate-300">Severe Inundation / Extreme Hazard Perimeter</div>
              </div>
            </Popup>
          </Circle>
        )}

        {/* Real-time Dynamic Yellow Zone Expanding Circle */}
        {dynamicYellowRadiusKm > 0 && geographicCenter && (
          <Circle
            center={[geographicCenter.latitude, geographicCenter.longitude]}
            radius={dynamicYellowRadiusKm * 1000}
            pathOptions={{
              color: '#f59e0b',
              fillColor: '#f59e0b',
              fillOpacity: 0.14,
              weight: 1.5,
              dashArray: '5, 5'
            }}
          >
            <Popup>
              <div className="text-xs font-mono p-1">
                <strong className="text-amber-400">🟡 DYNAMIC WARNING YELLOW ZONE</strong>
                <div>Radius: {dynamicYellowRadiusKm} km</div>
                <div className="text-[11px] text-slate-300">Peripheral Impact & Warning Buffer Radar</div>
              </div>
            </Popup>
          </Circle>
        )}

        {/* ALL SETTLEMENT RISK MARKERS (Color-coded into Red, Yellow, and Green zones!) */}
        {locationsToRender.map((loc) => {
          const isSelected = loc.location_id === selectedLocation?.location_id;
          const risk = getDynamicRisk(loc);

          return (
            <Marker
              key={`loc-${loc.location_id}`}
              position={[loc.latitude, loc.longitude]}
              icon={createRiskIcon(loc, isSelected, risk)}
              eventHandlers={{
                click: () => onSelectLocation && onSelectLocation(loc)
              }}
            >
              <Popup>
                <div className="p-1.5 max-w-xs text-slate-100 font-sans">
                  <div className="flex items-center justify-between gap-2 border-b border-white/10 pb-1.5 mb-1.5">
                    <span className="font-bold text-sm text-white">{loc.village_name}</span>
                    <span
                      className="text-[10px] font-bold px-2 py-0.5 rounded-full"
                      style={{
                        backgroundColor: `${risk.color}25`,
                        color: risk.color,
                        border: `1px solid ${risk.color}`
                      }}
                    >
                      {risk.label} ({risk.score}/100)
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-1 text-[11px] text-slate-300 mb-2 font-mono">
                    <div>👥 Pop: <strong className="text-white">{loc.population == null ? 'Cataloged' : loc.population.toLocaleString('en-IN')}</strong></div>
                    <div>📍 District: <strong className="text-white">{loc.district_name || 'Assigned'}</strong></div>
                    <div>🏛️ State: <strong className="text-white">{loc.state_name || 'India'}</strong></div>
                    <div>🛡️ Zone: <strong style={{ color: risk.color }}>{risk.tier}</strong></div>
                  </div>

                  <div className="flex items-center justify-between gap-1.5 mt-2">
                    <button
                      onClick={() => onSelectLocation && onSelectLocation(loc)}
                      className="w-full px-2.5 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white font-bold text-xs transition-all shadow-md text-center"
                    >
                      ⚡ Focus & Run Simulation
                    </button>
                  </div>
                </div>
              </Popup>
            </Marker>
          );
        })}
      </MapContainer>
    </div>
  );
}
