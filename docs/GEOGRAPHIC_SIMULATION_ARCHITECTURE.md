# Geographic Simulation Architecture

## Overview

Trinetra uses a single scenario service for flood, extreme rainfall, earthquake, and cyclone
geographic simulations. Hazard-specific calculations remain separate; shared services provide
settlement lookup, building queries, evacuation handoff, provenance, and scenario storage.

## Common interface

Each hazard result provides:

- scenario configuration and ID
- impact geometry
- affected settlements
- known and affected population where available
- estimated evacuation demand
- building and road exposure status
- data status and confidence
- methodology and limitations
- evacuation integration

## Engines

### Flood

The flood engine first queries terrain point elevations through Open-Meteo. It computes a
terrain-assisted low-lying point assessment and still uses a geodesic scenario extent. If
terrain retrieval fails or returns no usable points, it returns:

`Simplified geographic scenario — terrain data unavailable.`

This is not a hydraulic inundation forecast.

### Extreme rainfall

Extreme rainfall uses the flood engine with rainfall and water-level parameters. It is labeled
as a scenario proxy and not real precipitation forecasting.

### Earthquake

Earthquake output consists of a schematic epicentre and three concentric intensity-zone
polygons derived from configured magnitude and severity. USGS catalog events provide catalog
context only. This is not a ShakeMap or structural-damage model.

### Cyclone

The cyclone engine uses an explicit parametric approximation:

- maximum sustained wind
- radius of maximum winds
- outer wind radius
- movement direction
- forward speed
- scenario duration

The track is a straight-line projection. Wind zones are directionally scaled ellipses at 35%,
67%, and 100% of the configured outer radius. Wind vectors indicate approximate direction and
decreasing wind speed. This is not an authoritative forecast or structural-damage model.

## Unified impact data

Population values come from the existing gazetteer and matched Census records. GeoNames values
must remain estimates unless a verified source override exists. Building results come from
OpenStreetMap Overpass when queried; occupancy and vulnerability remain unknown.

## Evacuation

Geographic simulations hand their center and geographic radius to the existing
`DisasterAssessmentEngine`. The existing demo or matched-population logic calculates demand,
shelter allocation, shortages, and recommendations. No separate evacuation engine is used.
