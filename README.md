# SIH26191 — AI Multi-Hazard Red Zone Identification, Carrying Capacity Assessment & Relocation Decision-Support System

> **Smart India Hackathon 2026** | Problem Statement ID: **SIH26191**  
> **Prototype Phase:** 30% Functional MVP / Decision-Support Command System  
> **Target Hazards:** Flash Floods, River Overflow, Slope Landslides, and Glacial Lake Outburst Flood (GLOF) Early Warning Architecture.

---

## 📌 Executive Summary

This project delivers a working **30% Prototype / Decision-Support System** for **SIH26191**, addressing the critical need for real-time identification of hazard-based Red Zones, shelter carrying capacity assessment, and immediate relocation prioritization for vulnerable habitations in disaster-prone regions of India.

The platform combines a **FastAPI** backend with a **weighted heuristic multi-hazard risk engine**, a **React + Vite + Leaflet GIS Command Dashboard**, an **Interactive "What-If" Simulation Studio**, a **Carrying-Capacity Logistics Calculator**, and a **Future-Ready Glacial Lake Outburst Flood (GLOF) monitoring module**. The trained Random Forest artifacts remain in `ml/` for experimentation but are not used to generate current risk scores.

---

## 🏗️ System Architecture

```
                               ┌────────────────────────────────────────┐
                               │       React + Vite Frontend            │
                               │   (Tailwind CSS, Leaflet, Recharts)    │
                               └──────────────────┬─────────────────────┘
                                                  │ REST APIs (JSON)
                                                  ▼
                               ┌────────────────────────────────────────┐
                               │           FastAPI Backend              │
                               │        (Modular Route System)          │
                               └───────┬──────────────┬──────────────┬──┘
                                       │              │              │
                   ┌───────────────────┴──┐   ┌───────┴──────┐   ┌───┴────────────────┐
                   │   Risk Engine        │   │ Relocation & │   │ Dynamic "What-If"  │
                   │ (Weighted Heuristics)│   │ Carrying Cap.│   │ Simulation Engine  │
                   └───────────┬──────────┘   └──────────────┘   └────────────────────┘
                               │
                ┌──────────────┴──────────────┐
                ▼                             ▼
   Synthetic / Live Telemetry       Optional ML Artifacts
   (45 Vulnerable Habitations)       (Not used for inference)
```

---

## 🌟 Core Features & Modules

### 1. Multi-Hazard Risk Scoring & Explainability
- **Active scorer:** Weighted heuristic rules calculate flood, landslide, heavy-rainfall, and overall risk scores from available rainfall, river, terrain, soil, and historical indicators. Missing hazard inputs are excluded from the weighted calculation; when there are no usable indicators, the score is unknown rather than zero.
- **Model artifacts:** The Random Forest and scaler files are retained for experimentation only. Their reported training metrics and feature importances are not metrics for the active risk engine.
- **Calibrated Risk Tiers:**
  - 🟢 **Low Risk (0–25):** Baseline monitoring.
  - 🟡 **Moderate Risk (26–50):** Yellow advisory stage.
  - 🟠 **High Risk (51–75):** Route clearance & shelter staging.
  - 🔴 **Critical Red Zone (76–100):** Stage-4 immediate evacuation.
- **Local Feature Explainability:** Each location dynamically attributes risk drivers (e.g. Extreme Precipitation: High Impact, Riparian Proximity: High Impact, Slope Gradient: Medium Impact).

### 2. 🗺️ Interactive GIS Command Map
- **Leaflet Hydrological Visualization:** Colored hazard buffers, pulsing risk circles, river traces (Alaknanda, Mandakini, Bhagirathi, Brahmaputra, Chaliyar), designated highland shelters, and high-altitude glacial lakes.
- **Multi-Basemap Switching:** CartoDB Dark Matter, Topographic Terrain, and ESRI Satellite Imagery.
- **Slide-Over Deep Inspection Drawer:** Click on any habitation to view circular risk gauges, environmental telemetry, AI explanation factors, and assigned shelter status.

