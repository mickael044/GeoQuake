import { useEffect, useMemo, useRef, useState } from "react";
import axios from "axios";
import Calculator from "./Calculator.jsx";
import { arrival, MODELS } from "./seismo.js";
import { MapContainer, TileLayer, CircleMarker, Circle, Popup, useMap, useMapEvents } from "react-leaflet";

const USGS_API = "https://earthquake.usgs.gov/fdsnws/event/1/query";
const DATA_URL = `${import.meta.env.BASE_URL}data/quakes/`; // GitHub Actions hər gün yeniləyir (tools/update_quakes.py)
const LIVE_FEED = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_week.geojson"; // son 7 gün, canlı
const MAX_SHOWN = 3000; // xəritədə eyni anda ən çox bu qədər zəlzələ
const RADII = [10, 25, 50, 100, 250];
const ZOOM = { 10: 11, 25: 10, 50: 9, 100: 8, 250: 7 };
const WORLD_CENTER = [25, 15];
const WORLD_ZOOM = 2;
const AZ_CENTER = [40.2, 47.7];
const AZ_ZOOM = 7;
const DEFAULT_OPTS = { days: 365, minMag: 2.5, base: "osm", circle: true, legend: true, lang: "az", source: "world" };
const DAYS = [1, 7, 30, 365];
const MAGS = [2.5, 3, 4, 5, 6];
const BASES = {
  osm: { url: "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", attr: "&copy; OpenStreetMap contributors", maxZoom: 19 },
  topo: { url: "https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png", attr: "&copy; OpenStreetMap contributors, SRTM | &copy; OpenTopoMap (CC-BY-SA)", maxZoom: 17 },
  sat: { url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", attr: "Tiles &copy; Esri", maxZoom: 18 },
};
function loadOpts() {
  try {
    return { ...DEFAULT_OPTS, ...JSON.parse(localStorage.getItem("geoquake.opts") || "{}") };
  } catch {
    return DEFAULT_OPTS;
  }
}
function saveOpts(o) {
  try {
    localStorage.setItem("geoquake.opts", JSON.stringify(o));
  } catch {
    /* brauzer saxlamağa icazə vermir — vacib deyil */
  }
}
// Developerlə əlaqə (Menu → Developerlə əlaqə)
const CONTACT_EMAIL = "mikayilhesenov2007@gmail.com";
const LINKEDIN_URL = "https://www.linkedin.com/in/mikayil-hasanov-23b1b1385/";
// Bələdçi səhifələr (public/{en,az}/<slug>/index.html, tools/build_seo_pages.py yaradır)
const GUIDES = [
  { en: ["recent-earthquakes-near-baku", "Recent Earthquakes Near Baku"], az: ["baki-yaxinligindaki-son-zelzeleler", "Bakı yaxınlığında son zəlzələlər"] },
  { en: ["earthquake-activity-azerbaijan", "Earthquake Activity in Azerbaijan"], az: ["azerbaycanda-zelzele-fealiyyeti", "Azərbaycanda zəlzələ fəaliyyəti"] },
  { en: ["seismic-activity-caucasus", "Seismic Activity in the Caucasus"], az: ["qafqazda-seysmik-fealiyyet", "Qafqazda seysmik fəaliyyət"] },
  { en: ["understanding-earthquake-magnitude", "Understanding Earthquake Magnitude"], az: ["zelzele-magnitudunu-anlamaq", "Zəlzələ magnitudunu anlamaq"] },
  { en: ["what-causes-earthquakes", "What Causes Earthquakes?"], az: ["zelzeleler-niye-bas-verir", "Zəlzələlər niyə baş verir?"] },
];
// Layihə versiyası (Semantic Versioning: MAJOR.MINOR.PATCH). Hər yeniləmədə burada dəyiş.
const APP_VERSION = "2.2.0";

// ---------- Dillər / Languages ----------
const T = {
  az: {
    langName: "Azərbaycanca",
    placeholder: "Ərazi adı, məs. Baku", placeLabel: "Ərazi adı",
    search: "Axtar", searching: "Axtarılır...", nearMe: "📍 Mənə yaxın", nearMeTitle: "Mövqeyimə yaxın zəlzələlər",
    radiusLabel: "Radius (km)", menuBtn: "☰ Menyu",
    directNote: "Saxlanmış məlumat bazası əlçatan deyil — məlumat birbaşa USGS-dən yükləndi.",
    dbInfo: (n, d) => `Saxlanmış baza: ${n.toLocaleString("az-AZ")} zəlzələ · yenilənib ${d}`,
    capNote: (shown, total) => `Ən güclü ${shown} zəlzələ göstərilir (cəmi ${total}). Radiusu kiçildin.`,
    loadFail: "Məlumat yüklənmədi. İnternet bağlantınızı yoxlayıb yenidən cəhd edin.",
    enterPlace: "Ərazi adı daxil edin.", notFound: (n) => `"${n}" tapılmadı. Başqa ad yoxlayın.`,
    noGeo: "Brauzeriniz geolokasiyanı dəstəkləmir.", geoDenied: "Mövqe icazəsi verilmədi. Ərazi adı ilə axtarın.",
    selectedPoint: "Seçilmiş nöqtə",
    time: "Vaxt", coords: "Koordinat", depth: "Dərinlik", distance: "Məsafə", away: "uzaqda", dataSource: "Mənbə",
    listTitle: "Yaxın zəlzələlər", worldTitle: "Dünya üzrə son zəlzələlər (M4.5+)", azTitle: "Azərbaycan zəlzələləri",
    sortLabel: "Sıralama", onlyOnMap: "Yalnız xəritədə görünənlər",
    sorts: { time: "Ən yeni", mag: "Ən güclü", dist: "Ən yaxın" },
    legendDepthAria: "Rəng dərinliyi göstərir", legendDepth: "Rəng = dərinlik (km):",
    legendSizeAria: "Ölçü magnitude göstərir", legendSize: "Ölçü = magnitude:",
    hintWorld: "Dünya üzrə son güclü zəlzələlər göstərilir. Yaxın zəlzələlər üçün ərazi adı yazın və ya “Mənə yaxın” seçin.",
    hintAz: "Azərbaycan məlumat bazası göstərilir. Ərazi seçib radiusa görə süzə bilərsiniz.",
    noResults: (r) => `Bu ərazidə ${r} km radiusda zəlzələ tapılmadı.`,
    azEmpty: "Azərbaycan məlumat bazası hələ boşdur. Məlumatlar tezliklə əlavə olunacaq.",
    azNoResults: (r) => `Bu ərazidə ${r} km radiusda Azərbaycan məlumatı yoxdur.`,
    noneVisible: "Xəritənin görünən hissəsində zəlzələ yoxdur.",
    agoMin: "dəq əvvəl", agoHour: "saat əvvəl", agoDay: "gün əvvəl",
    menu: "Menyu", close: "Bağla", options: "Seçimlər",
    source: "Məlumat", srcWorld: "Dünya (USGS)", srcAz: "Yalnız Azərbaycan",
    worldNote: "Məlumat USGS-dən götürülüb özümüzdə saxlanılır və hər gün yenilənir; son 7 gün canlı əlavə olunur. Dünya üzrə son güclü zəlzələlər göstərilir; yaxın zəlzələlər üçün ərazi axtarın.",
    azNote: "Azərbaycan ərazisi üçün öz məlumat bazamız. Bu rejimdə zaman və magnitude süzgəcləri tətbiq olunmur.",
    language: "Dil",
    period: "Zaman dövrü", days: { 1: "Son 24 saat", 7: "Son 7 gün", 30: "Son 30 gün", 365: "Son 1 il" },
    minMag: "Minimum magnitude", mapType: "Xəritə növü",
    bases: { osm: "Küçə xəritəsi (OpenStreetMap)", topo: "Relyef (OpenTopoMap)", sat: "Peyk (Esri)" },
    showCircle: "Radius dairəsini göstər", showLegend: "Rəng və ölçü izahını göstər", reset: "Defolt ayarlara qayıt",
    about: "Haqqında",
    aboutText: "GeoQuake zəlzələ məlumatlarını göstərir; zəlzələnin nə vaxt baş verəcəyini proqnozlaşdırmır.",
    srcQuakes: "Zəlzələ məlumatı", srcMap: "Xəritə", srcSearch: "Ərazi axtarışı",
    contact: "Developerlə əlaqə", contactText: "Sual, təklif və ya xəta barədə yaza bilərsiniz.",
    developer: "Developer", email: "E-poçt", linkedin: "LinkedIn",
    version: "Versiya",
    guides: "Bələdçilər",
    arriveRow: "P / S gəlir (≈)",
    calc: {
      open: "🧮 Kalkulyator", title: "Seysmik dalğa kalkulyatoru", dragHint: "Başlıqdan tutub sürüşdürün (və ya ox düymələrindən istifadə edin)",
      tabs: { arrival: "Gəlmə vaxtı", distance: "Məsafə (S–P)", speed: "Sürət", magnitude: "Magnitude / enerji" },
      model: "Yer qatı modeli (dalğa sürətləri)",
      models: { crust: "Qabıq: Vp 6.0, Vs 3.5 km/s", crust2: "Orta qabıq: Vp 6.5, Vs 3.75 km/s", mantle: "Üst mantiya: Vp 8.1, Vs 4.5 km/s", custom: "Xüsusi qiymətlər" },
      vp: "Vp (P dalğası)", vs: "Vs (S dalğası)",
      epi: "Episentr məsafəsi", depth: "Dərinlik", depthOpt: "Dərinlik (istəyə bağlı)", lag: "S–P fərqi", dist: "Məsafə", time: "Gəlmə vaxtı",
      amp: "Maksimum amplituda (Wood–Anderson)", magIn: "Magnitude (boş qalsa, hesablanmış ML götürülür)",
      useSelected: "Seçilmiş zəlzələni götür",
      noSelected: "Zəlzələni götürmək üçün əvvəl ərazi axtarın və siyahıdan zəlzələ seçin.",
      selectedInfo: (place, m) => `Götürüldü: M ${m} — ${place}`,
      r: { hypo: "Hiposentrə məsafə", epi: "Episentr məsafəsi", tp: "P dalğası gəlir", ts: "S dalğası gəlir", lag: "S–P fərqi (S dalğasına qədər gözləmə)", perSec: "Hər 1 saniyəlik S–P fərqi", speed: "Orta sürət", which: "Bu sürət", ml: "Yerli magnitude (ML)", energy: "Enerji", tnt: "TNT ekvivalenti" },
      wave: { p: "P dalğasına yaxındır", s: "S dalğasına yaxındır", none: "P və S üçün tipik qiymətdən fərqlənir" },
      farWarn: "Uzaq məsafə (> 300 km): sabit sürət modeli qeyri-dəqiqdir, çünki dalğalar mantiyadan keçir.",
      modelErr: "Vs, Vp-dən kiçik və hər ikisi müsbət olmalıdır.",
      note: "Sadələşdirilmiş model: sabit sürət və düz xətt; real sürətlər layların tərkibindən asılıdır. Magnitude düsturu (log A + 3·log(8Δt) − 2.92) Richter nomoqramının təqribi forması, Cənubi Kaliforniya üçün kalibrə olunub; xətası ±0.3 və daha çox ola bilər, yalnız yaxın (təxminən < 600 km) hadisələrə uyğundur. Enerji: log E = 1.5·M + 4.8 (joul). Təhsil məqsədlidir.",
    },
  },
  en: {
    langName: "English",
    placeholder: "Place name, e.g. Baku", placeLabel: "Place name",
    search: "Search", searching: "Searching...", nearMe: "📍 Near me", nearMeTitle: "Earthquakes near my location",
    radiusLabel: "Radius (km)", menuBtn: "☰ Menu",
    directNote: "The stored dataset is unavailable — data was loaded directly from USGS.",
    dbInfo: (n, d) => `Stored dataset: ${n.toLocaleString("en-GB")} earthquakes · updated ${d}`,
    capNote: (shown, total) => `Showing the ${shown} strongest earthquakes (${total} in total). Reduce the radius.`,
    loadFail: "Could not load data. Please check your connection and try again.",
    enterPlace: "Please enter a place name.", notFound: (n) => `"${n}" was not found. Try another name.`,
    noGeo: "Your browser does not support geolocation.", geoDenied: "Location permission was denied. Search by place name instead.",
    selectedPoint: "Selected point",
    time: "Time", coords: "Coordinates", depth: "Depth", distance: "Distance", away: "away", dataSource: "Source",
    listTitle: "Nearby earthquakes", worldTitle: "Latest earthquakes worldwide (M4.5+)", azTitle: "Azerbaijan earthquakes",
    sortLabel: "Sort by", onlyOnMap: "Only those visible on the map",
    sorts: { time: "Newest", mag: "Strongest", dist: "Nearest" },
    legendDepthAria: "Color shows depth", legendDepth: "Color = depth (km):",
    legendSizeAria: "Size shows magnitude", legendSize: "Size = magnitude:",
    hintWorld: "Showing the latest strong earthquakes worldwide. Type a place name or choose “Near me” to see nearby events.",
    hintAz: "Showing the Azerbaijan dataset. Pick a place to filter by radius.",
    noResults: (r) => `No earthquakes found within ${r} km of this location.`,
    azEmpty: "The Azerbaijan dataset is empty for now. Data will be added soon.",
    azNoResults: (r) => `No Azerbaijan data within ${r} km of this location.`,
    noneVisible: "No earthquakes in the visible part of the map.",
    agoMin: "min ago", agoHour: "h ago", agoDay: "d ago",
    menu: "Menu", close: "Close", options: "Options",
    source: "Data", srcWorld: "World (USGS)", srcAz: "Azerbaijan only",
    worldNote: "Data from USGS is stored on our side and updated daily; the last 7 days are added live. Shows the latest strong earthquakes worldwide; search a place for nearby events.",
    azNote: "Our own dataset for Azerbaijan. Time and magnitude filters do not apply in this mode.",
    language: "Language",
    period: "Time period", days: { 1: "Last 24 hours", 7: "Last 7 days", 30: "Last 30 days", 365: "Last year" },
    minMag: "Minimum magnitude", mapType: "Map type",
    bases: { osm: "Street map (OpenStreetMap)", topo: "Terrain (OpenTopoMap)", sat: "Satellite (Esri)" },
    showCircle: "Show radius circle", showLegend: "Show color and size legend", reset: "Reset to defaults",
    about: "About",
    aboutText: "GeoQuake shows earthquake data; it does not predict when an earthquake will happen.",
    srcQuakes: "Earthquake data", srcMap: "Map", srcSearch: "Place search",
    contact: "Contact the developer", contactText: "Questions, suggestions or bug reports are welcome.",
    developer: "Developer", email: "Email", linkedin: "LinkedIn",
    version: "Version",
    guides: "Guides",
    arriveRow: "P / S arrive (≈)",
    calc: {
      open: "🧮 Calculator", title: "Seismic wave calculator", dragHint: "Drag the title bar to move the window (or use the arrow keys)",
      tabs: { arrival: "Arrival time", distance: "Distance (S–P)", speed: "Wave speed", magnitude: "Magnitude / energy" },
      model: "Earth model (wave speeds)",
      models: { crust: "Crust: Vp 6.0, Vs 3.5 km/s", crust2: "Mean crust: Vp 6.5, Vs 3.75 km/s", mantle: "Upper mantle: Vp 8.1, Vs 4.5 km/s", custom: "Custom values" },
      vp: "Vp (P wave)", vs: "Vs (S wave)",
      epi: "Epicentral distance", depth: "Depth", depthOpt: "Depth (optional)", lag: "S–P time", dist: "Distance", time: "Travel time",
      amp: "Maximum amplitude (Wood–Anderson)", magIn: "Magnitude (if empty, the calculated ML is used)",
      useSelected: "Use the selected earthquake",
      noSelected: "To use an earthquake, first search a place and pick one from the list.",
      selectedInfo: (place, m) => `Loaded: M ${m} — ${place}`,
      r: { hypo: "Distance to the focus", epi: "Epicentral distance", tp: "P wave arrives after", ts: "S wave arrives after", lag: "S–P time (wait until the S wave)", perSec: "Distance per 1 s of S–P time", speed: "Average speed", which: "This speed is", ml: "Local magnitude (ML)", energy: "Energy", tnt: "TNT equivalent" },
      wave: { p: "close to a P wave", s: "close to an S wave", none: "different from typical P and S values" },
      farWarn: "Long distance (> 300 km): the constant-speed model is inaccurate because the waves travel through the mantle.",
      modelErr: "Vs must be smaller than Vp, and both must be positive.",
      note: "Simplified model: constant speed along a straight line; real speeds depend on the rock layers. The magnitude formula (log A + 3·log(8Δt) − 2.92) is the approximate form of the Richter nomogram, calibrated for Southern California; its error can be ±0.3 or more and it only suits nearby events (roughly < 600 km). Energy: log E = 1.5·M + 4.8 (joules). For education only.",
    },
  },
};

// Rəng = dərinlik (dərin → tünd), ölçü = magnitude
const DEPTHS = [
  { max: 10, color: "#fff2a8", label: "0–10" },
  { max: 30, color: "#fdbf6f", label: "10–30" },
  { max: 70, color: "#f4793a", label: "30–70" },
  { max: 300, color: "#b2282e", label: "70–300" },
  { max: Infinity, color: "#4b0a2b", label: "300+" },
];
const depthColor = (d) => (DEPTHS.find((x) => (d ?? 0) < x.max) || DEPTHS[DEPTHS.length - 1]).color;
const markerSize = (m) => Math.max(4, Math.pow(m || 0, 1.6)); // M3≈6, M5≈13, M7≈22
const SIZE_SAMPLES = [3, 5, 7];
function fmtDate(iso, lang) {
  const d = new Date(iso);
  return isNaN(d) ? "—" : d.toLocaleString(lang === "en" ? "en-GB" : "az-AZ");
}
const fmtDepth = (d) => (d == null ? "?" : Number(d).toFixed(1).replace(/\.0$/, ""));
const usgsLink = (id) => `https://earthquake.usgs.gov/earthquakes/eventpage/${id}`;
const fmtCoord = (lat, lon) => `${Math.abs(lat).toFixed(3)}°${lat >= 0 ? "N" : "S"} ${Math.abs(lon).toFixed(3)}°${lon >= 0 ? "E" : "W"}`;
function ago(iso, t) {
  const ms = Date.now() - new Date(iso);
  if (isNaN(ms)) return "";
  const min = Math.max(0, Math.round(ms / 60000));
  if (min < 60) return `${min} ${t.agoMin}`;
  if (min < 1440) return `${Math.round(min / 60)} ${t.agoHour}`;
  return `${Math.round(min / 1440)} ${t.agoDay}`;
}
const timeOf = (q) => +new Date(q.time) || 0;
const SORTS = {
  time: { fn: (a, b) => timeOf(b) - timeOf(a) },
  mag: { fn: (a, b) => (b.magnitude ?? -1) - (a.magnitude ?? -1) },
  dist: { fn: (a, b) => (a.distance_km ?? 0) - (b.distance_km ?? 0) },
};

// ---------- Məlumat yükləmə / Data loading ----------
function haversine(lat1, lon1, lat2, lon2) {
  const R = 6371.0088, rad = Math.PI / 180;
  const dLat = (lat2 - lat1) * rad, dLon = (lon2 - lon1) * rad;
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(a));
}
const round1 = (x) => Math.round(x * 10) / 10;
const daysAgo = (n) => new Date(Date.now() - n * 864e5).toISOString();

