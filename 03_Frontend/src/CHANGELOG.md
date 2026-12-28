# Changelog

Format: [Semantic Versioning](https://semver.org/) — `MAJOR.MINOR.PATCH`.
The current version is shown in the app: **☰ Menu → bottom of the panel**.
Update `APP_VERSION` in `03_Frontend/src/App.jsx` and the version badge in `README.md` with every release.

## [2.2.0] — 2026-12-24
### Added
- Five guide pages in English and Azerbaijani (10 static HTML pages): *Recent Earthquakes Near Baku*, *Earthquake Activity in Azerbaijan*, *Seismic Activity in the Caucasus* (rebuilt every day from the dataset), *Understanding Earthquake Magnitude* and *What Causes Earthquakes?* (educational)
- `tools/build_seo_pages.py` (with offline tests) runs in the daily workflow and also writes `sitemap.xml` and `robots.txt`
- Search-engine markup: canonical and hreflang links, Open Graph tags, JSON-LD, favicon, a crawlable static fallback in `index.html`
- Menu → **Guides** links to the pages in the selected language
### Changed
- `index.html` now has a full SEO head (the Google Search Console verification tag is kept)

## [2.1.1] — 2026-12-23
### Changed
- The seismic wave calculator is now a floating panel: drag it by the title bar (or move it with the arrow keys; Shift = bigger steps) and keep using the map while it is open
- The calculator remembers its position while the page stays open
- Selecting another earthquake on the map or in the list updates "Use the selected earthquake" without closing the calculator

## [2.1.0] — 2026-12-15
### Added
- Seismic wave calculator (☰ Menu → Calculator): P and S arrival times, distance from the S–P time, wave speed, local magnitude (Richter nomogram formula) and energy / TNT equivalent
- Earth models for the wave speeds: crust, mean crust, upper mantle, or custom Vp / Vs
- "Use the selected earthquake" button fills the calculator from the earthquake selected in the list
- Popups show the estimated P / S arrival times at the selected point (up to 300 km)
- Unit tests for the formulas (`node --test src/seismo.test.js`)

## [2.0.0] — 2026-12-10
### Added
- Stored earthquake dataset: M2.5+ earthquakes collected from USGS into monthly JSON files in `03_Frontend/public/data/quakes/` (+ `manifest.json`)
- Daily GitHub Actions workflow (`.github/workflows/update-quakes.yml`) running `tools/update_quakes.py`: appends new earthquakes, corrects revised or deleted ones, commits the result
- The last 7 days are merged live from the USGS summary feed, so the data is never older than a few minutes
- Dataset info line in the list (number of stored earthquakes, last update); note when more than 3000 events match a search
- Offline tests for the updater (`tools/test_update_quakes.py`)
### Changed
- Searches run entirely in the browser on the stored dataset: no waiting for the server, the "server is waking up" notice is gone
- Map uses canvas rendering to stay fast with thousands of markers
- The frontend no longer calls the FastAPI/Neon backend; the backend stays for future features (statistics, risk classification)
- If the stored dataset is not available, the app falls back to querying USGS directly
### Removed
- `VITE_API_URL` is no longer used by the frontend

## [1.5.0] — 2026-12-10
### Added
- World view on first load: the latest M4.5+ earthquakes worldwide (up to 500 events, at most the last 30 days), loaded straight from USGS so there is no waiting for the server
- Menu → **Data** switch: **World (USGS)** or **Azerbaijan only**
- Own Azerbaijan dataset in `03_Frontend/public/data/azerbaijan.json` (plain JSON array, format described in `public/data/README.md`); records can be added by editing the file on GitHub
- Fallback to USGS: if the backend does not answer within 6 seconds, place searches are loaded directly from USGS and the list shows a note
### Changed
- Cold-start notice now explains that searches load directly from USGS while the server wakes up
- Distance is shown only when a place is selected; the "Nearest" sort is disabled until then
- List title depends on the data source (world / nearby / Azerbaijan)
- In Azerbaijan mode the time-period and minimum-magnitude filters are not applied (every record is shown); the radius still works once a place is picked
- Missing dates in custom data are shown as "—"
- Map minimum zoom set to 2
### Docs
- README rewritten for v1.5.0 (architecture, Azerbaijan dataset, privacy note)

## [1.4.0] — 2026-10-21
### Added
- Language switch (Azərbaycanca / English) in Menu → Options
- "Contact the developer" section (email, LinkedIn) in the menu
- Version number shown in the menu

## [1.3.0]
### Added
- Menu with Options: time period, minimum magnitude, map type (street / terrain / satellite), radius circle and legend toggles
- About section with data sources

## [1.2.0]
### Added
- USGS-style earthquake list: sorting (newest / strongest / nearest), "only visible on map" filter
- Click a list item to focus the earthquake on the map; popup with USGS link
### Changed
- Marker size now shows magnitude, marker color shows depth
### Fixed
- Map no longer jumps back to its starting view after zooming or panning

## [1.1.0]
### Added
- Radius selector (10 / 25 / 50 / 100 / 250 km)
- "Near me" button (browser geolocation)
- Distance shown for every earthquake
- Cold-start notice for the free Render server and a `/health` endpoint
### Changed
- More reliable database connection (Neon), faster nearby queries

## [1.0.0]
### Added
- Place search, interactive map with earthquake markers (USGS data), FastAPI backend with PostgreSQL