### 3. ⛺ Carrying Capacity & Shelter Logistics Assessment
- **Mathematical Carrying Capacity Engine:** Compares designated shelter capacity against estimated evacuee demand derived from risk levels.
- **Status Classification:**
  - **Suitable (🟢):** Net available space for evacuees.
  - **Overloaded (🔴):** Projected demand exceeds capacity; the deficit is reported and alternate routes/capacity require local verification.
- **Complete demand accounting:** Population and risk-tier evacuation demand from unassigned settlements are reported separately and included in platform totals, not silently dropped from shelter calculations.
- **Assignment safeguards:** Only existing shelter records are used. Missing references are mapped to a verified shelter only within a 50 km straight-line distance; otherwise the settlement remains unassigned. This proximity check does not verify road safety or current accessibility.
- **API:** `GET /api/shelters/summary` reports shelter capacity, assigned demand, and unassigned population/demand. The existing `/api/shelters/capacity` list endpoint remains available.
- **Logistics Profile:** Tracks 24/7 medical posts, helipads, RO water plants, satellite phones, and road status.

### 4. 🚨 3-Tier Relocation Priority Matrix
- **Deterministic Prioritization:**
  - **Priority 1 (Immediate Attention):** Critical hazard score ($\ge 70$) or compounding road cut-off isolation risks.
  - **Priority 2 (High Attention):** Elevated risk trajectory or high-density habitations.
  - **Priority 3 (Monitor):** Stable environmental thresholds.
- **Explainable Justification:** Generates itemized bulleted reasons for every priority assignment.

### 5. ⚡ Interactive "What-If" Simulation Engine
- **Dynamic Scenario Studio:** Real-time sliders for **Rainfall Perturbation (-50% to +150%)** and **River Level Surge (-2.0m to +5.0m)**.
- **Quick Presets:** Baseline, Monsoon Cloudburst (+35% Rain, +1.5m River), Catastrophic Deluge (+75% Rain, +3.2m River), and Post-Monsoon Recession.
- **Instant ML Recalculation:** Updates average risk score delta, new Critical Red Zones, and exposed population in real-time.

### 6. 🏔️ Future-Ready GLOF Early Warning Module
- **Himalayan Glacial Lake Inventory:** Sample architectural demonstration tracking moraine dam stability, lake area ($km^2$), expansion rate (%/yr), elevation ($m$), and downstream populations at risk (e.g. South Lhonak Lake, Chorabari Lake, Ghepan Gath).

---

## 📁 Repository Structure

```
tbp/
├── backend/
│   ├── main.py                     # FastAPI application entrypoint & CORS config
│   ├── models/
│   │   └── schemas.py              # Pydantic data validation schemas
│   ├── services/
│   │   ├── risk_service.py         # ML inference, explainability & actions
│   │   ├── relocation_service.py   # Carrying capacity & relocation priority algorithms
│   │   ├── weather_service.py      # Optional live API integration with demo fallback
│   │   └── glof_service.py         # GLOF sample module architecture
│   ├── routes/
│   │   ├── locations.py            # /api/locations & /api/locations/gis/rivers
│   │   ├── risk.py                 # /api/risk/predict & /api/risk/factors
│   │   ├── simulation.py           # /api/simulate (What-If Engine)
│   │   ├── dashboard.py            # /api/dashboard (Summary stats & charts)
│   │   ├── shelters.py             # /api/shelters/capacity
│   │   ├── alerts.py               # /api/alerts (Live alert stream)
│   │   └── glof.py                 # /api/glof/lakes
│   └── data/
│       ├── settlements_demo.json   # 45 realistic Indian vulnerable habitations
│       ├── shelters_demo.json      # Designated disaster shelters & capacities
│       ├── rivers_demo.json        # GeoJSON hydrological river paths
│       └── glof_demo.json          # High-altitude glacial lakes sample data
│
├── ml/
│   ├── train_model.py              # Supervised Random Forest training script
│   ├── risk_model.joblib           # Serialized Scikit-Learn model
│   ├── feature_scaler.joblib       # Serialized feature standardizer
│   └── model_meta.json             # Feature importances & accuracy metrics
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx                 # Master Command Center application layout
│   │   ├── index.css               # Glassmorphic CSS, radar animations, Leaflet styles
│   │   ├── components/
│   │   │   ├── Navbar.jsx          # Top emergency header, live clock & status badges
│   │   │   ├── StatCards.jsx       # 5 KPI summary cards
│   │   │   ├── GisMap.jsx          # Interactive Leaflet map with buffers & popups
│   │   │   ├── LocationDrawer.jsx  # Habitation deep-dive inspection drawer
│   │   │   ├── WhatIfSimulator.jsx # Dynamic slider scenario perturbation panel
│   │   │   ├── CarryingCapacity.jsx# Shelter capacity vs required evacuees
│   │   │   ├── RelocationMatrix.jsx# Priority 1/2/3 multi-factor table
│   │   │   ├── AnalyticsCharts.jsx # Recharts risk & explainability visualizations
│   │   │   ├── AlertsFeed.jsx      # Telemetry-triggered emergency alerts
│   │   │   └── GlofViewer.jsx      # Glacial lake outburst flood preview
│   │   └── services/
│   │       └── api.js              # Axios backend API client
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   └── package.json
│
├── test_system.py                  # Automated 12-point verification test suite
├── requirements.txt                # Python backend dependencies
├── .env.example                    # Environment variable template
└── README.md                       # Documentation & execution guide
```

