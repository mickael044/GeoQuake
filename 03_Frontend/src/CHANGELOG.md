# Changelog

Format: [Semantic Versioning](https://semver.org/) — `MAJOR.MINOR.PATCH`.
The current version is shown in the app: **☰ Menu → bottom of the panel**.
Update `APP_VERSION` in `03_Frontend/src/App.jsx` and the version badge in `README.md` with every release.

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