// USGS GeoJSON -> tətbiqin formatı
function parseUsgs(json, p) {
  return (json.features || [])
    .filter((f) => f.properties && f.properties.mag != null && f.geometry)
    .map((f) => {
      const [lon, lat, depth] = f.geometry.coordinates;
      const q = {
        id: f.id,
        magnitude: f.properties.mag,
        latitude: lat,
        longitude: lon,
        depth: depth ?? 0,
        place: f.properties.place || "—",
        ts: f.properties.time,
        time: new Date(f.properties.time).toISOString(),
      };
      if (p) q.distance_km = round1(haversine(p.lat, p.lon, lat, lon));
      return q;
    });
}
async function usgsQuery(params, p) {
  const res = await axios.get(USGS_API, {
    params: { format: "geojson", orderby: "time", limit: 500, ...params },
    timeout: 20000,
  });
  return parseUsgs(res.data, p);
}

// --- Saxlanmış baza: aylıq fayllar (public/data/quakes/YYYY-MM.json) + manifest.json ---
// Sətir formatı: [id, vaxt(saniyə), enlik, uzunluq, dərinlik, magnitude, yer]
const store = { manifest: undefined, pending: new Map(), byId: new Map(), arr: null, livePromise: null };
const getAll = () => (store.arr ||= Array.from(store.byId.values()));

