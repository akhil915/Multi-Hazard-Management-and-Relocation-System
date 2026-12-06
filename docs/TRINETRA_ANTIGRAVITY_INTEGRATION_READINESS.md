# Trinetra Antigravity Integration Readiness

## Required reading

Antigravity should read these documents in order:

1. `docs/ANTIGRAVITY_GEOGRAPHIC_SIMULATION_FRONTEND_SPEC.md`
2. `docs/GEOGRAPHIC_SIMULATION_API.md`
3. `docs/GEOGRAPHIC_SIMULATION_ARCHITECTURE.md`
4. `docs/GEOGRAPHIC_SIMULATION_DATA_SOURCES_AND_LIMITATIONS.md`
5. `docs/GEOGRAPHIC_SIMULATION_IMPLEMENTATION_REPORT.md`

Swagger/OpenAPI at `http://127.0.0.1:8000/docs` is the interactive source of truth for
Pydantic request validation and existing routes.

## Startup

### Backend

```powershell
cd "C:\Users\Chilukuru Varshini\Desktop\tbp"
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

### Frontend

```powershell
cd "C:\Users\Chilukuru Varshini\Desktop\tbp\frontend"
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Production frontend build:

```powershell
cd "C:\Users\Chilukuru Varshini\Desktop\tbp\frontend"
npm run build
```

## API base URL

The frontend defaults to `http://127.0.0.1:8000` in
`frontend/src/services/api.js`.

Override with:

```text
VITE_API_URL=http://127.0.0.1:8000
```

## Environment variables

- `VITE_API_URL`: frontend backend URL, optional.
- `OSRM_BASE_URL`: optional backend route-provider URL.
  Default: `https://router.project-osrm.org`.
- `OPENWEATHER_API_KEY`: present in `.env.example` but not used by the current
  weather service. No key is required for the current application workflow.
- `PORT` and `HOST`: documentation-only values in `.env.example`; use Uvicorn
  command arguments for the verified startup flow.

External providers used:

- Open-Meteo forecast/archive/elevation
- OpenStreetMap Nominatim and Overpass
- USGS earthquake catalog
- public OSRM
- GDACS and IMD CAP only for existing live disaster-monitor endpoints

## Available API groups

### Existing application

- Dashboard: `/api/dashboard`
- Locations: `/api/locations`, `/api/locations/search`, `/api/locations/weather`,
  `/api/locations/history/rainfall`, `/api/locations/gis/rivers`
- Risk: `/api/risk/predict`, `/api/risk/factors`
- Existing what-if: `/api/simulate`
- Existing shelters: `/api/shelters`, `/api/shelters/capacity`,
  `/api/shelters/summary`
- Alerts, GLOF, and disaster monitoring
- India gazetteer: `/api/india/coverage`, `/api/india/settlements`,
  `/api/india/boundaries`, population/hazard/shelter infrastructure routes

### Geographic simulation

- `GET /api/simulations/hazards/discover`
- `POST /api/simulations`
- `GET /api/simulations/{scenario_id}`
- `POST /api/simulations/{scenario_id}/modify`
- `GET /api/simulations/{scenario_id}/impact`
- `GET /api/simulations/{scenario_id}/buildings`
- `GET /api/simulations/{scenario_id}/frames`
- `POST /api/simulations/{scenario_id}/evacuation`

### Existing disaster response

- Create/modify/get disaster scenarios and retrieve affected settlements,
  evacuation demand, shelter suitability, allocation, relocation, routes,
  capacity, alternatives, and recommendations under `/api/disaster/scenarios`.

### Shelter provenance and routing

- `GET /api/shelters/provenance`
- `GET /api/shelters/demo`
- `GET /api/shelters/potential`
- `GET /api/shelters/{location_id}/route`
- `GET /api/routing/status`
- `POST /api/routing/route`
- `POST /api/routing/routes`

## Supported frontend operations

The backend supports:

- location/settlement search
- hazard discovery
- flood, extreme rainfall, earthquake, and cyclone scenario creation
- scenario modification with independent scenario IDs
- impact geometry and hazard-specific zones
- simulation frames
- bounded OSM building queries
- affected settlement and population statistics
- evacuation handoff to the existing allocation engine
- shelter capacity and shortage reporting
- ordinary OSRM road routes and route geometry

The backend does not support:

- verified nationwide shelter assignments
- disaster-aware road closure exclusion or rerouting
- hydraulic flood forecasting
- USGS ShakeMap or structural-damage prediction
- verified cyclone forecasts or hydrodynamic storm surge
- verified building occupancy or structural vulnerability

## Integration issue list

1. Shelter data in the existing JSON inventory is synthetic.
2. Potential OSM shelter facilities are unverified; never merge them into confirmed capacity.
3. OSRM routes are ordinary-road routes. Hazard intersections are only warnings.
4. Flood and earthquake geometries are simplified scenarios, not official forecasts.
5. Cyclone tracks are straight-line parametric projections.
6. Nationwide population is only partially verified.
7. Geographic scenario results are stored in memory, so server restart clears scenario IDs.
8. Building and routing external services may be slow or unavailable; preserve returned
   `status`, `reason`, `limitations`, and unavailable states.

## Verification record

Run:

```powershell
python -m unittest discover -s tests -v
python -m compileall backend tests
python -c "import sqlite3; c=sqlite3.connect(r'backend/data/india_wide/india.sqlite3'); print(c.execute('pragma integrity_check').fetchone()[0]); c.close()"
cd frontend
npm run build
```