---

## 🚀 Quickstart & Execution Guide

### Prerequisites
- **Python 3.10+** (Tested on Python 3.14)
- **Node.js v18+** & **npm**

### Step 1: Clone or Navigate to Project
```bash
cd /path/to/tbp
```

### Step 2: Install Backend Dependencies
```bash
pip install -r requirements.txt
```

The saved ML model is already in `ml/`; model training is optional:
```bash
pip install -r requirements-ml.txt
python ml/train_model.py
```

### Step 3: Launch FastAPI Backend Server
```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
*Backend API will be accessible at: `http://127.0.0.1:8000` (Swagger docs at `http://127.0.0.1:8000/docs`).*

### Step 4: Install Frontend Packages & Launch Vite Dev Server
Open a second terminal window:
```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```
*Frontend Command Dashboard will be accessible at: `http://127.0.0.1:5173`.*

## Public Dashboard Deployment

`render.yaml` defines a public React dashboard and its FastAPI backend. In Render, choose **New → Blueprint**, connect this GitHub repository, select `main`, and deploy the Blueprint. It creates the API and frontend and returns a public `onrender.com` dashboard URL. The free backend may spin down after inactivity and can take about a minute to wake; the static frontend stays available. Add the generated dashboard URL to the GitHub repository's Website field once deployment completes.

## License

Original project code is licensed under the MIT License. Bundled third-party datasets and assets remain subject to their respective source licenses and attribution terms; see `docs/GEOGRAPHIC_SIMULATION_DATA_SOURCES_AND_LIMITATIONS.md` and dataset provenance metadata.

---

## 🧪 Automated Verification Test Suite

Run focused, external-service-independent tests with:
```bash
python -m unittest discover -s tests -v
```

The HTTP smoke check requires the backend and Vite frontend to be running in separate terminals:
```bash
python test_system.py
```
It checks HTTP availability only; results depend on the running services and data. It does not validate live external feed availability.

---

## 🎬 12-Step Live Demo Walkthrough (for Faculty & SIH Evaluators)

| Step | Action | Expected Output |
|---|---|---|
| **Step 1** | Open `http://127.0.0.1:5173` in browser | Command Center loads with header, live IST clock, and active alert ticker. |
| **Step 2** | Inspect Top KPI Cards | Shows 45 Total Habitations, 15 Critical Red Zones, 23 High Risk, and Shelter Carrying Capacity status. |
| **Step 3** | View GIS Command Map | Interactive map renders color-coded hazard markers (🔴 🟠 🟡 🟢), river lines, and shelters. |
| **Step 4** | Click a Red Critical Marker | Popup displays habitation details, 24h rainfall, river level, slope, and Main Risk Factors. |
| **Step 5** | Click "Deep Inspection" | Slide-Over Drawer opens showing circular AI risk gauge (e.g., 96/100). |
| **Step 6** | Review AI Explainability | Inspects Local Risk Factors (High/Medium impact tags). |
| **Step 7** | Review Demographics & Access | Shows exposed population, soil saturation index, and road cut-off risks. |
| **Step 8** | Check Relocation Decision | Displays **Priority 1 — Immediate Attention** with justification bullets & assigned shelter capacity. |
| **Step 9** | Open "What-If Simulation" Tab | Loads interactive simulation panel with rainfall & river surge sliders. |
| **Step 10**| Adjust Sliders (+35% Rain, +1.5m Surge)| Real-time user input values configured. |
| **Step 11**| Click "RUN SIMULATION" | Backend recalculates hazard-specific and overall scores using the active weighted heuristic rules. |
| **Step 12**| Inspect Scenario Impact | Shows Average Risk Delta (+8.7 pts), new Critical Zones (+11), and allows projecting scenario directly onto GIS Map. |