function putRows(rows) {
  for (const a of rows) {
    store.byId.set(a[0], {
      id: a[0], ts: a[1] * 1000, time: new Date(a[1] * 1000).toISOString(),
      latitude: a[2], longitude: a[3], depth: a[4], magnitude: a[5], place: a[6] || "—",
    });
  }
  store.arr = null;
}
function monthKeys(days) {
  const keys = [];
  const end = new Date();
  const start = new Date(Date.now() - days * 864e5);
  let y = start.getUTCFullYear(), m = start.getUTCMonth();
  while (y < end.getUTCFullYear() || (y === end.getUTCFullYear() && m <= end.getUTCMonth())) {
    keys.push(`${y}-${String(m + 1).padStart(2, "0")}`);
    if (++m > 11) { m = 0; y++; }
  }
  return keys;
}
function loadMonth(key, file) {
  if (!store.pending.has(key)) {
    const p = axios.get(DATA_URL + file, { timeout: 30000 }).then((res) => {
      if (!Array.isArray(res.data)) throw new Error("bad month file");
      putRows(res.data);
    });
    p.catch(() => store.pending.delete(key)); // xəta olsa sonra yenidən cəhd edilsin
    store.pending.set(key, p);
  }
  return store.pending.get(key);
}
// Lazım olan ayları yüklə. Baza yoxdursa (hələ yaradılmayıb) false qaytarır.
async function ensureData(days) {
  try {
    if (store.manifest === undefined) {
      const res = await axios.get(DATA_URL + "manifest.json", { timeout: 15000 });
      store.manifest = res.data && typeof res.data === "object" && res.data.months ? res.data : null;
    }
  } catch {
    return false; // müvəqqəti xəta: növbəti dəfə yenidən yoxlanacaq
  }
  const man = store.manifest;
  if (!man) return false;
  try {
    await Promise.all(monthKeys(days).filter((k) => man.months[k]).map((k) => loadMonth(k, man.months[k].file)));
    return true;
  } catch {
    return false;
  }
}
// Son 7 gün USGS-in canlı siyahısından: baza ilə arasındakı boşluğu doldurur
function startLive() {
  if (!store.livePromise) {
    store.livePromise = axios
      .get(LIVE_FEED, { timeout: 8000 })
      .then((res) => {
        for (const q of parseUsgs(res.data, null)) store.byId.set(q.id, q);
        store.arr = null;
      })
      .catch(() => {});
  }
  return store.livePromise;
}
const liveReady = () => Promise.race([startLive(), new Promise((r) => setTimeout(r, 2500))]);

