<<<<<<< HEAD
# BON VOYAGE — Weather-Aware Truck Routing Platform

BON VOYAGE is a full-stack commercial truck routing and weather-risk evaluation platform built with **React + Vite + Tailwind CSS + React Leaflet** on the frontend and **Python + Django + Django REST Framework + SQLite** on the backend.

It generates up to three alternative driving routes via **OpenRouteService**, places distance-weighted checkpoints at 10, 25, or 50-mile intervals with segment-duration-aware ETAs, evaluates hourly **Open-Meteo** arrival forecasts against weather and truck-load safety rules, and recommends the safest available route.

---

## Architecture

```
BON-VOYAGE/
├── backend/                  # Django + DRF REST API
│   ├── config/               # Django settings, root URLs, WSGI/ASGI
│   ├── routing/              # OpenRouteService geocoding & alternative truck routes
│   ├── checkpoints/          # Cumulative distance & non-constant-speed ETA interpolation
│   ├── weather/              # Open-Meteo hourly forecast client & timestamp matcher
│   ├── risk_engine/          # Pure-Python weather & truck-load risk classification engine
│   ├── recommendations/      # Distance-weighted summaries & 4-tier route recommender
│   ├── trips/                # SQLite models, DRF serializers, REST views, orchestration
│   ├── manage.py
│   ├── requirements.txt
│   └── run_standalone_tests.py
├── frontend/                 # Standalone React + Vite + Tailwind + Leaflet JS app
│   ├── src/
│   │   ├── components/       # HeaderBar, TripForm, MapView, RouteSummaryList, etc.
│   │   ├── hooks/            # useTripAnalysis hook
│   │   ├── pages/            # DashboardPage
│   │   ├── services/         # Django API client & explicit DEMO DATA fallback
│   │   └── utils/            # Risk colors, line styles, tabular formatters
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── .env.example
└── README.md
```

---

## Risk Engine & Recommendation Rules

### Weather Risk Thresholds (`Low → Moderate → High → Severe → No Travel`)

- **Wind Speed (mph)**: `< 25` Low · `25–34` Moderate · `35–44` High · `45–54` Severe · `>= 55` No Travel
- **Rainfall Intensity (in/hr)**: `< 0.10` Low · `0.10–0.25` Moderate · `> 0.25–0.50` High · `> 0.50–1.00` Severe · `> 1.00` No Travel
- **Snowfall Intensity (in/hr)**: `< 0.5` Low · `0.5–1.0` Moderate · `> 1.0–2.0` High · `> 2.0–3.0` Severe · `> 3.0` No Travel

### Truck-Load Overrides

1. Wind speed `>= 55 mph` triggers **No Travel** for every load.
2. Wind speed `45–54 mph` with load `> 30,000 lb` triggers **No Travel**.
3. Wind speed `35–44 mph` with load `> 40,000 lb` escalates risk to **Severe**.

### Recommendation Tie-Break Priority

Safe routes (`no_travel_checkpoints == 0` with forecast coverage) are ranked in exact priority order:
1. Fewest **Severe-risk miles**
2. Fewest **High-risk miles**
3. Lowest **distance-weighted average risk score**
4. Shortest **travel time**

Missing forecast data is classified explicitly as `Unavailable` and is never counted as safe weather.

---

## REST API Endpoints

- `GET /api/health/` — Service health and OpenRouteService key status
- `POST /api/trips/analyze/` — Validate trip input, run routing/weather/risk/recommendation pipeline, persist to SQLite, and return 0–48h simulation snapshots
- `GET /api/trips/` — List recent persisted trip analyses
- `GET /api/trips/{id}/?offset_hours=0..48` — Retrieve a saved trip analysis (optionally evaluated at a forecast offset hour)

---

## Setup & Running Locally

### 1. Environment Variables

Copy `.env.example` to `.env` in the repository root and set your OpenRouteService API key:

```bash
cp .env.example .env
# Edit .env and set OPENROUTESERVICE_API_KEY="your_ors_key"
```

### 2. Run the Django Backend (Port 8000)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 8000
```

Run the full Django test suite:

```bash
cd backend
python manage.py test
```

Run the standalone pure-Python unit tests (no Django dependencies required):

```bash
python3 backend/run_standalone_tests.py
```

### 3. Run the React Frontend (Port 3000)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. Vite proxies `/api/*` requests directly to `http://127.0.0.1:8000`.
=======
# bon-voyage
BON VOYAGE weather-aware truck routing
>>>>>>> 6bc3300e0a5874219480da55f225723601a8081b