---

## Nationwide Data Infrastructure

The India-wide SQLite database includes provenance-ready tables for sourced population records,
hazard datasets and exposures, verified shelters, and evacuation scenarios. These additions
are gap-aware: missing or unverified information remains `Unavailable` or `provisional` and is
never converted into low/zero risk.

- `GET /api/india/population`
- `GET /api/india/population/coverage`
- `GET /api/india/hazards/datasets`
- `GET /api/india/hazards/exposure`
- `GET /api/india/shelters`
- `GET /api/india/evacuation/demand`

For the workbook-based population importer, install `requirements-data.txt` first. Then use
`python backend/data/import_nationwide_data.py --help` for the repeatable population CSV and
hazard GeoJSON importer. Official or credible source files must be supplied explicitly;
the importer records their URL, license, observation period, confidence, and verification status.

### Imported data status

- **Settlements:** 546,394 GeoNames records with coordinates and geoBoundaries state/district assignment.
- **Population:** 541 official 2011 Primary Census Abstract village records from the Thiruvarur
  workbook have been imported. 139 settlement matches are available through exact name or district matching
  (including 133 distinct settlement IDs in the exact coverage summary).
  This is partial district coverage, not a nationwide Census inventory.
- **Hazards:** 4,239 USGS earthquake catalog events for 2020–2026 within the India-region
  bounding box; 854,834 settlement proximity exposures were calculated for 144,129 settlements.
  These are catalog-proximity exposures, not seismic-zone hazard or comprehensive risk.
- **Shelters:** No verified nationwide shelter inventory is imported. The demo shelters remain
  separate and synthetic. A verified-shelter CSV importer is available.
- **Routing:** Public OSRM road-network routing is available for ordinary driving routes.
  Routes include GeoJSON geometry, distance, and estimated travel time. This is not
  hazard-aware and remains unavailable if the external service is unreachable.

### Disaster assessment demonstration API

The functional demonstration scenario engine uses only the existing synthetic settlement and
shelter JSON datasets. It creates reproducible scenario IDs, calculates affected settlements,
evacuation demand, shelter allocations, split assignments, capacity shortages, route fallbacks,
and recommendations.

- `POST /api/disaster/scenarios`
- `GET /api/disaster/scenarios/{scenario_id}`
- `POST /api/disaster/scenarios/{scenario_id}/modify`
- `POST /api/disaster/scenarios/{scenario_id}/what-if`
- `GET /api/disaster/scenarios/{scenario_id}/affected-settlements`
- `GET /api/disaster/scenarios/{scenario_id}/evacuation-demand`
- `GET /api/disaster/scenarios/{scenario_id}/shelter-suitability`
- `GET /api/disaster/scenarios/{scenario_id}/allocation`
- `GET /api/disaster/scenarios/{scenario_id}/relocation`
- `GET /api/disaster/scenarios/{scenario_id}/routes`
- `GET /api/disaster/scenarios/{scenario_id}/capacity`
- `GET /api/disaster/scenarios/{scenario_id}/alternatives`
- `GET /api/disaster/scenarios/{scenario_id}/recommendations`

## 🔒 Security & Data Notice

- **No Hardcoded Keys:** All live API integrations use environment variables loaded via `.env`.
- **Demo Data Notice:** All 45 sample settlements and 12 designated shelters are realistic synthetic reference datasets designed for hackathon demonstration.

---

## 👥 Contributors & Acknowledgements
- **Team:** Smart India Hackathon 2026 Innovation Team
- **Problem Statement:** SIH26191
- **Mentorship:** Built with Google DeepMind Antigravity Pair-Programming Architecture.
