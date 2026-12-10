# 🌍 GeoQuake

![version](https://img.shields.io/badge/version-1.5.0-1d6fd8) ![python](https://img.shields.io/badge/python-3.10%2B-blue) ![license](https://img.shields.io/badge/data-USGS-green)

**GeoQuake** is a full-stack web app that shows recent earthquakes around any place in the world. It pulls data from the USGS Earthquake API, stores it in PostgreSQL, filters it by distance from the location you choose, and draws it on an interactive map and a sortable list. It opens with a **world view** of the latest strong earthquakes and can also show a separate **Azerbaijan-only dataset**.

🔗 **Live demo:** https://geoquake-web.onrender.com/ · 📘 **API docs (Swagger):** https://geoquake.onrender.com/docs

> ℹ️ The backend runs on Render's free plan and sleeps after a period of inactivity. You do not have to wait for it: the world view loads straight from USGS, and place searches fall back to USGS if the backend does not answer within 6 seconds (the app tells you when this happens).

The interface is available in **Azərbaycanca** and **English** (☰ Menu → Options → Language).

---

## ✨ Features

- 🌍 **World view on open:** the latest M4.5+ earthquakes worldwide, loaded instantly from USGS
- 🔎 Search any place (OpenStreetMap Nominatim) or use **📍 Near me**
- 📏 Radius selector: 10 / 25 / 50 / 100 / 250 km, shown as a circle on the map
- 🗺 Interactive map (Leaflet): **marker size = magnitude, marker color = depth** (darker = deeper)
- 📋 Earthquake list with sorting (newest / strongest / nearest), an "only visible on the map" filter, and click-to-focus
- ℹ️ Popup with time, coordinates, depth, distance and a link to the official USGS event page
- 🇦🇿 **Data source switch** (☰ Menu → Data): *World (USGS)* or *Azerbaijan only* (own dataset, see below)
- ☰ Menu with options: time period (24 h – 1 year), minimum magnitude, map type (street / terrain / satellite), radius-circle and legend toggles — saved in your browser
- 🌐 Azerbaijani / English interface
- 🔢 Version number shown in the menu, [changelog](03_Frontend/src/CHANGELOG.md)
- ⚡ No waiting for the free-tier server: direct-from-USGS fallback, background wake-up and a lightweight `/health` endpoint

---

## 🏛 Architecture

```
                  ┌─ world view + fallback ──────────────► USGS Earthquake API
User ─► Frontend ─┤                                              ▲
 (React + Leaflet)│                                              │ httpx
                  ├─ place search ─► FastAPI backend ────────────┘
                  │                  (Render Web Service)
                  │                        │ SQLAlchemy
                  │                        ▼
                  │                  PostgreSQL (Neon)
                  └─ Azerbaijan dataset: static file public/data/azerbaijan.json
```

- **Place search:** the frontend asks the backend first. The backend requests USGS for the area, stores new events in PostgreSQL (the database works as a cache), and returns the events within the radius with their distance from the chosen point (haversine formula).
- **Fallback:** if the backend does not answer within 6 seconds (for example while the free server wakes up), the frontend queries USGS directly and shows a note.
- **World view:** loaded directly from USGS (M4.5+, up to 500 events, last 30 days at most).
- **Azerbaijan only:** read from a static JSON file that you edit yourself.

## 🧰 Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy, Pydantic, httpx, Uvicorn |
| Database | PostgreSQL ([Neon](https://neon.tech) in the cloud), `psycopg[binary]` |
| Frontend | React 18, Vite, react-leaflet / Leaflet, Axios |
| Data | [USGS Earthquake Catalog API](https://earthquake.usgs.gov/fdsnws/event/1/) |
| Maps & search | OpenStreetMap, OpenTopoMap, Esri World Imagery, Nominatim |
| Hosting | Render (frontend + backend), Neon (database) |

---

## 🇦🇿 Azerbaijan dataset

☰ Menu → **Data → Azerbaijan only** shows your own earthquake records for Azerbaijan instead of USGS data. The records live in [`03_Frontend/public/data/azerbaijan.json`](03_Frontend/public/data/azerbaijan.json), a plain JSON array. To add data, edit that file on GitHub and commit; Render redeploys the site, no code changes needed.

Required fields per record: `magnitude`, `latitude`, `longitude`. Optional: `id`, `depth`, `time` (ISO 8601), `place`, `source`, `url`. See [`public/data/README.md`](03_Frontend/public/data/README.md) for the full format. In this mode the time-period and minimum-magnitude filters are not applied, so every record is shown; the radius still works once you pick a place.

---

## 📡 API

Interactive documentation: `/docs` (Swagger UI).

| Endpoint | Description |
|---|---|
| `GET /health` | Lightweight health check (no database access) |
| `GET /earthquakes?limit=100` | Stored earthquakes, newest first (`limit` 1–1000) |
| `GET /earthquakes/nearby` | Earthquakes around a point, with `distance_km` |

`/earthquakes/nearby` parameters:

| Parameter | Default | Allowed |
|---|---|---|
| `lat` | required | −90 … 90 |
| `lon` | required | −180 … 180 |
| `radius_km` | 300 | > 0 … 2000 |
| `days` | 365 | 1 … 3650 |
| `min_magnitude` | 2.5 | 0 … 10 |

Example:

```bash
curl "https://geoquake.onrender.com/earthquakes/nearby?lat=40.41&lon=49.87&radius_km=100&days=30"
```

```json
[
  {
    "id": "us7000xxxx",
    "magnitude": 4.6,
    "depth": 10.0,
    "latitude": 40.12,
    "longitude": 49.35,
    "place": "45 km SW of Baku, Azerbaijan",
    "time": "2026-10-10T08:15:00Z",
    "distance_km": 52.3
  }
]
```
Invalid input returns `422`; if USGS is unreachable the API returns `502`, and `503` if the database is unavailable.

---

## 📁 Project structure

```
GeoQuake/
├── 00_Requirements/      # requirements and analysis
├── 02_Backend/           # FastAPI backend
│   ├── app/              # main.py, models.py, schemas.py, usgs.py, database.py
│   ├── requirements.txt
│   └── .env.example      # DATABASE_URL example
├── 03_Frontend/          # React + Vite frontend
│   ├── public/data/      # azerbaijan.json (own dataset) + format docs
│   ├── src/              # App.jsx, App.css, main.jsx, CHANGELOG.md
│   └── package.json
├── 04_QA/                # test scenarios
└── README.md
```

---

## 🚀 Run locally

**Requirements:** Python 3.10+, Node.js 18+, PostgreSQL, Git.

```bash
git clone https://github.com/mickael044/GeoQuake.git
cd GeoQuake
```

**1. Database** — create a PostgreSQL database (for example `geoquake`). Tables are created automatically when the backend starts.

**2. Backend**

```bash
cd 02_Backend
cp .env.example .env          # then set DATABASE_URL for your database
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```
Backend: http://127.0.0.1:8000 · Docs: http://127.0.0.1:8000/docs

**3. Frontend** (new terminal)

```bash
cd 03_Frontend
npm install
npm run dev
```
Open the address Vite prints (usually http://localhost:5173). By default the frontend calls the backend on port 8000 of the same host; set `VITE_API_URL` to use another backend. The world view and the fallback work even without a backend, because they call USGS directly (no API key needed).

> Never commit your `.env` file. It is listed in `.gitignore`.

---

## ☁️ Deployment

| Part | Where | Notes |
|---|---|---|
| Frontend | Render Static Site | Set `VITE_API_URL=https://geoquake.onrender.com` **before the build** |
| Backend | Render Web Service | Set the `DATABASE_URL` environment variable (Neon connection string) |
| Database | Neon PostgreSQL | Keep the connection string only in Render's environment variables |

---

## 🧪 Testing

Manual test scenarios for the API and the UI are in [`04_QA/test_scenarios.md`](04_QA/test_scenarios.md).

## 🔒 Privacy

The site uses [GoatCounter](https://www.goatcounter.com/) for anonymous, cookie-free visit statistics. No personal data is collected. Your menu options are stored only in your own browser (`localStorage`). As with any web map, your browser contacts the USGS API, Nominatim and the map tile servers directly, so those services see your IP address.

## 🗺 Roadmap

- Statistics page (magnitude and depth charts, earthquakes over time)
- Seismic **risk classification** (LOW / MEDIUM / HIGH) from historical data — a statistical assessment, *not* a prediction
- User accounts and saved locations
- ShakeMap images for strong earthquakes and a gallery of landmark earthquakes
- Moving the Azerbaijan dataset into the database with an upload page
- Docker setup (`docker-compose up --build`) and automated tests

## ⚠️ Disclaimer

GeoQuake **does not predict earthquakes**. It only displays past events reported by USGS and must not replace official safety guidance.

## 👤 Author

**Mikayil Hasanov** — AI & Machine Learning Engineer, Geophysics Engineering student
[LinkedIn](https://www.linkedin.com/in/mikayil-hasanov-23b1b1385/) · [GitHub](https://github.com/mickael044)

## 📄 Data sources

Earthquake data: [USGS](https://earthquake.usgs.gov/) · Maps: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, © OpenTopoMap, Esri · Geocoding: Nominatim
