# GeoQuake — Test ssenariləri (v2.2.0)

Frontend üçün ön şərt: `cd 03_Frontend && npm run dev` (backend və PostgreSQL **lazım deyil**).
Canlı sayt: https://geoquake-web.onrender.com/

## Frontend

| # | Ssenari | Addımlar | Gözlənilən nəticə |
|---|---------|----------|-------------------|
| F1 | İlk açılış | Səhifəni aç | Xəritədə dərhal dünya üzrə nöqtələr; siyahı başlığı "Dünya üzrə son zəlzələlər (M4.5+)"; **"server oyanır" yazısı yoxdur** |
| F2 | Baza məlumatı | Siyahının yuxarısına bax | "Saxlanmış baza: N zəlzələ · yenilənib …" sətri |
| F3 | Uğurlu axtarış | "Baku" → Axtar | Xəritə Bakıya keçir, radius dairəsi, siyahıda hər zəlzələ üçün "… km uzaqda" |
| F4 | Enter ilə axtarış | Ad yaz → Enter | F3 ilə eyni nəticə |
| F5 | Boş giriş | Boş Axtar | "Ərazi adı daxil edin." xətası |
| F6 | Tapılmayan ərazi | "asdfghjkl" → Axtar | "tapılmadı" mesajı |
| F7 | Radius | 10 / 25 / 50 / 100 / 250 km düymələri | Dairə və siyahı yenilənir, nəticə sayı radiusla artır |
| F8 | Mənə yaxın | "Mənə yaxın" → icazə ver | Mövqeyə görə siyahı. İcazə rədd olunsa: "Mövqe icazəsi verilmədi…" |
| F9 | Sıralama | Ən yeni / Ən güclü / Ən yaxın | Siyahı sıralanır; "Ən yaxın" ərazi seçilməyənə qədər deaktivdir |
| F10 | Yalnız xəritədə görünənlər | Seç, xəritəni yaxınlaşdır | Siyahı azalır, başlıqda "12 / 40" kimi say |
| F11 | Siyahıdan klik | Elementə bas | Xəritə həmin zəlzələyə keçir, popup açılır, element vurğulanır |
| F12 | Popup | Markerə bas | Başlıq USGS linkidir; vaxt, koordinat, dərinlik, məsafə, "P / S gəlir (≈)" |
| F13 | Marker və izah | Xəritə və legend | Ölçü magnitude-a, rəng dərinliyə görə; legend uyğundur |
| F14 | Zoom sabitliyi | Xəritəni sürüşdür və yaxınlaşdır | Xəritə ilkin yerinə **qayıtmır** |
| F15 | Menyu | ☰ Menyu → Esc / ✕ / kənara klik | Panel açılır və bağlanır |
| F16 | Seçimlər | Dövr, minimum magnitude, xəritə növü, radius dairəsi, izah | Nəticə dərhal dəyişir; səhifəni yenilədikdən sonra seçimlər qalır; "Defolt ayarlara qayıt" işləyir |
| F17 | Dil | Menyu → Dil → English | Bütün mətnlər, tarix formatı və bələdçi linkləri dəyişir; `undefined`/`NaN` yoxdur |
| F18 | Məlumat mənbəyi | Menyu → Yalnız Azərbaycan | Xəritə Azərbaycana keçir; fayl boşdursa "məlumat bazası hələ boşdur"; dövr və magnitude seçimləri deaktivdir |
| F19 | Azərbaycan məlumatı | `azerbaijan.json`-a düzgün sətir əlavə et, deploy et | Sətir xəritədə və siyahıda görünür; səhv sətirlər (magnitude/koordinat yoxdur) ignor olunur |
| F20 | Kalkulyator — gəlmə vaxtı | Menyu → Kalkulyator; 100 km, dərinlik 10 | Məsafə 100,5 km, P ≈ 16,7 s, S ≈ 28,7 s |
| F21 | Kalkulyator — digər tablar | S–P 12 s; 60 km / 10 s; 23 mm və 24 s | 100,8 km; 6 km/s "P dalğasına yaxındır"; ML ≈ 5,29 |
| F22 | Kalkulyator — seçilmiş zəlzələ | Zəlzələ seç → "Seçilmiş zəlzələni götür" | Məsafə və dərinlik dolur |
| F23 | Kalkulyator — pəncərə | Başlıqdan sürüşdür; ox düymələri; Esc | Pəncərə hərəkət edir, ekrandan çıxmır, xəritə ilə işləməyə mane olmur |
| F24 | Xəta halı | Vs ≥ Vp (xüsusi model) | "Vs, Vp-dən kiçik olmalıdır." xətası |
| F25 | Bələdçilər | Menyu → Bələdçilər | 5 link seçilmiş dildə; hər biri açılır |
| F26 | Versiya | Menyunun altı | "GeoQuake · Versiya: v2.2.0" (`APP_VERSION` ilə eyni) |
| F27 | Mobil | Pəncərəni <800 px et | Xəritə və siyahı alt-alta düzülür, menyu və kalkulyator ekrana sığır |
| F28 | Ehtiyat yol | `public/data/quakes/manifest.json`-u müvəqqəti sil (lokalda) | Sayt işləyir, siyahıda "birbaşa USGS-dən yükləndi" qeydi |

