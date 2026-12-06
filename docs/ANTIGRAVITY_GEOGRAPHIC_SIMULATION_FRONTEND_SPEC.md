# Antigravity Geographic Simulation Frontend Specification

## Existing architecture

Antigravity should extend the existing React + Vite + Tailwind + Leaflet frontend. Reuse:

- `Navbar`
- `GisMap`
- `WhatIfSimulator`
- `GeographicSimulationPanel`
- existing API service
- existing location and evacuation components

Do not replace the dashboard or redesign navigation.

## Startup and configuration

Backend:

```powershell
cd "C:\Users\Chilukuru Varshini\Desktop\tbp"
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

OpenAPI is available at `http://127.0.0.1:8000/docs`.

Frontend:

```powershell
cd "C:\Users\Chilukuru Varshini\Desktop\tbp\frontend"
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Set `VITE_API_URL` in the Vite environment to override the default
`http://127.0.0.1:8000` API base.

Backend optional routing override:

```text
OSRM_BASE_URL=https://router.project-osrm.org
```

No API key is required for the current OSRM public route, Open-Meteo,
OpenStreetMap, or USGS integrations. `OPENWEATHER_API_KEY` is not currently
used by the backend weather service.

## Workflow

1. Resolve a location using `/api/locations/search` or the settlement gazetteer.
2. Call `/api/simulations/hazards/discover`.
3. Show hazards as cards with `data_status`, confidence, source, and limitations.
4. Configure hazard parameters.
5. Call `POST /api/simulations`.
6. Render `impact_geometry` as a Leaflet GeoJSON polygon.
7. Render earthquake `intensity_zones`, cyclone `wind_zones`, and cyclone `track`.
8. Query buildings with the current viewport bounds.
9. Show affected settlements and population values.
10. Use `/modify` for repeatable scenario changes.
11. Render `/frames` only for supported hazards.
12. Continue to `/evacuation`.
13. Display existing allocation, shortages, and recommendations.

## Hazard controls

### Flood

- radius
- water level
- severity
- evacuation percentage
- terrain spacing

Show `terrain_assessment.status` and its fallback reason.

### Extreme rainfall

- rainfall intensity
- duration
- accumulation
- water level
- evacuation percentage

Use the flood engine label; do not present a deterministic forecast.

### Earthquake

- epicentre
- magnitude
- depth
- severity

Render three schematic zone polygons. Always state that this is not ShakeMap or damage data.

### Cyclone

- centre
- maximum wind
- radius of maximum wind
- wind radius
- movement direction
- forward speed
- duration
- optional storm-surge water level

Render track polyline, wind-zone polygons, and wind vectors.

## Map behavior

- GeoJSON coordinates are `[longitude, latitude]`.
- Leaflet converts coordinates to `[latitude, longitude]`.
- Replace rather than append impact layers on rerun.
- Maintain separate keys for impact geometry, wind zones, track, vectors, buildings, and settlements.
- Fly to `impact_center` or earthquake `epicentre`.
- Do not add decorative animation disconnected from simulation frames.
- Use OpenStreetMap attribution and ODBL attribution for building footprints.

## Loading and errors

- Disallow duplicate run requests while loading.
- Render `limitations` immediately beside results.
- Preserve known scenario results if modification fails.
- Show unavailable/unknown values rather than zero.
- Treat empty building results and external building-service failure differently.

## Simulation response dependencies

The simulation response is dynamic and hazard-specific, not a fixed Pydantic response model.
Do not assume every hazard contains every key. Read these conditionally:

- Common: `scenario_id`, `hazard_type`, `severity`, `parameters`, `impact_geometry`,
  `impact_center`, `affected_settlement_count`, `affected_settlements`,
  `known_population`, `affected_population`, `estimated_evacuation_demand`,
  `building_exposure`, `roads_exposure`, `data_status`, `confidence`,
  `methodology`, `limitations`
- Flood: `terrain_assessment`, `water_level_m`
- Earthquake: `epicentre`, `intensity_zones`
- Cyclone: `cyclone`, `track`, `wind_zones`, `wind_vectors`, `storm_surge`

Frames return `{"status", "frames", "limitations"}`. Supported hazards are flood,
extreme rainfall, earthquake, and cyclone. Cyclone frame entries are expanding
parametric wind extents; they are not a verified forecast timeline.

Impact endpoint responses provide `scenario_id`, geometry, settlements, population,
demand, building/road exposure, and limitations. It does not expose a full Pydantic
response schema because each hazard remains hazard-specific.

## UI constraints

- No redesign or navigation replacement.
- No frontend-calculated evacuation or shelter allocation.
- No fabricated occupancy or damage.
- Label synthetic shelter data and estimates.
- Use backend provenance and limitation fields as source-of-truth.

## Shelter and routing frontend requirements

### Shelter labels

- Do not merge the synthetic demo inventory with nationwide verified shelters.
- Use `GET /api/shelters/provenance` before rendering shelter data.
- Use `GET /api/shelters/demo` for demonstration assignments only.
- Use `GET /api/shelters/potential` for bounded OpenStreetMap potential-facility queries.
- Always display `verification_status=unverified` for potential facilities.
- Never render a potential facility as an operational shelter or invent capacity.

### Shelter allocation

- Use existing `/api/shelters/summary`, `/api/shelters/capacity`, and geographic
  evacuation allocation responses for shortages.
- Display current occupancy, projected occupancy, available capacity, overload,
  unassigned demand, and additional capacity required.

### Routes

- Call `POST /api/routing/route` or `POST /api/routing/routes`.
- Render returned GeoJSON `geometry` as a Leaflet polyline.
- Display distance, estimated travel time, cache status, and source.
- Render ordinary-road-network and unavailable states distinctly.
- Do not claim hazard avoidance. Use `hazard_validation.intersects_hazard` as
  a warning only; the current system reports intersections but does not reroute.
- Use `GET /api/routing/status` for provider limitations and availability messaging.
