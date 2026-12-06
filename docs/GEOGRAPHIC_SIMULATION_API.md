# Geographic Simulation API

All endpoints use JSON and FastAPI validation.

## Discover hazards

`GET /api/simulations/hazards/discover?latitude=-90..90&longitude=-180..180`

Returns location-aware hazard availability and limitations.

## Create simulation

`POST /api/simulations`

```json
{
  "hazard_type": "flood",
  "name": "Flood scenario",
  "latitude": 10.77,
  "longitude": 79.65,
  "severity": 1.5,
  "parameters": {
    "radius_km": 100,
    "water_level_m": 3,
    "evacuation_percentage": 0.30,
    "terrain_spacing_km": 10
  }
}
```

Supported hazard types: `flood`, `extreme_rainfall`, `earthquake`, and `cyclone`.

Cyclone parameters:

```json
{
  "hazard_type": "cyclone",
  "latitude": 12,
  "longitude": 80,
  "severity": 1,
  "parameters": {
    "max_wind_kph": 180,
    "radius_max_wind_km": 40,
    "wind_radius_km": 300,
    "movement_direction_deg": 315,
    "forward_speed_kph": 25,
    "duration_hours": 24,
    "evacuation_percentage": 0.30,
    "storm_surge_m": null
  }
}
```

## Retrieve, modify, impact, and frames

- `GET /api/simulations/{scenario_id}`
- `POST /api/simulations/{scenario_id}/modify`
- `GET /api/simulations/{scenario_id}/impact`
- `GET /api/simulations/{scenario_id}/frames?frames=6`

Modification creates a separate scenario and preserves the original scenario.

## Building exposure

`GET /api/simulations/{scenario_id}/buildings?west=&south=&east=&north=`

The bounding-box area is restricted. Valid boxes return OSM building features that intersect
the model geometry. Intersection is exposure, not structural damage.

## Evacuation handoff

`POST /api/simulations/{scenario_id}/evacuation?evacuation_percentage=0.30`

The endpoint uses the existing disaster-assessment and shelter-allocation engine.

## Error behavior

- `422`: invalid coordinates, bounds, percentages, frame counts, or unsupported parameters
- `404`: scenario ID does not exist
- `502`-style service fallbacks: external terrain/building unavailability is returned in
  response metadata instead of treated as fabricated data

## Shelter provenance

- `GET /api/shelters/provenance`
- `GET /api/shelters/demo`
- `GET /api/shelters/potential?west=&south=&east=&north=`
- `GET /api/shelters/{location_id}/route`

The demo inventory is synthetic and not verified. The potential OSM endpoint returns
candidate facilities without capacity or availability. It does not create operational
evacuation assignments.

## Ordinary road routing

- `GET /api/routing/status`
- `POST /api/routing/route`
- `POST /api/routing/routes`

`POST /api/routing/route` request:

```json
{
  "origin_latitude": 30.55,
  "origin_longitude": 79.55,
  "destination_latitude": 30.63,
  "destination_longitude": 78.99,
  "hazard_geometry": null
}
```

The route response contains:

- `status`
- `route_type=ordinary-road-network`
- OSRM source metadata
- distance in kilometres
- estimated travel time in minutes
- GeoJSON `geometry`
- cache status
- hazard-intersection status
- limitations

No disaster-aware exclusion or rerouting is implemented. Supplying `hazard_geometry`
only checks whether the ordinary route intersects it.

Example route response fields:

```json
{
  "status": "available",
  "route_type": "ordinary-road-network",
  "source": "OSRM public demonstration routing",
  "distance_km": 181.148,
  "duration_minutes": 240.1,
  "geometry": {
    "type": "LineString",
    "coordinates": [[79.55, 30.55], [78.99, 30.63]]
  },
  "hazard_validation": {
    "status": "not-performed",
    "note": "No hazard geometry was supplied.",
    "intersects_hazard": null
  },
  "limitations": [
    "Ordinary road route; no flood, cyclone, landslide, or closure data were used.",
    "Travel time is OSRM-estimated and not disaster-validated."
  ]
}
```

The GeoJSON geometry coordinates remain `[longitude, latitude]`. The
`destinations` array for `/api/routing/routes` is limited to 1–20 entries.
