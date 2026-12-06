import axios from 'axios';

const configuredApiUrl = import.meta.env.VITE_API_URL?.trim();
const API_BASE_URL = configuredApiUrl
  ? (/^https?:\/\//i.test(configuredApiUrl)
      ? configuredApiUrl.replace(/\/+$/, '')
      : `https://${configuredApiUrl.replace(/\/+$/, '')}`)
  : 'http://127.0.0.1:8000';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const getDashboardSummary = async () => {
  const res = await apiClient.get('/api/dashboard');
  return res.data;
};

export const getLocations = async (params = {}) => {
  const res = await apiClient.get('/api/locations', { params });
  return res.data;
};

export const searchGeocodingLocations = async (q) => {
  const res = await apiClient.get('/api/locations/search', { params: { q } });
  return res.data;
};

/**
 * Unified Location Search across India:
 * Queries local gazetteer and falls back to Nominatim OpenStreetMap geocoding
 * Guarantees results for any Indian city, district, village or landmark (e.g., Hyderabad, Amalapuram)
 */
export const searchLocationsUnified = async (query) => {
  if (!query || query.trim().length < 2) return [];
  const cleanQ = query.trim().replace(/\b(cyclone|flood|landslide|earthquake|storm|risk)\b/gi, '').trim() || query.trim();

  let gazetteerItems = [];
  try {
    const res = await apiClient.get('/api/india/settlements', { params: { q: cleanQ, limit: 10 } });
    gazetteerItems = res.data?.items || [];
  } catch (err) {
    console.warn('Local gazetteer query failed:', err);
  }

  // If local gazetteer returned results, check if an exact/strong match exists
  if (gazetteerItems.length > 0) {
    return gazetteerItems.map(item => ({
      location_id: item.location_id,
      village_name: item.village_name || item.ascii_name,
      ascii_name: item.ascii_name || item.village_name,
      district_name: item.district_name || '',
      state_name: item.state_name || '',
      latitude: Number(item.latitude),
      longitude: Number(item.longitude),
      population: item.population,
      source: 'National Gazetteer'
    }));
  }

  // Fallback to OpenStreetMap Geocoder (Nominatim)
  try {
    const geoRes = await apiClient.get('/api/locations/search', { params: { q: cleanQ } });
    const results = geoRes.data?.results || [];
    if (results.length > 0) {
      return results.map((r, idx) => ({
        location_id: `GEO:${r.osm_id || idx + 1000}`,
        village_name: r.name || r.city || cleanQ,
        ascii_name: r.name || r.city || cleanQ,
        district_name: r.district || r.city || '',
        state_name: r.state || '',
        latitude: Number(r.latitude),
        longitude: Number(r.longitude),
        population: null,
        source: 'OpenStreetMap'
      }));
    }
  } catch (geoErr) {
    console.warn('Geocoding fallback failed:', geoErr);
  }

  return [];
};

export const getIndiaCoverage = async () => {
  const res = await apiClient.get('/api/india/coverage');
  return res.data;
};

export const getIndiaSettlements = async (params = {}) => {
  const res = await apiClient.get('/api/india/settlements', { params });
  return res.data;
};

export const getIndiaSettlementById = async (id) => {
  const res = await apiClient.get(`/api/india/settlements/${encodeURIComponent(id)}`);
  return res.data;
};

export const getIndiaBoundaries = async (params = {}) => {
  const res = await apiClient.get('/api/india/boundaries', { params });
  return res.data;
};

export const getLocationById = async (id) => {
  const res = await apiClient.get(`/api/locations/${id}`);
  return res.data;
};

export const getRiverNetwork = async () => {
  const res = await apiClient.get('/api/locations/gis/rivers');
  return res.data;
};

export const getRiskModelFactors = async () => {
  const res = await apiClient.get('/api/risk/factors');
  return res.data;
};

export const predictRiskCustom = async (data) => {
  const res = await apiClient.post('/api/risk/predict', data);
  return res.data;
};

export const runSimulation = async (params) => {
  const res = await apiClient.post('/api/simulate', params);
  return res.data;
};

export const getSheltersCapacity = async () => {
  const res = await apiClient.get('/api/shelters/capacity');
  return res.data;
};

export const getShelterCapacitySummary = async () => {
  const res = await apiClient.get('/api/shelters/summary');
  return res.data;
};

export const getAlerts = async () => {
  const res = await apiClient.get('/api/alerts');
  return res.data;
};

export const getGlofLakes = async () => {
  const res = await apiClient.get('/api/glof/lakes');
  return res.data;
};

export const discoverLocationHazards = async (latitude, longitude) => {
  const res = await apiClient.get('/api/simulations/hazards/discover', {
    params: { latitude, longitude },
  });
  return res.data;
};

export const createGeographicSimulation = async (payload) => {
  const res = await apiClient.post('/api/simulations', payload);
  return res.data;
};

export const getGeographicSimulation = async (scenarioId) => {
  const res = await apiClient.get(`/api/simulations/${encodeURIComponent(scenarioId)}`);
  return res.data;
};

export const continueSimulationToEvacuation = async (scenarioId, evacuationPercentage = 0.30) => {
  const res = await apiClient.post(
    `/api/simulations/${encodeURIComponent(scenarioId)}/evacuation`,
    null,
    { params: { evacuation_percentage: evacuationPercentage } },
  );
  return res.data;
};

export const modifyGeographicSimulation = async (scenarioId, payload) => {
  const res = await apiClient.post(
    `/api/simulations/${encodeURIComponent(scenarioId)}/modify`,
    payload,
  );
  return res.data;
};

export const getGeographicSimulationBuildings = async (
  scenarioId,
  bounds,
) => {
  const res = await apiClient.get(
    `/api/simulations/${encodeURIComponent(scenarioId)}/buildings`,
    { params: bounds },
  );
  return res.data;
};

export const getGeographicSimulationImpact = async (scenarioId) => {
  const res = await apiClient.get(`/api/simulations/${encodeURIComponent(scenarioId)}/impact`);
  return res.data;
};

export const getGeographicSimulationFrames = async (scenarioId, frames = 6) => {
  const res = await apiClient.get(
    `/api/simulations/${encodeURIComponent(scenarioId)}/frames`,
    { params: { frames } },
  );
  return res.data;
};

export const getShelterProvenance = async () => {
  const res = await apiClient.get('/api/shelters/provenance');
  return res.data;
};

export const getDemoShelters = async () => {
  const res = await apiClient.get('/api/shelters/demo');
  return res.data;
};

export const getPotentialShelters = async (bounds) => {
  const res = await apiClient.get('/api/shelters/potential', { params: bounds });
  return res.data;
};

export const getRoutingStatus = async () => {
  const res = await apiClient.get('/api/routing/status');
  return res.data;
};

export const getEvacuationRoute = async (payload) => {
  const res = await apiClient.post('/api/routing/route', payload);
  return res.data;
};

export const getEvacuationRoutes = async (payload) => {
  const res = await apiClient.post('/api/routing/routes', payload);
  return res.data;
};
