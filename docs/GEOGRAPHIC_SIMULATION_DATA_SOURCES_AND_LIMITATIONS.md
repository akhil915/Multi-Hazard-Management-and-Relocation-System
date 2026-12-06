# Geographic Data Sources and Limitations

## Settlement and boundary data

- GeoNames India Gazetteer: coordinates and populated-place records; CC BY 4.0.
- geoBoundaries states and districts: boundary geometry and administrative mapping.
- Population values remain GeoNames estimates unless an official override is matched.

## Census population

A 2011 Census of India Primary Census Abstract workbook was downloaded and imported for
Thiruvarur district. The imported 541 records are not nationwide coverage. 139 records
matched gazetteer settlements, representing 133 distinct settlement IDs; unmatched
records remain preserved.

## Earthquake catalog

- Source: USGS Earthquake Catalog
- Observation snapshot: 2020-01-01 through 2026-11-20
- 4,239 events imported for the India-region bounding box
- Catalog proximity is not seismic zoning or comprehensive earthquake risk

## Terrain

- Provider: Open-Meteo Elevation API
- URL: https://open-meteo.com/en/docs/elevation-api
- No API key or credential is stored.
- Resolution is provider-dependent and not guaranteed to equal a survey-grade DEM.
- Terrain cache is stored in `terrain_cache` in the existing India SQLite database.
- Provider failure or no data returns an explicit terrain fallback.

## Building footprints

- Source: OpenStreetMap Overpass API
- License: ODBL 1.0
- Attribution: OpenStreetMap contributors
- Coverage is incomplete and building occupancy/structural vulnerability is unknown.

## Cyclone

No verified cyclone track or wind-field dataset is currently imported. Cyclone output is a
user-configured parametric scenario:

- straight-line track projection
- radial and directionally scaled wind zones
- approximate wind vectors
- optional user-provided storm-surge water level

It must not be interpreted as an observed track or forecast.

## Shelter data

The existing 12-shelter JSON inventory is synthetic demonstration data. It contains
coordinates and capacities sufficient for capacity testing, but it is not verified.
No nationwide verified shelter inventory is imported.

OpenStreetMap can provide potential shelter-tagged facilities in bounded map queries.
Potential facilities remain `unverified`; capacity and availability are unknown.

## Road routing

The public OSRM routing demonstration service is reachable and provides ordinary driving
routes, distance, duration, and GeoJSON geometry. It has no authority to validate road
availability or disaster safety. Hazard geometry can only trigger a route-intersection
warning; roads are not excluded or rerouted around hazards.