## Məlumat bazası (tools)

| # | Ssenari | Addımlar | Gözlənilən nəticə |
|---|---------|----------|-------------------|
| D1 | Yeniləyici testləri | `python -m unittest tools/test_update_quakes.py -v` | OK (yeni, dəyişmiş, silinmiş hadisələr və tarixçənin qorunması) |
| D2 | İlk işə salma | GitHub → Actions → Update earthquake data → Run workflow | Yaşıl ✓; `public/data/quakes/` və bələdçi səhifələr commit olunur |
| D3 | Yeni zəlzələ | Ertəsi gün `manifest.json`-da `count`-a bax | `count` artır (yeni zəlzələlər əlavə olunub) |
| D4 | Dəyişiklik yoxdur | Workflow-u təkrar işlət | Dəyişməyən aylıq fayllar yenidən yazılmır |

## SEO

| # | Ssenari | Addımlar | Gözlənilən nəticə |
|---|---------|----------|-------------------|
| S1 | Generator testləri | `python -m unittest tools/test_build_seo_pages.py -v` | OK |
| S2 | Səhifələr | `/en/what-causes-earthquakes/`, `/az/baki-yaxinligindaki-son-zelzeleler/` və s. | Bələdçi səhifə açılır (xəritə yox); bir `h1`, başlıq və təsvir var |
| S3 | Sitemap və robots | `/sitemap.xml`, `/robots.txt` | 11 URL; robots-da `Sitemap:` sətri |
| S4 | Dil keçidi | Səhifədəki "English / Azərbaycanca" linki | Qarşılıq gələn səhifəyə aparır |
| S5 | Search Console | Sitemaps → `sitemap.xml` göndər | Status "Success" |
| S6 | Kalkulyator testləri | `cd 03_Frontend && node --test src/seismo.test.js` | 8 test keçir |

## API (istəyə bağlı backend)

Ön şərt: PostgreSQL işləyir, `uvicorn app.main:app --reload` (`localhost:8000`).

| # | Ssenari | Addımlar | Gözlənilən nəticə |
|---|---------|----------|-------------------|
| A1 | Nearby uğurlu | `GET /earthquakes/nearby?lat=40.41&lon=49.87&radius_km=300` | 200, siyahı; hər elementdə id, magnitude, depth, latitude, longitude, place, time, distance_km |
| A2 | Məsafə filtri | A1 nəticəsinə bax | Bütün `distance_km` ≤ 300; siyahı time üzrə yeni → köhnə |
| A3 | Bazaya yazılma | A1-dən sonra `GET /earthquakes` | A1-dəki zəlzələlər siyahıdadır |
| A4 | Təkrar sorğu | A1-i iki dəfə göndər | Dublikat yazı yaranmır |
| A5 | Limit | `GET /earthquakes?limit=5` | ≤ 5 element |
| A6 | Yanlış lat | `GET /earthquakes/nearby?lat=999&lon=49` | 422 |
| A7 | lat/lon yoxdur | `GET /earthquakes/nearby` | 422 |
| A8 | Boş nəticə | `lat=-60&lon=-120&radius_km=50&min_magnitude=7` | 200, `[]` |
| A9 | USGS əlçatmaz | İnternetsiz nearby sorğusu | 502 |
| A10 | Sağlamlıq | `GET /health` | 200, `{"status":"ok"}` |