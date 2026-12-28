# 🌍 GeoQuake

![version](https://img.shields.io/badge/versiya-2.2.0-1d6fd8)

[English](README.md) · **Azərbaycanca**

**GeoQuake** — dünyanın istənilən yerinin ətrafındakı son zəlzələləri göstərən full-stack veb tətbiqdir. zəlzələləri USGS Earthquake API-dən **hər gün avtomatik yenilənən öz məlumat bazasına** yığır, seçdiyiniz nöqtədən məsafəyə görə (birbaşa brauzerdə) süzür və interaktiv xəritədə, həmçinin sıralana bilən siyahıda göstərir. Məlumat statik fayllar kimi verildiyi üçün axtarış ani olur. Açılışda dünya üzrə son güclü zəlzələləri göstərir, ayrıca **yalnız Azərbaycan məlumat bazası** rejimi də var.

🔗 **Canlı demo:** https://geoquake-web.onrender.com/ · 📘 **API sənədləşməsi (Swagger):** https://geoquake.onrender.com/docs

> ⚡ **Gözləmə yoxdur:** məlumat bazası saytın yanında statik fayllar kimi durur və brauzerdə axtarılır, ona görə sayt heç vaxt yatan serveri gözləmir. Son 7 gün USGS-dən canlı əlavə olunur, yəni məlumat həmişə təzədir.

İnterfeys **Azərbaycanca** və **English** dillərindədir (☰ Menyu → Seçimlər → Dil).

## ✨ Funksiyalar

- 🌍 **Açılışda dünya görünüşü:** dünya üzrə son M4.5+ zəlzələlər dərhal göstərilir
- 🗄 **Hər gün yenilənən öz məlumat bazası** (GitHub Actions): yeni zəlzələlər əlavə olunur, dəqiqləşdirilmiş və ya silinmişlər düzəldilir
- 🔎 İstənilən ərazini axtarmaq (OpenStreetMap Nominatim) və ya **📍 Mənə yaxın**
- 📏 Radius seçimi: 10 / 25 / 50 / 100 / 250 km, xəritədə dairə kimi göstərilir
- 🗺 İnteraktiv xəritə (Leaflet): **marker ölçüsü = magnitude, marker rəngi = dərinlik** (tünd = dərin)
- 📋 Zəlzələ siyahısı: sıralama (ən yeni / ən güclü / ən yaxın), "yalnız xəritədə görünənlər" süzgəci, kliklə xəritədə fokus
- ℹ️ Popup: vaxt, koordinat, dərinlik, məsafə və rəsmi USGS səhifəsinə link
- 🇦🇿 **Məlumat mənbəyi düyməsi** (☰ Menyu → Məlumat): *Dünya (USGS)* və ya *Yalnız Azərbaycan* (öz məlumat bazamız, aşağıya bax)
- ☰ Menyu seçimləri: zaman dövrü (24 saat – 1 il), minimum magnitude, xəritə növü (küçə / relyef / peyk), radius dairəsi və izah göstəricisi — brauzerdə saxlanılır
- 🧮 **Seysmik dalğa kalkulyatoru** (☰ Menyu → Kalkulyator): P / S dalğalarının gəlmə vaxtı, S–P fərqindən məsafə, dalğa sürəti, yerli magnitude və enerji; popup-da P və S dalğalarının seçdiyiniz nöqtəyə nə vaxt çatacağı da göstərilir
- 📚 İngilis və Azərbaycan dillərində **bələdçi səhifələr** (Bakı, Azərbaycan və Qafqazda zəlzələ fəaliyyəti; magnitude; zəlzələlər niyə baş verir), axtarış sistemləri və oxucular üçün statik səhifələr kimi qurulub
- 🌐 Azərbaycanca / English interfeys
- 🔢 Menyuda versiya nömrəsi, [dəyişikliklər tarixçəsi](03_Frontend/src/CHANGELOG.md)
- ⚡ Dünyanın istənilən yeri üçün ani axtarış, oyatmalı server yoxdur (baza əlçatmazdırsa USGS-ə keçir)

## 🏛 Arxitektura

```
GitHub Actions (hər gün) ──► tools/update_quakes.py ──► USGS Earthquake API
                                   │  yeniləri əlavə edir, dəqiqləşdirilmiş / silinmişləri düzəldir
                                   ▼
           03_Frontend/public/data/quakes/   (aylıq JSON fayllar + manifest.json)
                                   │  saytla birlikdə yayımlanır (Render Static Site)
                                   ▼
İstifadəçi ─► Frontend (React + Leaflet) ──── son 7 gün, canlı ────► USGS xülasə siyahısı
                 │  məlumat bazasında brauzerdə axtarır (ani)
                 └─ Azərbaycan məlumatı: public/data/azerbaijan.json

FastAPI + PostgreSQL (Neon): istəyə bağlı REST API, gələcək funksiyalar üçün saxlanılır
```

- **Saxlanmış baza:** magnitude-u 2.5+ olan hər zəlzələ `[id, vaxt, enlik, uzunluq, dərinlik, magnitude, yer]` sıxılmış sətri kimi, ayda bir fayla yazılır; fayllar `manifest.json`-da təsvir olunur.
- **Gündəlik yeniləmə:** GitHub Actions workflow-u yalnız yeni olanı (üstəlik 7 günlük üst-üstə düşmə ilə, dəqiqləşdirilmiş və ya silinmiş hadisələr düzəlsin deyə) endirir, hadisə id-sinə görə birləşdirir və nəticəni commit edir. Render saytı özü yenidən yayımlayır.
- **Canlı boşluq:** tətbiq USGS-in "son 7 gün" siyahısını da yükləyib birləşdirir, ona görə bu səhər baş vermiş zəlzələ də görünür.
- **Axtarış:** ərazi adı koordinata çevrilir (Nominatim), sonra radiusdakı hadisələr brauzerdə haversine düsturu ilə seçilir. Öz serverimizə sorğu lazım deyil.
- **Ehtiyat yol:** baza əlçatmazdırsa (məsələn, ilk yeniləmə hələ işləməyibsə), tətbiq USGS-ə birbaşa müraciət edir və bildiriş göstərir.
- **Yalnız Azərbaycan:** özünüzün redaktə etdiyi statik JSON faylından oxunur.

## 🧰 Texnologiyalar

| Qat | Texnologiya |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy, Pydantic, httpx, Uvicorn |
| Database | PostgreSQL (bulud üçün [Neon](https://neon.tech)), `psycopg[binary]` |
| Frontend | React 18, Vite, react-leaflet / Leaflet, Axios |
| Məlumat | [USGS Earthquake Catalog API](https://earthquake.usgs.gov/fdsnws/event/1/) |
| Məlumat boru xətti | Python 3 (yalnız standart kitabxana), GitHub Actions |
| Xəritə və axtarış | OpenStreetMap, OpenTopoMap, Esri, Nominatim |
| Hosting | Render (frontend + backend), Neon (baza) |

## 🧮 Seysmik dalğa kalkulyatoru

☰ Menyu → **Kalkulyator** ilə açılır. Bu, sadələşdirilmiş tədris alətidir: fokusdan düz xətt boyunca sabit dalğa sürəti.

| Tab | Nəyi hesablayır | Düstur |
|---|---|---|
| Gəlmə vaxtı | P və S dalğalarının nə vaxt gəldiyini və aralarındakı gözləməni | r = √(episentr² + dərinlik²); t = r / V |
| Məsafə (S–P) | S–P fərqindən fokusa qədər məsafəni | r = Δt · Vp·Vs / (Vp − Vs) (Vp 6.0, Vs 3.5 üçün S–P-nin hər saniyəsi ≈ 8.4 km) |
| Sürət | Məsafə və gəlmə vaxtından orta sürəti (km/s, m/s, km/saat) və P və ya S dalğasına bənzəməsini | v = r / t |
| Magnitude / enerji | Amplituda və S–P fərqindən yerli magnitude, sonra enerji və TNT ekvivalenti | ML = log₁₀ A + 3·log₁₀(8Δt) − 2.92 (A: Wood–Anderson seysmometrində mm, Δt: saniyə); log₁₀ E = 1.5·M + 4.8 (joul) |

Kalkulyator üzən pəncərədir: başlığından tutub sürüşdürün (və ya ox düymələrindən istifadə edin) və açıq qalarkən xəritədə zəlzələlərə klik etməyə davam edin.

Yer modelləri: qabıq (Vp 6.0 / Vs 3.5 km/s), orta qabıq (6.5 / 3.75), üst mantiya (8.1 / 4.5) və ya öz qiymətləriniz. **Seçilmiş zəlzələni götür** düyməsi məsafəni və dərinliyi siyahıdan seçdiyiniz zəlzələdən doldurur.

**Məhdudiyyətlər:** real sürətlər layların tərkibindən asılıdır, təxminən 300 km-dən sonra dalğalar mantiyadan keçir və sabit sürət modeli qeyri-dəqiq olur (tətbiq xəbərdarlıq edir). Magnitude düsturu Richter nomoqramının təqribi formasıdır, Cənubi Kaliforniya üçün kalibrə olunub, buna görə xətası ±0.3 və daha çox ola bilər və yalnız yaxın hadisələrə (təxminən 600 km-dən az) uyğundur. Yalnız təhsil məqsədlidir.

Düsturlar `03_Frontend/src/seismo.js` faylındadır və unit testlərlə yoxlanılır: `cd 03_Frontend && node --test src/seismo.test.js`.

---

## 🗄 Zəlzələ məlumat bazası

| | |
|---|---|
| Tərkib | Dünya üzrə magnitude-u **2.5+** olan zəlzələlər ("earthquake" növü) |
| Yer | `03_Frontend/public/data/quakes/` — ayda bir fayl (`2026-12.json`) və `manifest.json` |
| Sətir formatı | `[id, vaxt (unix saniyə), enlik, uzunluq, dərinlik km, magnitude, yer]`, hər sətir ayrı xəttdə (git fərqləri kiçik olur) |
| Yeniləmə | Hər gün 03:17 UTC-də `.github/workflows/update-quakes.yml` → `tools/update_quakes.py` |
| Tarixçə | İlk işə salma son 365 günü endirir; sonra baza hər gün böyüyür |

**İlk işə salma (bir dəfə):** GitHub-da **Actions** → **Update earthquake data** → **Run workflow**. O, tarixçəni endirir, faylları commit edir, Render onları yayımlayır. Bundan sonra gündəlik cədvəl işləyir.

**Özünüz işlətmək (istəyə bağlı):**

```bash
python tools/update_quakes.py --days 365            # ilk işə salma / adi yeniləmə
python tools/update_quakes.py --rebuild --days 730  # daha uzun tarixçə ilə yenidən başla
python -m unittest tools/test_update_quakes.py -v   # oflayn testlər (internet lazım deyil)
```

Ayarlar (minimum magnitude, üst-üstə düşmə, hissə ölçüsü) `tools/update_quakes.py` faylının yuxarısındakı sabitlərdədir.

---

## 🔎 Bələdçi səhifələr və SEO

`03_Frontend/public/en/` və `03_Frontend/public/az/` qovluqlarında 10 statik HTML səhifə var (5 mövzu × 2 dil). Bunlar sadə HTML-dir, ona görə axtarış sistemləri və oxucular JavaScript işlətmədən bütün mətni görür.

| Səhifə | Növ |
|---|---|
| Bakı yaxınlığında son zəlzələlər | canlı: Bakıdan 250 km radiusda son hadisələr, aylıq say, seysmik quruluş |
| Azərbaycanda zəlzələ fəaliyyəti | canlı: statistika, son 12 ayın ən güclü hadisələri, tektonika |
| Qafqazda seysmik fəaliyyət | canlı: dərinlik sinifləri, ən güclü hadisələr, görkəmli tarixi zəlzələlər |
| Zəlzələ magnitudunu anlamaq | təhsil: Rixter və moment magnitude, enerji, tipik təsirlər |
| Zəlzələlər niyə baş verir? | təhsil: plitələr, qırılmalar, dərinlik, P və S dalğaları, proqnoz |

- **Əllə yox, avtomatik yaranır:** `tools/build_seo_pages.py` bütün səhifələri, `sitemap.xml` və `robots.txt` faylını saxlanmış bazadan yenidən qurur. Gündəlik GitHub Actions workflow-u onu məlumat yeniləməsindən dərhal sonra işlədir. Mətni dəyişmək üçün HTML faylını yox, skripti redaktə edin.
- **Markalama:** unikal başlıq və təsvir, `canonical`, `hreflang` (en/az), Open Graph, JSON-LD (naviqasiya zolağı və məqalə), hər səhifədə bir `h1`, bələdçilər və tətbiq arasında daxili linklər (☰ Menyu → Bələdçilər).
- **Sayt ünvanı:** səhifələr `SITE_URL` istifadə edir (defolt `https://geoquake-web.onrender.com`). Öz domeninizə keçsəniz, onu `.github/workflows/update-quakes.yml` faylında, `03_Frontend/index.html`-dəki `canonical` / `og:url` / JSON-LD-də dəyişin və `SITE_URL=https://sizin-domen python tools/build_seo_pages.py` ilə yenidən qurun.
- **Google Search Console:** saytı təsdiqləyin, sonra *Sitemaps* bölməsində `sitemap.xml` göndərin. İndekslənmə günlər-həftələr çəkir.
- **Testlər:** `python -m unittest tools/test_build_seo_pages.py -v` (HTML quruluşu, linklər, sitemap, ekranlaşdırma).

---

## 🇦🇿 Azərbaycan məlumat bazası

☰ Menyu → **Məlumat → Yalnız Azərbaycan** USGS məlumatı əvəzinə Azərbaycan üçün öz zəlzələ qeydlərinizi göstərir. Qeydlər [`03_Frontend/public/data/azerbaijan.json`](03_Frontend/public/data/azerbaijan.json) faylındadır, bu sadə JSON siyahısıdır. Məlumat əlavə etmək üçün faylı GitHub-da redaktə edib commit etmək kifayətdir; Render saytı özü yeniləyir, kodu dəyişmək lazım deyil.

Hər qeyddə məcburi sahələr: `magnitude`, `latitude`, `longitude`. İstəyə bağlı: `id`, `depth`, `time` (ISO 8601), `place`, `source`, `url`. Tam format [`public/data/README.md`](03_Frontend/public/data/README.md) faylındadır. Bu rejimdə zaman və minimum magnitude süzgəcləri tətbiq olunmur, yəni bütün qeydlər göstərilir; ərazi seçəndə radius yenə işləyir.

---

## 📡 API (istəyə bağlı)

Saytın bu REST API-yə artıq ehtiyacı yoxdur; gələcək funksiyalar (statistika, risk sinfi, istifadəçi hesabları) üçün saxlanılır.

İnteraktiv sənədləşmə: `/docs` (Swagger UI).

| Endpoint | Təsvir |
|---|---|
| `GET /health` | Yüngül yoxlama (bazaya müraciət etmir) |
| `GET /earthquakes?limit=100` | Saxlanmış zəlzələlər, yenidən köhnəyə (`limit` 1–1000) |
| `GET /earthquakes/nearby` | Nöqtə ətrafındakı zəlzələlər, `distance_km` ilə |

`/earthquakes/nearby` parametrləri:

| Parametr | Defolt | Məhdudiyyət |
|---|---|---|
| `lat` | məcburi | −90 … 90 |
| `lon` | məcburi | −180 … 180 |
| `radius_km` | 300 | > 0 … 2000 |
| `days` | 365 | 1 … 3650 |
| `min_magnitude` | 2.5 | 0 … 10 |

```bash
curl "https://geoquake.onrender.com/earthquakes/nearby?lat=40.41&lon=49.87&radius_km=100&days=30"
```
Yanlış giriş `422`, USGS əlçatmazdırsa `502`, baza əlçatmazdırsa `503` qaytarır.

## 📁 Layihə strukturu

```
GeoQuake/
├── 00_Requirements/      # tələblər və analiz
├── 02_Backend/           # FastAPI backend (app/, requirements.txt, .env.example)
├── 03_Frontend/          # React + Vite frontend (src/App.jsx, Calculator.jsx, seismo.js, App.css, CHANGELOG.md,
│                         #   public/data/quakes/ — gündəlik yenilənən baza,
│                         #   public/data/azerbaijan.json — Azərbaycan məlumatı)
├── tools/                # update_quakes.py (məlumat yeniləyicisi), build_seo_pages.py (bələdçi səhifələr) + oflayn testlər
├── .github/workflows/    # update-quakes.yml (gündəlik məlumat yeniləməsi)
├── 04_QA/                # test ssenariləri
└── README.md
```

## 🚀 Lokal işə salma

**Tələblər:** Node.js 18+, Python 3.10+, Git. PostgreSQL yalnız istəyə bağlı backend üçün lazımdır.

```bash
git clone https://github.com/mickael044/GeoQuake.git
cd GeoQuake
```

**1. Baza (yalnız istəyə bağlı backend üçün)** — PostgreSQL-də baza yaradın (məsələn, `geoquake`). Cədvəllər backend başlayanda avtomatik yaranır.

**2. Backend (istəyə bağlı)**

```bash
cd 02_Backend
cp .env.example .env          # sonra DATABASE_URL-i öz bazanıza görə dəyişin
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```
Backend: http://127.0.0.1:8000 · Sənədlər: http://127.0.0.1:8000/docs

**3. Frontend** (yeni terminalda)

```bash
cd 03_Frontend
npm install
npm run dev
```
Vite-in yazdığı ünvanı açın (adətən http://localhost:5173). Frontend-in backend-ə ehtiyacı yoxdur: saxlanmış baza yoxdursa, USGS-ə birbaşa müraciət edir (API açarı lazım deyil). Bazanı lokalda yaratmaq üçün əvvəlcə `python tools/update_quakes.py --days 30` işlədin.

> `.env` faylını heç vaxt GitHub-a yükləməyin. O, `.gitignore`-dadır.

## ☁️ Deploy

| Hissə | Harada | Qeyd |
|---|---|---|
| Frontend + məlumat bazası | Render Static Site | Hər push-da, o cümlədən GitHub Actions-ın gündəlik məlumat commit-ində avtomatik yenilənir |
| Məlumat yeniləyicisi | GitHub Actions | `.github/workflows/update-quakes.yml` (sirr/token tələb etmir) |
| Backend (istəyə bağlı) | Render Web Service | `DATABASE_URL` mühit dəyişənini (Neon bağlantısı) təyin edin |
| Baza (istəyə bağlı) | Neon PostgreSQL | Bağlantı sətrini yalnız Render-in mühit dəyişənlərində saxlayın |

## 🧪 Test

API və interfeys üçün əl ilə test ssenariləri [`04_QA/test_scenarios.md`](04_QA/test_scenarios.md) faylındadır. Məlumat yeniləyicisinin oflayn unit testləri var: `python -m unittest tools/test_update_quakes.py -v`. Bələdçi səhifə generatorunun da oflayn testləri var: `python -m unittest tools/test_build_seo_pages.py -v`. Seysmik düsturların da unit testləri var: `cd 03_Frontend && node --test src/seismo.test.js`.

## 🔒 Məxfilik

Sayt anonim və cookie-siz ziyarət statistikası üçün [GoatCounter](https://www.goatcounter.com/) istifadə edir. Şəxsi məlumat toplanmır. Menyu seçimləriniz yalnız öz brauzerinizdə (`localStorage`) saxlanılır. İstənilən veb xəritədə olduğu kimi, brauzeriniz USGS API-yə, Nominatim-ə və xəritə serverlərinə birbaşa müraciət edir, ona görə bu xidmətlər IP ünvanınızı görür.

## 🗺 Yol xəritəsi

- Statistika səhifəsi (magnitude və dərinlik qrafikləri, zamana görə say)
- Tarixi məlumatlara əsaslanan seysmik **risk sinfi** (LOW / MEDIUM / HIGH) — statistik qiymətləndirmə, *proqnoz deyil*
- İstifadəçi hesabları və saxlanmış yerlər
- Güclü zəlzələlər üçün ShakeMap şəkilləri və tarixi zəlzələlər qalereyası
- Tarixi baza (2000-ci ildən M4.5+) tələb olunanda yüklənsin
- Uzaq zəlzələlər üçün kalkulyatorda gəlmə vaxtı cədvəlləri (məsələn, IASP91)
- Öz domeni və linkləri paylaşanda görünən Open Graph şəkli
- Backend-in statistika və risk sinfi üçün istifadəsi
- Azərbaycan məlumat bazasının verilənlər bazasına köçürülməsi və yükləmə səhifəsi
- Docker (`docker-compose up --build`) və avtomatik testlər

## ⚠️ Qeyd

GeoQuake **zəlzələni proqnozlaşdırmır**. Yalnız USGS-in qeydə aldığı keçmiş hadisələri göstərir və rəsmi təhlükəsizlik tövsiyəsini əvəz etməməlidir.

## 👤 Müəllif

**Mikayil Hasanov** — AI & Machine Learning Engineer, Geofizika mühəndisliyi tələbəsi
[LinkedIn](https://www.linkedin.com/in/mikayil-hasanov-23b1b1385/) · [GitHub](https://github.com/mickael044)

## 📄 Mənbələr

Zəlzələ məlumatı: [USGS](https://earthquake.usgs.gov/) · Xəritə: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, © OpenTopoMap, Esri · Axtarış: Nominatim