// Axtarış tamamilə brauzerdə gedir -> şəbəkə gözləməsi yoxdur
function queryLocal(p, r, o) {
  const all = getAll();
  if (!p) {
    const since = Date.now() - Math.min(o.days, 30) * 864e5;
    const list = all.filter((q) => q.ts >= since && q.magnitude >= Math.max(o.minMag, 4.5));
    list.sort((a, b) => b.ts - a.ts);
    return { list: list.slice(0, 500), truncated: null };
  }
  const since = Date.now() - o.days * 864e5;
  const dlat = r / 111;
  const dlon = r / (111 * Math.max(Math.cos((p.lat * Math.PI) / 180), 0.01));
  const wrap = p.lon - dlon < -180 || p.lon + dlon > 180; // tarix xətti yaxınlığı
  let list = [];
  for (const q of all) {
    if (q.ts < since || q.magnitude < o.minMag) continue;
    if (Math.abs(q.latitude - p.lat) > dlat) continue;
    if (!wrap && Math.abs(q.longitude - p.lon) > dlon) continue;
    const d = haversine(p.lat, p.lon, q.latitude, q.longitude);
    if (d <= r) list.push({ ...q, distance_km: round1(d) });
  }
  let truncated = null;
  if (list.length > MAX_SHOWN) {
    truncated = { shown: MAX_SHOWN, total: list.length };
    list.sort((a, b) => b.magnitude - a.magnitude);
    list = list.slice(0, MAX_SHOWN);
  }
  return { list, truncated };
}
// Ehtiyat yol: baza hələ yoxdursa birbaşa USGS
function loadGlobalDirect(o) {
  return usgsQuery({ starttime: daysAgo(Math.min(o.days, 30)), minmagnitude: Math.max(o.minMag, 4.5) }, null);
}
function loadNearbyDirect(p, r, o) {
  return usgsQuery({ latitude: p.lat, longitude: p.lon, maxradiuskm: r, starttime: daysAgo(o.days), minmagnitude: o.minMag }, p);
}
// Azərbaycan: öz məlumatımız (public/data/azerbaijan.json)
async function loadAzerbaijan(p, r) {
  const res = await axios.get(`${import.meta.env.BASE_URL}data/azerbaijan.json`, { timeout: 15000 });
  const raw = Array.isArray(res.data) ? res.data : [];
  const all = raw
    .filter((q) => q && Number.isFinite(+q.magnitude) && Number.isFinite(+q.latitude) && Number.isFinite(+q.longitude))
    .map((q, i) => ({
      id: String(q.id ?? `az-${i}`),
      magnitude: +q.magnitude,
      latitude: +q.latitude,
      longitude: +q.longitude,
      depth: q.depth == null ? null : +q.depth,
      time: q.time ?? null,
      place: q.place || "Azerbaijan",
      source: q.source ?? null,
      url: q.url ?? null,
      custom: true,
    }));
  const list = p
    ? all
        .map((q) => ({ ...q, distance_km: round1(haversine(p.lat, p.lon, q.latitude, q.longitude)) }))
        .filter((q) => q.distance_km <= r)
    : all;
  return { list, total: all.length };
}

