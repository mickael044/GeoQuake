# 🌍 GeoQuake

![version](https://img.shields.io/badge/version-2.2.0-1d6fd8) ![python](https://img.shields.io/badge/python-3.10%2B-blue) ![license](https://img.shields.io/badge/data-USGS-green)

**GeoQuake** is a full-stack web app that shows recent earthquakes around any place in the world. It collects earthquakes from the USGS Earthquake API into its own dataset that is **updated automatically every day**, filters them by distance from the location you choose (right in the browser), and draws them on an interactive map and a sortable list. Searches are instant because the data is served as static files. It opens with a **world view** of the latest strong earthquakes and can also show a separate **Azerbaijan-only dataset**.

🔗 **Live demo:** https://geoquake-web.onrender.com/ · 📘 **API docs (Swagger):** https://geoquake.onrender.com/docs

> ⚡ **No waiting:** the dataset lives next to the website as static files and is searched in your browser, so the site never waits for a sleeping server. The last 7 days are added live from USGS, so the data is always fresh.

The interface is available in **Azərbaycanca** and **English** (☰ Menu → Options → Language).

---

## ✨ Features

- 🌍 **World view on open:** the latest M4.5+ earthquakes worldwide, shown instantly
- 🗄 **Own dataset, updated daily** by GitHub Actions: new earthquakes are appended, revised or deleted ones are corrected
- 🔎 Search any place (OpenStreetMap Nominatim) or use **📍 Near me**
- 📏 Radius selector: 10 / 25 / 50 / 100 / 250 km, shown as a circle on the map
- 🗺 Interactive map (Leaflet): **marker size = magnitude, marker color = depth** (darker = deeper)
- 📋 Earthquake list with sorting (newest / strongest / nearest), an "only visible on the map" filter, and click-to-focus
- ℹ️ Popup with time, coordinates, depth, distance and a link to the official USGS event page
- 🇦🇿 **Data source switch** (☰ Menu → Data): *World (USGS)* or *Azerbaijan only* (own dataset, see below)
- ☰ Menu with options: time period (24 h – 1 year), minimum magnitude, map type (street / terrain / satellite), radius-circle and legend toggles — saved in your browser
- 🧮 **Seismic wave calculator** (☰ Menu → Calculator): P / S arrival times, distance from the S–P time, wave speed, local magnitude and energy; popups also show when the P and S waves reach your selected point
- 📚 **Guide pages** in English and Azerbaijani (earthquake activity near Baku, in Azerbaijan and in the Caucasus; magnitude; what causes earthquakes), built as static pages for search engines and readers
- 🌐 Azerbaijani / English interface
- 🔢 Version number shown in the menu, [changelog](03_Frontend/src/CHANGELOG.md)
- ⚡ Instant searches for any place in the world, no server to wake up (falls back to USGS if the dataset is unavailable)

---

## 🏛 Architecture

```
GitHub Actions (daily) ──► tools/update_quakes.py ──► USGS Earthquake API
                                  │  appends new events, corrects revised / deleted ones
                                  ▼
          03_Frontend/public/data/quakes/   (monthly JSON files + manifest.json)
                                  │  deployed with the website (Render Static Site)
                                  ▼
User ─► Frontend (React + Leaflet) ──── last 7 days, live ────► USGS summary feed
                │  searches the dataset in the browser (instant)
                └─ Azerbaijan dataset: public/data/azerbaijan.json

FastAPI + PostgreSQL (Neon): optional REST API, kept for future features
```

- **Stored dataset:** every earthquake of magnitude 2.5+ is stored as compact rows `[id, time, lat, lon, depth, mag, place]` in one file per month, described by `manifest.json`.
- **Daily update:** a GitHub Actions workflow downloads only what is new (plus a 7-day overlap so revised or deleted events are corrected), merges it by event id and commits the result. Render redeploys the site automatically.
- **Live gap:** the app also loads USGS's "past 7 days" feed and merges it, so an earthquake from this morning is already visible.
- **Search:** the place name is geocoded (Nominatim), then the events within the radius are selected in the browser with the haversine formula. No request to our own server is needed.
- **Fallback:** if the dataset is not available (for example before the first update ran), the app queries USGS directly and shows a note.
- **Azerbaijan only:** read from a static JSON file that you edit yourself.

## 🧰 Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy, Pydantic, httpx, Uvicorn |
| Database | PostgreSQL ([Neon](https://neon.tech) in the cloud), `psycopg[binary]` |
| Frontend | React 18, Vite, react-leaflet / Leaflet, Axios |
| Data | [USGS Earthquake Catalog API](https://earthquake.usgs.gov/fdsnws/event/1/) |
| Data pipeline | Python 3 (standard library only), GitHub Actions |
| Maps & search | OpenStreetMap, OpenTopoMap, Esri World Imagery, Nominatim |
| Hosting | Render (frontend + backend), Neon (database) |

---

## 🧮 Seismic wave calculator

Open it from ☰ Menu → **Calculator**. It is a simplified teaching tool: constant wave speed along a straight line from the focus.

| Tab | What it calculates | Formula |
|---|---|---|
| Arrival time | When P and S waves arrive, and the wait between them | r = √(epicentral² + depth²); t = r / V |
| Distance (S–P) | Distance to the focus from the S–P time | r = Δt · Vp·Vs / (Vp − Vs) (≈ 8.4 km per second of S–P for Vp 6.0, Vs 3.5) |
| Wave speed | Average speed from distance and travel time (km/s, m/s, km/h) and whether it looks like a P or S wave | v = r / t |
| Magnitude / energy | Local magnitude from the amplitude and the S–P time, then energy and TNT equivalent | ML = log₁₀ A + 3·log₁₀(8Δt) − 2.92 (A in mm on a Wood–Anderson seismometer, Δt in s); log₁₀ E = 1.5·M + 4.8 (joules) |

The calculator is a floating window: drag it by its title bar (or use the arrow keys) and keep clicking earthquakes on the map while it is open.

Earth models: crust (Vp 6.0 / Vs 3.5 km/s), mean crust (6.5 / 3.75), upper mantle (8.1 / 4.5) or your own values. **Use the selected earthquake** fills the distance and depth from the earthquake you picked in the list.

**Limits:** real speeds depend on the rock layers, and beyond about 300 km the waves travel through the mantle, so the constant-speed model becomes inaccurate (the app warns you). The magnitude formula is the approximate form of the Richter nomogram, calibrated for Southern California, so its error can be ±0.3 or more and it only suits nearby events (roughly under 600 km). For education only.

The formulas live in `03_Frontend/src/seismo.js` and are covered by unit tests: `cd 03_Frontend && node --test src/seismo.test.js`.

---

## 🗄 Earthquake dataset

| | |
|---|---|
| Content | Earthquakes of magnitude **2.5+** (worldwide), type "earthquake" |
| Location | `03_Frontend/public/data/quakes/` — one file per month (`2026-12.json`) and `manifest.json` |
| Row format | `[id, time (unix seconds), lat, lon, depth km, magnitude, place]`, one row per line (small git diffs) |
| Update | Daily at 03:17 UTC by `.github/workflows/update-quakes.yml` → `tools/update_quakes.py` |
| History | The first run downloads the last 365 days; the dataset then keeps growing every day |

**First run (once):** open the **Actions** tab on GitHub → **Update earthquake data** → **Run workflow**. It downloads the history, commits the files, and Render deploys them. After that the daily schedule takes over.

**Run it yourself (optional):**

```bash
python tools/update_quakes.py --days 365            # first run / normal update
python tools/update_quakes.py --rebuild --days 730  # start over with more history
python -m unittest tools/test_update_quakes.py -v   # offline tests (no internet needed)
```

Settings (minimum magnitude, overlap, chunk size) are constants at the top of `tools/update_quakes.py`.

---

## 🔎 Guide pages and SEO

The folders `03_Frontend/public/en/` and `03_Frontend/public/az/` contain 10 static HTML pages (5 topics × 2 languages). They are plain HTML, so search engines and readers get the full text without running JavaScript.

| Page | Type |
|---|---|
| Recent Earthquakes Near Baku | live: the latest events within 250 km of Baku, monthly counts, seismic setting |
| Earthquake Activity in Azerbaijan | live: statistics, strongest events of the last 12 months, tectonics |
| Seismic Activity in the Caucasus | live: depth classes, strongest events, notable historical earthquakes |
| Understanding Earthquake Magnitude | educational: Richter vs moment magnitude, energy, typical effects |
| What Causes Earthquakes? | educational: plates, faults, depth, P and S waves, prediction |

- **Generated, not hand-edited:** `tools/build_seo_pages.py` rebuilds all pages, `sitemap.xml` and `robots.txt` from the stored dataset. The daily GitHub Actions workflow runs it right after the data update. To edit a text, change the script, not the HTML files.
- **Markup:** unique title and description, `canonical`, `hreflang` (en/az), Open Graph, JSON-LD (breadcrumbs and article), one `h1` per page, internal links between the guides and the app (☰ Menu → Guides).
- **Site address:** the pages use `SITE_URL` (default `https://geoquake-web.onrender.com`). If you move to your own domain, change it in `.github/workflows/update-quakes.yml`, in the `canonical` / `og:url` / JSON-LD of `03_Frontend/index.html`, and rebuild with `SITE_URL=https://your-domain python tools/build_seo_pages.py`.
- **Google Search Console:** verify the site, then submit `sitemap.xml` under *Sitemaps*. Indexing takes days to weeks.
- **Tests:** `python -m unittest tools/test_build_seo_pages.py -v` (HTML structure, links, sitemap, escaping).

---

## 🇦🇿 Azerbaijan dataset

☰ Menu → **Data → Azerbaijan only** shows your own earthquake records for Azerbaijan instead of USGS data. The records live in [`03_Frontend/public/data/azerbaijan.json`](03_Frontend/public/data/azerbaijan.json), a plain JSON array. To add data, edit that file on GitHub and commit; Render redeploys the site, no code changes needed.

Required fields per record: `magnitude`, `latitude`, `longitude`. Optional: `id`, `depth`, `time` (ISO 8601), `place`, `source`, `url`. See [`public/data/README.md`](03_Frontend/public/data/README.md) for the full format. In this mode the time-period and minimum-magnitude filters are not applied, so every record is shown; the radius still works once you pick a place.

---

## 📡 API (optional)

The website no longer needs this REST API; it is kept for future features (statistics, risk classification, user accounts).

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
│   ├── public/           # favicon, robots.txt, sitemap.xml, en/ and az/ guide pages (generated)
│   │   └── data/         # quakes/ (daily-updated dataset), azerbaijan.json + format docs
│   ├── src/              # App.jsx, Calculator.jsx, seismo.js (+ tests), App.css, main.jsx, CHANGELOG.md
│   └── package.json
├── tools/                # update_quakes.py (data updater), build_seo_pages.py (guide pages) + offline tests
├── .github/workflows/    # update-quakes.yml (daily data update)
├── 04_QA/                # test scenarios
└── README.md
```

---

## 🚀 Run locally

**Requirements:** Node.js 18+, Python 3.10+, Git. PostgreSQL is only needed for the optional backend.

```bash
git clone https://github.com/mickael044/GeoQuake.git
cd GeoQuake
```

**1. Database (optional backend only)** — create a PostgreSQL database (for example `geoquake`). Tables are created automatically when the backend starts.

**2. Backend (optional)**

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
Open the address Vite prints (usually http://localhost:5173). The frontend does not need the backend: without a stored dataset it queries USGS directly (no API key needed). To create the dataset locally run `python tools/update_quakes.py --days 30` first.

> Never commit your `.env` file. It is listed in `.gitignore`.

---

## ☁️ Deployment

| Part | Where | Notes |
|---|---|---|
| Frontend + dataset | Render Static Site | Auto-deploys on every push, including the daily data commit from GitHub Actions |
| Data updater | GitHub Actions | `.github/workflows/update-quakes.yml` (needs no secrets) |
| Backend (optional) | Render Web Service | Set the `DATABASE_URL` environment variable (Neon connection string) |
| Database (optional) | Neon PostgreSQL | Keep the connection string only in Render's environment variables |

---

## 🧪 Testing

Manual test scenarios for the API and the UI are in [`04_QA/test_scenarios.md`](04_QA/test_scenarios.md). The data updater has offline unit tests: `python -m unittest tools/test_update_quakes.py -v`. The guide-page generator has offline tests too: `python -m unittest tools/test_build_seo_pages.py -v`. The seismic formulas have unit tests too: `cd 03_Frontend && node --test src/seismo.test.js`.

## 🔒 Privacy

The site uses [GoatCounter](https://www.goatcounter.com/) for anonymous, cookie-free visit statistics. No personal data is collected. Your menu options are stored only in your own browser (`localStorage`). As with any web map, your browser contacts the USGS API, Nominatim and the map tile servers directly, so those services see your IP address.

## 🗺 Roadmap

- Statistics page (magnitude and depth charts, earthquakes over time)
- Seismic **risk classification** (LOW / MEDIUM / HIGH) from historical data — a statistical assessment, *not* a prediction
- User accounts and saved locations
- ShakeMap images for strong earthquakes and a gallery of landmark earthquakes
- Historical dataset (M4.5+ since 2000) loaded on demand
- Travel-time tables (e.g. IASP91) in the calculator for distant earthquakes
- Own domain and an Open Graph preview image for link sharing
- Using the backend for statistics and risk classification
- Moving the Azerbaijan dataset into the database with an upload page
- Docker setup (`docker-compose up --build`) and automated tests

## ⚠️ Disclaimer

GeoQuake **does not predict earthquakes**. It only displays past events reported by USGS and must not replace official safety guidance.

## 👤 Author

**Mikayil Hasanov** — AI & Machine Learning Engineer, Geophysics Engineering student
[LinkedIn](https://www.linkedin.com/in/mikayil-hasanov-23b1b1385/) · [GitHub](https://github.com/mickael044)

## 📄 Data sources

Earthquake data: [USGS](https://earthquake.usgs.gov/) · Maps: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, © OpenTopoMap, Esri · Geocoding: Nominatim