function Recenter({ lat, lon, zoom, focusKey }) {
  const map = useMap();
  // Yalnız yeni axtarış, radius və ya mənbə dəyişəndə işləyir; istifadəçinin sürüşdürməsi/zoom-u bunu tetikləmir
  useEffect(() => {
    map.setView([lat, lon], zoom);
  }, [lat, lon, zoom, focusKey, map]);
  return null;
}

function BoundsTracker({ onBounds }) {
  const map = useMapEvents({ moveend: () => onBounds(map.getBounds()) });
  useEffect(() => onBounds(map.getBounds()), [map]); // eslint-disable-line react-hooks/exhaustive-deps
  return null;
}

export default function App() {
  const [query, setQuery] = useState("");
  const [point, setPoint] = useState(null); // { lat, lon }
  const [radius, setRadius] = useState(100);
  const [quakes, setQuakes] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [loaded, setLoaded] = useState(false);
  const [direct, setDirect] = useState(false);
  const [azTotal, setAzTotal] = useState(null);
  const [dbMeta, setDbMeta] = useState(null);
  const [truncated, setTruncated] = useState(null);
  const [sort, setSort] = useState("time");
  const [onlyOnMap, setOnlyOnMap] = useState(false);
  const [bounds, setBounds] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [focusKey, setFocusKey] = useState(0);
  const [opts, setOpts] = useState(loadOpts);
  const [menuOpen, setMenuOpen] = useState(false);
  const [calcOpen, setCalcOpen] = useState(false);
  const t = T[opts.lang] || T.az;
  const [map, setMap] = useState(null);
  const markers = useRef({});

  async function run(task) {
    setLoading(true);
    setError("");
    try {
      await task();
    } catch (e) {
      setError(e.userMessage || t.loadFail);
    } finally {
      setLoading(false);
    }
  }

  // Bütün mənbələr üçün vahid yükləmə
  async function load(p, r, o) {
    let list;
    let isDirect = false;
    let total = null;
    let cut = null;
    let meta = null;
    if (o.source === "az") {
      ({ list, total } = await loadAzerbaijan(p, r));
    } else {
      const ok = await ensureData(p ? o.days : Math.min(o.days, 30));
      if (ok) {
        await liveReady();
        ({ list, truncated: cut } = queryLocal(p, r, o));
        meta = { count: store.manifest.count, updated: store.manifest.updated };
      } else {
        isDirect = true; // baza hələ yoxdur / əlçatmazdır
        list = p ? await loadNearbyDirect(p, r, o) : await loadGlobalDirect(o);
      }
    }
    setPoint(p);
    setQuakes(list);
    setDirect(isDirect);
    setAzTotal(total);
    setTruncated(cut);
    setDbMeta(meta);
    setSelectedId(null);
    setFocusKey((k) => k + 1);
    setLoaded(true);
  }

  // Açılışda dərhal dünya üzrə son zəlzələləri göstər, sonra qalan ayları arxa planda yüklə
  useEffect(() => {
    startLive();
    run(() => load(null, radius, opts)).then(() => ensureData(opts.days));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  function search() {
    const name = query.trim();
    if (!name) {
      setError(t.enterPlace);
      return;
    }
    run(async () => {
      const geo = await axios.get("https://nominatim.openstreetmap.org/search", {
        params: { q: name, format: "json", limit: 1 },
      });
      if (!geo.data.length) {
        const err = new Error("not found");
        err.userMessage = t.notFound(name);
        throw err;
      }
      await load({ lat: parseFloat(geo.data[0].lat), lon: parseFloat(geo.data[0].lon) }, radius, opts);
    });
  }

  function nearMe() {
    if (!navigator.geolocation) {
      setError(t.noGeo);
      return;
    }
    setLoading(true);
    setError("");
    navigator.geolocation.getCurrentPosition(
      (pos) => run(() => load({ lat: pos.coords.latitude, lon: pos.coords.longitude }, radius, opts)),
      () => {
        setLoading(false);
        setError(t.geoDenied);
      },
      { timeout: 10000 }
    );
  }

  function changeRadius(r) {
    setRadius(r);
    if (point) run(() => load(point, r, opts));
  }

  function changeOpt(patch) {
    const next = { ...opts, ...patch };
    setOpts(next);
    saveOpts(next);
    if ("source" in patch && patch.source !== opts.source) {
      run(() => load(null, radius, next)); // mənbə dəyişəndə təzədən başla
    } else if ("days" in patch || "minMag" in patch) {
      run(() => load(point, radius, next));
    }
  }

  useEffect(() => {
    document.documentElement.lang = opts.lang;
  }, [opts.lang]);

  useEffect(() => {
    if (!menuOpen && !calcOpen) return;
    const onKey = (e) => {
      if (e.key === "Escape") {
        setMenuOpen(false);
        setCalcOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [menuOpen, calcOpen]);

  const effSort = sort === "dist" && !point ? "time" : sort;
  const visible = useMemo(() => {
    const list = onlyOnMap && bounds ? quakes.filter((q) => bounds.contains([q.latitude, q.longitude])) : quakes;
    return [...list].sort(SORTS[effSort].fn);
  }, [quakes, effSort, onlyOnMap, bounds]);

  function selectQuake(q) {
    setSelectedId(q.id);
    if (map) {
      map.setView([q.latitude, q.longitude], Math.max(map.getZoom(), 9));
      markers.current[q.id]?.openPopup();
    }
  }

  const isAz = opts.source === "az";
  const center = point ? [point.lat, point.lon] : isAz ? AZ_CENTER : WORLD_CENTER;
  const zoom = point ? ZOOM[radius] : isAz ? AZ_ZOOM : WORLD_ZOOM;
  const listTitle = isAz ? t.azTitle : point ? t.listTitle : t.worldTitle;

  // Seçilmiş nöqtəyə P/S dalğasının təxmini gəlmə vaxtı (qabıq modeli, yalnız yaxın məsafə)
  function waveRow(q) {
    if (q.distance_km == null || q.distance_km > 300) return null;
    const a = arrival(q.distance_km, q.depth ?? 0, MODELS.crust.vp, MODELS.crust.vs);
    return a ? `${Math.round(a.tp)} s / ${Math.round(a.ts)} s` : null;
  }
  const selectedQuake = quakes.find((q) => q.id === selectedId) || null;

  function popupTitle(q) {
    const head = (
      <>
        <b>M {q.magnitude ?? "?"}</b> — {q.place}
      </>
    );
    const href = q.custom ? q.url : usgsLink(q.id);
    return href ? (
      <a href={href} target="_blank" rel="noreferrer">
        {head}
      </a>
    ) : (
      <span>{head}</span>
    );
  }

  return (
    <div className="app">
      <header className="bar">
        <h1>GeoQuake</h1>
        <div className="search">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && search()}
            placeholder={t.placeholder}
            aria-label={t.placeLabel}
          />
          <button onClick={search} disabled={loading}>
            {loading ? t.searching : t.search}
          </button>
          <button className="near" onClick={nearMe} disabled={loading} title={t.nearMeTitle}>
            {t.nearMe}
          </button>
        </div>
        <div className="radii" role="group" aria-label={t.radiusLabel}>
          {RADII.map((r) => (
            <button key={r} className={r === radius ? "active" : ""} onClick={() => changeRadius(r)} disabled={loading}>
              {r} km
            </button>
          ))}
        </div>
        <button className="menubtn" onClick={() => setMenuOpen(true)} aria-haspopup="dialog" aria-expanded={menuOpen}>
          {t.menuBtn}
        </button>
      </header>

      {error && <p className="error">{error}</p>}

      <main className="content">
        <MapContainer center={center} zoom={zoom} minZoom={2} preferCanvas className="map" ref={setMap}>
          <BoundsTracker onBounds={setBounds} />
          <Recenter lat={center[0]} lon={center[1]} zoom={zoom} focusKey={focusKey} />
          <TileLayer key={opts.base} url={BASES[opts.base].url} attribution={BASES[opts.base].attr} maxZoom={BASES[opts.base].maxZoom} />
          {point && (
            <>
              {opts.circle && <Circle center={center} radius={radius * 1000} pathOptions={{ color: "#1d6fd8", weight: 1, fillOpacity: 0.05 }} />}
              <CircleMarker center={center} radius={6} pathOptions={{ color: "#1d6fd8", fillColor: "#1d6fd8", fillOpacity: 1 }}>
                <Popup>{t.selectedPoint}</Popup>
              </CircleMarker>
            </>
          )}
          {quakes.map((q) => (
            <CircleMarker
              key={q.id}
              ref={(el) => {
                if (el) markers.current[q.id] = el;
              }}
              center={[q.latitude, q.longitude]}
              radius={markerSize(q.magnitude)}
              pathOptions={{
                color: q.id === selectedId ? "#0b2545" : "#333",
                weight: q.id === selectedId ? 3 : 1,
                fillColor: depthColor(q.depth),
                fillOpacity: 0.85,
              }}
              eventHandlers={{ click: () => setSelectedId(q.id) }}
            >
              <Popup>
                {popupTitle(q)}
                <table className="popup">
                  <tbody>
                    <tr><th>{t.time}</th><td>{fmtDate(q.time, opts.lang)}</td></tr>
                    <tr><th>{t.coords}</th><td>{fmtCoord(q.latitude, q.longitude)}</td></tr>
                    <tr><th>{t.depth}</th><td>{fmtDepth(q.depth)} km</td></tr>
                    {q.distance_km != null && <tr><th>{t.distance}</th><td>{q.distance_km} km</td></tr>}
                    {waveRow(q) && <tr><th>{t.arriveRow}</th><td>{waveRow(q)}</td></tr>}
                    {q.source && <tr><th>{t.dataSource}</th><td>{q.source}</td></tr>}
                  </tbody>
                </table>
              </Popup>
            </CircleMarker>
          ))}
        </MapContainer>

        <aside className="list">
          <h2>
            {listTitle} ({visible.length}
            {visible.length !== quakes.length ? ` / ${quakes.length}` : ""})
          </h2>
          <div className="listtools">
            <label>
              {t.sortLabel}
              <select value={effSort} onChange={(e) => setSort(e.target.value)}>
                {Object.keys(SORTS).map((k) => (
                  <option key={k} value={k} disabled={k === "dist" && !point}>{t.sorts[k]}</option>
                ))}
              </select>
            </label>
            <label className="check">
              <input type="checkbox" checked={onlyOnMap} onChange={(e) => setOnlyOnMap(e.target.checked)} />
              {t.onlyOnMap}
            </label>
          </div>
          {opts.legend && (<>
          <div className="legend" aria-label={t.legendDepthAria}>
            <b>{t.legendDepth}</b>
            {DEPTHS.map((l) => (
              <span key={l.label}>
                <i style={{ background: l.color }} /> {l.label}
              </span>
            ))}
          </div>
          <div className="legend" aria-label={t.legendSizeAria}>
            <b>{t.legendSize}</b>
            {SIZE_SAMPLES.map((m) => (
              <span key={m}>
                <i className="sz" style={{ width: 2 * markerSize(m), height: 2 * markerSize(m) }} /> M{m}
              </span>
            ))}
          </div>
          </>)}
          {direct && <p className="hint">{t.directNote}</p>}
          {!isAz && dbMeta && <p className="hint">{t.dbInfo(dbMeta.count, fmtDate(dbMeta.updated, opts.lang))}</p>}
          {truncated && <p className="hint">{t.capNote(truncated.shown, truncated.total)}</p>}
          {!point && <p className="hint">{isAz ? t.hintAz : t.hintWorld}</p>}
          {loaded && quakes.length === 0 && (
            isAz
              ? <p className="hint">{azTotal === 0 ? t.azEmpty : t.azNoResults(radius)}</p>
              : point && <p className="hint">{t.noResults(radius)}</p>
          )}
          {loaded && quakes.length > 0 && visible.length === 0 && <p className="hint">{t.noneVisible}</p>}
          <ul>
            {visible.map((q) => (
              <li key={q.id} className={q.id === selectedId ? "sel" : ""}>
                <button className="item" onClick={() => selectQuake(q)}>
                  <span className="mag">
                    <i className="dot" style={{ background: depthColor(q.depth) }} />
                    M {q.magnitude ?? "?"}
                  </span>
                  <div>
                    <div className="place">{q.place}</div>
                    <div className="meta">
                      {ago(q.time, t)} · {fmtDate(q.time, opts.lang)}
                    </div>
                    <div className="meta">
                      {t.depth}: {fmtDepth(q.depth)} km{q.distance_km != null ? ` · ${q.distance_km} km ${t.away}` : ""}
                    </div>
                  </div>
                </button>
              </li>
            ))}
          </ul>
        </aside>
      </main>
      {menuOpen && (
        <div className="overlay" onClick={() => setMenuOpen(false)}>
          <aside className="drawer" role="dialog" aria-modal="true" aria-label={t.menu} onClick={(e) => e.stopPropagation()}>
            <div className="drawerhead">
              <h2>{t.menu}</h2>
              <button onClick={() => setMenuOpen(false)} aria-label={t.close} autoFocus>✕</button>
            </div>

            <button className="calcbtn" onClick={() => { setMenuOpen(false); setCalcOpen(true); }}>
              {t.calc.open}
            </button>

            <h3>{t.source}</h3>
            <div className="seg" role="group" aria-label={t.source}>
              <button className={!isAz ? "active" : ""} onClick={() => changeOpt({ source: "world" })} disabled={loading}>
                🌍 {t.srcWorld}
              </button>
              <button className={isAz ? "active" : ""} onClick={() => changeOpt({ source: "az" })} disabled={loading}>
                🇦🇿 {t.srcAz}
              </button>
            </div>
            <p className="hintp">{isAz ? t.azNote : t.worldNote}</p>

            <h3>{t.options}</h3>
            <label className="opt">
              {t.language}
              <select value={opts.lang} onChange={(e) => changeOpt({ lang: e.target.value })}>
                <option value="az">{T.az.langName}</option>
                <option value="en">{T.en.langName}</option>
              </select>
            </label>
            <label className="opt">
              {t.period}
              <select value={opts.days} disabled={isAz} onChange={(e) => changeOpt({ days: Number(e.target.value) })}>
                {DAYS.map((d) => <option key={d} value={d}>{t.days[d]}</option>)}
              </select>
            </label>
            <label className="opt">
              {t.minMag}
              <select value={opts.minMag} disabled={isAz} onChange={(e) => changeOpt({ minMag: Number(e.target.value) })}>
                {MAGS.map((m) => <option key={m} value={m}>{m}+</option>)}
              </select>
            </label>
            <label className="opt">
              {t.mapType}
              <select value={opts.base} onChange={(e) => changeOpt({ base: e.target.value })}>
                {Object.keys(BASES).map((k) => <option key={k} value={k}>{t.bases[k]}</option>)}
              </select>
            </label>
            <label className="opt check">
              <input type="checkbox" checked={opts.circle} onChange={(e) => changeOpt({ circle: e.target.checked })} />
              {t.showCircle}
            </label>
            <label className="opt check">
              <input type="checkbox" checked={opts.legend} onChange={(e) => changeOpt({ legend: e.target.checked })} />
              {t.showLegend}
            </label>
            <button className="reset" onClick={() => changeOpt({ ...DEFAULT_OPTS, lang: opts.lang, source: opts.source })}>{t.reset}</button>

            <h3>{t.about}</h3>
            <p className="aboutp">
              {t.aboutText}
            </p>
            <ul className="aboutl">
              <li>{t.srcQuakes}: <a href="https://earthquake.usgs.gov/" target="_blank" rel="noreferrer">USGS</a></li>
              <li>{t.srcMap}: <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap</a></li>
              <li>{t.srcSearch}: Nominatim</li>
              <li><a href="https://github.com/mickael044/GeoQuake" target="_blank" rel="noreferrer">GitHub</a></li>
            </ul>

            <h3>{t.guides}</h3>
            <ul className="aboutl">
              {GUIDES.map((g) => (
                <li key={g.en[0]}>
                  <a href={`/${opts.lang}/${g[opts.lang][0]}/`}>{g[opts.lang][1]}</a>
                </li>
              ))}
            </ul>

            <h3>{t.contact}</h3>
            <p className="aboutp">{t.contactText}</p>
            <ul className="aboutl">
              <li>{t.developer}: Mikayil Hasanov</li>
              <li>
                {t.email}: <a href={`mailto:${CONTACT_EMAIL}?subject=GeoQuake`}>{CONTACT_EMAIL}</a>
              </li>
              <li>
                {t.linkedin}: <a href={LINKEDIN_URL} target="_blank" rel="noreferrer">Mikayil Hasanov</a>
              </li>
            </ul>

            <p className="aboutp" style={{ marginTop: 24, color: "#5d7183" }}>
              GeoQuake · {t.version}: v{APP_VERSION}
            </p>
          </aside>
        </div>
      )}
      {calcOpen && (
        <Calculator c={t.calc} lang={opts.lang} selected={selectedQuake} closeLabel={t.close} onClose={() => setCalcOpen(false)} />
      )}
    </div>
  );
}