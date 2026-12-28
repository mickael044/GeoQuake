#!/usr/bin/env python3
"""Generate static, crawlable guide pages (English + Azerbaijani) for search engines.

Reads the stored earthquake dataset (03_Frontend/public/data/quakes/) and writes
  03_Frontend/public/{en,az}/<slug>/index.html   - 5 topics x 2 languages
  03_Frontend/public/sitemap.xml
  03_Frontend/public/robots.txt

Three pages are "live" (statistics rebuilt from the dataset every day), two are educational.
Uses only the Python standard library.

  python tools/build_seo_pages.py                       # uses SITE_URL or the default below
  SITE_URL=https://geoquake.com python tools/build_seo_pages.py
"""
import argparse
import html
import json
import os
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from math import asin, cos, radians, sin, sqrt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from update_quakes import load_existing  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLIC = os.path.join(ROOT, "03_Frontend", "public")
SITE_URL = os.environ.get("SITE_URL", "https://geoquake-web.onrender.com").rstrip("/")
EDU_LASTMOD = "2026-12-24"  # change when the text of the two educational pages changes
AUTHOR = "Mikayil Hasanov"
GOATCOUNTER = "https://geoquake.goatcounter.com/count"
LANGS = ("en", "az")

BAKU, BAKU_RADIUS = (40.4093, 49.8671), 250
AZ_BOX = (38.0, 42.0, 44.5, 51.5)        # lat min, lat max, lon min, lon max
CAUCASUS_BOX = (39.0, 44.5, 39.0, 50.5)

ORDER = ["baku", "azerbaijan", "caucasus", "magnitude", "causes"]
LIVE = {"baku", "azerbaijan", "caucasus"}
SLUGS = {
    "baku": {"en": "recent-earthquakes-near-baku", "az": "baki-yaxinligindaki-son-zelzeleler"},
    "azerbaijan": {"en": "earthquake-activity-azerbaijan", "az": "azerbaycanda-zelzele-fealiyyeti"},
    "caucasus": {"en": "seismic-activity-caucasus", "az": "qafqazda-seysmik-fealiyyet"},
    "magnitude": {"en": "understanding-earthquake-magnitude", "az": "zelzele-magnitudunu-anlamaq"},
    "causes": {"en": "what-causes-earthquakes", "az": "zelzeleler-niye-bas-verir"},
}
META = {  # title (<= ~60 chars), meta description, h1
    "baku": {
        "en": ("Recent Earthquakes Near Baku — Live Data | GeoQuake",
               "Latest earthquakes within 250 km of Baku, Azerbaijan: magnitude, depth, distance and time. Rebuilt daily from USGS data.",
               "Recent Earthquakes Near Baku"),
        "az": ("Bakı yaxınlığında son zəlzələlər — canlı məlumat | GeoQuake",
               "Bakıdan 250 km radiusda son zəlzələlər: magnitude, dərinlik, məsafə və vaxt. USGS məlumatları əsasında hər gün yenilənir.",
               "Bakı yaxınlığında son zəlzələlər"),
    },
    "azerbaijan": {
        "en": ("Earthquake Activity in Azerbaijan — Latest Data | GeoQuake",
               "Earthquake statistics for Azerbaijan and the Caspian: events per month, strongest earthquakes and the tectonic setting. Updated daily.",
               "Earthquake Activity in Azerbaijan"),
        "az": ("Azərbaycanda zəlzələ fəaliyyəti — son məlumatlar | GeoQuake",
               "Azərbaycan və Xəzər üçün zəlzələ statistikası: aylıq say, ən güclü zəlzələlər və tektonik quruluş. Hər gün yenilənir.",
               "Azərbaycanda zəlzələ fəaliyyəti"),
    },
    "caucasus": {
        "en": ("Seismic Activity in the Caucasus — Data & Tectonics | GeoQuake",
               "Seismic activity in the Caucasus: recent earthquakes, depth distribution, notable historical events and why the region shakes.",
               "Seismic Activity in the Caucasus"),
        "az": ("Qafqazda seysmik fəaliyyət — məlumat və tektonika | GeoQuake",
               "Qafqazda seysmik fəaliyyət: son zəlzələlər, dərinlik paylanması, görkəmli tarixi hadisələr və regionun niyə sarsıldığı.",
               "Qafqazda seysmik fəaliyyət"),
    },
    "magnitude": {
        "en": ("Understanding Earthquake Magnitude: Richter, Mw & Energy | GeoQuake",
               "What earthquake magnitude means: the Richter and moment magnitude scales, energy per magnitude, typical effects and how often they occur.",
               "Understanding Earthquake Magnitude"),
        "az": ("Zəlzələ magnitudunu anlamaq: Rixter, Mw və enerji | GeoQuake",
               "Zəlzələ magnitudu nə deməkdir: Rixter və moment magnitude şkalaları, enerji, tipik təsirlər və tezlik.",
               "Zəlzələ magnitudunu anlamaq"),
    },
    "causes": {
        "en": ("What Causes Earthquakes? Plates, Faults & Waves | GeoQuake",
               "What causes earthquakes: tectonic plates, faults, elastic rebound, earthquake depth, P and S waves, and why earthquakes cannot be predicted.",
               "What Causes Earthquakes?"),
        "az": ("Zəlzələlər niyə baş verir? Plitələr, qırılmalar və dalğalar | GeoQuake",
               "Zəlzələlər niyə baş verir: tektonik plitələr, qırılmalar, elastik sıçrayış, dərinlik, P və S dalğaları və niyə proqnozlaşdırılmır.",
               "Zəlzələlər niyə baş verir?"),
    },
}

L = {
    "en": dict(
        map="Live map", guides="Guides", open_map="Open the interactive GeoQuake map →", other="Azərbaycanca",
        updated="Dataset updated", date="Date (UTC)", mag="Magnitude", depth="Depth (km)", dist="Distance (km)",
        place="Location", month="Month", total="Total", b1="M2.5–3.4", b2="M3.5–4.4", b3="M4.5+", count="Earthquakes",
        shallow="Shallow (0–70 km)", inter="Intermediate (70–300 km)", deep="Deep (300+ km)", cls="Depth class",
        source="Data source: USGS Earthquake Catalog (magnitude 2.5 and above), stored by GeoQuake and updated every day.",
        disclaimer="GeoQuake shows past earthquakes. It does not predict earthquakes and is not an emergency or early-warning service. In an emergency, follow the instructions of the official authorities.",
        related="Related guides", none="No earthquakes found.", by="By", home="GeoQuake",
        s30="Last 30 days", s365="Last 12 months", sm4="M4.0+ in 12 months", sm5="M5.0+ in 12 months", strongest="Strongest in 12 months",
        footer="Guides", energy="Energy (joules)", tnt="TNT equivalent", effects="Typical effects", year="Per year (approx.)",
    ),
    "az": dict(
        map="Canlı xəritə", guides="Bələdçilər", open_map="İnteraktiv GeoQuake xəritəsini aç →", other="English",
        updated="Məlumat yenilənib", date="Tarix (UTC)", mag="Magnitude", depth="Dərinlik (km)", dist="Məsafə (km)",
        place="Yer", month="Ay", total="Cəmi", b1="M2,5–3,4", b2="M3,5–4,4", b3="M4,5+", count="Zəlzələlər",
        shallow="Dayaz (0–70 km)", inter="Orta (70–300 km)", deep="Dərin (300+ km)", cls="Dərinlik sinfi",
        source="Məlumat mənbəyi: USGS Earthquake Catalog (magnitude 2,5 və yuxarı), GeoQuake tərəfindən saxlanılır və hər gün yenilənir.",
        disclaimer="GeoQuake keçmiş zəlzələləri göstərir. Zəlzələləri proqnozlaşdırmır, fövqəladə hal və ya erkən xəbərdarlıq xidməti deyil. Fövqəladə halda rəsmi orqanların göstərişlərinə əməl edin.",
        related="Əlaqəli bələdçilər", none="Zəlzələ tapılmadı.", by="Müəllif", home="GeoQuake",
        s30="Son 30 gün", s365="Son 12 ay", sm4="12 ayda M4,0+", sm5="12 ayda M5,0+", strongest="12 ayda ən güclü",
        footer="Bələdçilər", energy="Enerji (joul)", tnt="TNT ekvivalenti", effects="Tipik təsirlər", year="İldə (təxminən)",
    ),
}

CSS = """
:root{--navy:#0b2545;--blue:#1d6fd8;--bg:#f4f7fb;--ink:#1c1b1f;--mut:#5d7183;--line:#d9e1ec}
*{box-sizing:border-box}body{margin:0;font:16px/1.6 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:var(--ink);background:#fff}
a{color:var(--blue)}header.site{background:var(--navy);color:#fff}header.site .in{max-width:900px;margin:0 auto;padding:12px 16px;display:flex;flex-wrap:wrap;gap:8px 18px;align-items:center}
header.site a{color:#fff;text-decoration:none}header.site .brand{font-weight:700;font-size:20px}header.site nav{display:flex;gap:6px 16px;flex-wrap:wrap;margin-left:auto;font-size:14px}
main{max-width:900px;margin:0 auto;padding:20px 16px 40px}h1{font-size:30px;line-height:1.2;margin:8px 0 12px;color:var(--navy)}h2{font-size:22px;margin:32px 0 8px;color:var(--navy)}
.lead{font-size:18px;color:#33414f}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:20px 0}
.card{background:var(--bg);border:1px solid var(--line);border-radius:10px;padding:12px 14px}.card b{display:block;font-size:26px;color:var(--navy)}.card span{font-size:13px;color:var(--mut)}
.tw{overflow-x:auto;margin:10px 0}table{border-collapse:collapse;width:100%;font-size:14px}th,td{border-bottom:1px solid var(--line);padding:7px 8px;text-align:left;vertical-align:top}th{background:var(--bg);white-space:nowrap}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}.cta{display:inline-block;margin:14px 0;padding:11px 18px;background:var(--blue);color:#fff;border-radius:8px;text-decoration:none;font-weight:600}
.note{font-size:13px;color:var(--mut)}footer.site{background:var(--bg);border-top:1px solid var(--line);font-size:14px}footer.site .in{max-width:900px;margin:0 auto;padding:18px 16px}footer.site ul{padding-left:18px;margin:6px 0}
@media(max-width:560px){h1{font-size:25px}header.site nav{margin-left:0}}
"""


# ----------------------------------------------------------------------------- data helpers
def haversine(lat1, lon1, lat2, lon2):
    p1, p2 = radians(lat1), radians(lat2)
    a = sin((p2 - p1) / 2) ** 2 + cos(p1) * cos(p2) * sin(radians(lon2 - lon1) / 2) ** 2
    return 6371.0088 * 2 * asin(sqrt(a))


def to_events(rows):
    return [{"id": r[0], "t": r[1], "lat": r[2], "lon": r[3], "depth": r[4], "mag": r[5], "place": r[6]} for r in rows]


def in_box(e, box):
    return box[0] <= e["lat"] <= box[1] and box[2] <= e["lon"] <= box[3]


def is_azerbaijan(e):
    """Inside the Azerbaijan box AND the USGS location name points to Azerbaijan or the Caspian Sea."""
    p = e["place"] or ""
    return in_box(e, AZ_BOX) and (p.endswith("Azerbaijan") or "Caspian" in p)


def month_key(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m")


def last_months(now, n=12):
    y, m, out = now.year, now.month, []
    for _ in range(n):
        out.append(f"{y}-{m:02d}")
        m -= 1
        if m == 0:
            m, y = 12, y - 1
    return out[::-1]


def since(events, now, days):
    cut = (now - timedelta(days=days)).timestamp()
    return [e for e in events if e["t"] >= cut]


def esc(x):
    return html.escape(str(x), quote=True)


def num(x, d, lang):
    s = f"{x:,.{d}f}"
    if lang == "az":
        s = s.replace(",", " ").replace(".", ",")
    return s


def count(n, lang):
    return num(n, 0, lang)


def fmt_dt(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d %H:%M")


def fmt_day(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d")


def url(lang, key):
    return f"{SITE_URL}/{lang}/{SLUGS[key][lang]}/"


def path(lang, key):
    return f"/{lang}/{SLUGS[key][lang]}/"


def table(headers, rows, num_cols=()):
    th = "".join(f'<th class="n">{esc(h)}</th>' if i in num_cols else f"<th>{esc(h)}</th>" for i, h in enumerate(headers))
    body = ""
    for r in rows:
        body += "<tr>" + "".join(f'<td class="n">{c}</td>' if i in num_cols else f"<td>{c}</td>" for i, c in enumerate(r)) + "</tr>"
    return f'<div class="tw"><table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def cards(items):
    return '<div class="cards">' + "".join(f'<div class="card"><b>{v}</b><span>{esc(k)}</span></div>' for k, v in items) + "</div>"


def event_rows(evs, lang, with_dist):
    rows = []
    for e in evs:
        row = [fmt_dt(e["t"]), num(e["mag"], 1, lang), num(e["depth"], 0, lang)]
        if with_dist:
            row.append(num(e["dist"], 0, lang))
        row.append(esc(e["place"] or "—"))
        rows.append(row)
    return rows


def monthly_table(evs, now, lang):
    t = L[lang]
    rows = []
    for key in reversed(last_months(now)):
        ms = [e for e in evs if month_key(e["t"]) == key]
        b1 = sum(1 for e in ms if e["mag"] < 3.5)
        b2 = sum(1 for e in ms if 3.5 <= e["mag"] < 4.5)
        b3 = sum(1 for e in ms if e["mag"] >= 4.5)
        rows.append([key, count(b1, lang), count(b2, lang), count(b3, lang), f"<b>{count(len(ms), lang)}</b>"])
    return table([t["month"], t["b1"], t["b2"], t["b3"], t["total"]], rows, num_cols=(1, 2, 3, 4))


def strongest_card(evs, lang):
    if not evs:
        return "—"
    e = max(evs, key=lambda x: (x["mag"], x["t"]))
    return f"M {num(e['mag'], 1, lang)}"


def strongest_desc(evs, lang):
    if not evs:
        return ""
    e = max(evs, key=lambda x: (x["mag"], x["t"]))
    return f"{esc(e['place'])}, {fmt_day(e['t'])}"


def links_block(lang, keys):
    t = L[lang]
    items = "".join(f'<li><a href="{path(lang, k)}">{esc(META[k][lang][2])}</a></li>' for k in keys)
    return f"<h2>{esc(t['related'])}</h2><ul>{items}</ul>"


def cta(lang):
    return f'<p><a class="cta" href="/">{esc(L[lang]["open_map"])}</a></p>'


# ----------------------------------------------------------------------------- live pages
def build_baku(lang, ctx):
    t, now = L[lang], ctx["now"]
    evs = []
    for e in ctx["events"]:
        d = haversine(BAKU[0], BAKU[1], e["lat"], e["lon"])
        if d <= BAKU_RADIUS:
            evs.append(dict(e, dist=d))
    y = since(evs, now, 365)
    latest = sorted(y, key=lambda e: -e["t"])[:25]
    upd = ctx["updated"]
    if lang == "en":
        lead = (f"The latest earthquakes within {BAKU_RADIUS} km of Baku, Azerbaijan, taken from the GeoQuake dataset "
                f"(USGS data, magnitude 2.5 and above). The list is rebuilt every day; the dataset was last updated on {upd}.")
        h_latest, h_month, h_set, h_read = (f"Latest earthquakes within {BAKU_RADIUS} km of Baku", "Earthquakes per month",
                                            "Seismic setting of Baku and the Absheron peninsula", "How to read this page")
        intro_latest = f"The {len(latest)} most recent events, with their distance from the centre of Baku."
        setting = (
            "<p>Baku lies on the Absheron peninsula, at the south-eastern end of the Greater Caucasus and next to the South Caspian Basin. "
            "The region is shaped by the collision between the Arabian and Eurasian plates. Shaking felt in Baku can come from the Caspian Sea, "
            "from the Absheron peninsula itself and from the Shamakhi area about 100 km to the west, where destructive earthquakes occurred in 1668 "
            "and 1902 (the latter of about magnitude 7).</p>"
            "<p>On 25 November 2000 an earthquake in the Caspian Sea, about 35 km south of Baku, caused casualties and damage in the city. "
            "Its magnitude is given differently by different agencies (the local estimate is around 6.3).</p>")
        read = ("<ul><li><b>Magnitude</b> measures the size of the earthquake at its source, <b>depth</b> is the depth of the focus below the surface, "
                "and <b>distance</b> is the straight-line distance from the centre of Baku (40.41°N, 49.87°E).</li>"
                "<li>Most events listed here are small and are not felt. Magnitude and location are preliminary and agencies may revise them.</li>"
                "<li>Small local events may be missing from the USGS catalog. For official information, check the Republican Seismic Survey Center of ANAS.</li>"
                "<li>Learn more: <a href=\"%s\">understanding earthquake magnitude</a> and <a href=\"%s\">what causes earthquakes</a>.</li></ul>")
        none = f"No earthquakes of magnitude 2.5 or above were recorded within {BAKU_RADIUS} km of Baku in the last 12 months."
    else:
        lead = (f"Azərbaycanın Bakı şəhərindən {BAKU_RADIUS} km radiusda son zəlzələlər, GeoQuake məlumat bazasından "
                f"(USGS məlumatı, magnitude 2,5 və yuxarı). Siyahı hər gün yenidən qurulur; məlumat bazası sonuncu dəfə {upd} tarixində yenilənib.")
        h_latest, h_month, h_set, h_read = (f"Bakıdan {BAKU_RADIUS} km radiusda son zəlzələlər", "Aylar üzrə zəlzələ sayı",
                                            "Bakı və Abşeron yarımadasının seysmik quruluşu", "Bu səhifəni necə oxumalı")
        intro_latest = f"Ən son {len(latest)} hadisə, Bakı şəhərinin mərkəzindən məsafələri ilə."
        setting = (
            "<p>Bakı Abşeron yarımadasında, Böyük Qafqazın cənub-şərq ucunda və Cənubi Xəzər çökəkliyinin yanında yerləşir. "
            "Region Ərəb və Avrasiya plitələrinin toqquşması ilə formalaşıb. Bakıda hiss olunan sarsıntı Xəzər dənizindən, Abşeronun özündən və "
            "qərbdə təxminən 100 km məsafədəki Şamaxı bölgəsindən gələ bilər; orada dağıdıcı zəlzələlər 1668 və 1902-ci illərdə olub "
            "(sonuncunun magnitudu təxminən 7 idi).</p>"
            "<p>2000-ci il noyabrın 25-də Xəzər dənizində, Bakıdan təxminən 35 km cənubda baş verən zəlzələ şəhərdə insan itkisinə və ziyana səbəb olub. "
            "Onun magnitudu müxtəlif qurumlarda fərqli verilir (yerli qiymətləndirmə təxminən 6,3-dür).</p>")
        read = ("<ul><li><b>Magnitude</b> zəlzələnin mənbədəki böyüklüyünü, <b>dərinlik</b> fokusun yer səthindən dərinliyini, "
                "<b>məsafə</b> isə Bakı mərkəzindən (40,41°N, 49,87°E) düz xətt üzrə uzaqlığı göstərir.</li>"
                "<li>Burada sadalanan hadisələrin çoxu kiçikdir və hiss olunmur. Magnitude və yer ilkin məlumatdır, qurumlar onları dəqiqləşdirə bilər.</li>"
                "<li>Kiçik yerli hadisələr USGS kataloqunda olmaya bilər. Rəsmi məlumat üçün AMEA-nın Respublika Seysmoloji Xidmət Mərkəzinə baxın.</li>"
                "<li>Ətraflı: <a href=\"%s\">zəlzələ magnitudunu anlamaq</a> və <a href=\"%s\">zəlzələlər niyə baş verir</a>.</li></ul>")
        none = f"Son 12 ayda Bakıdan {BAKU_RADIUS} km radiusda magnitude 2,5 və yuxarı zəlzələ qeydə alınmayıb."
    read = read % (path(lang, "magnitude"), path(lang, "causes"))
    c = cards([(t["s30"], count(len(since(evs, now, 30)), lang)), (t["s365"], count(len(y), lang)),
               (t["strongest"], f"{strongest_card(y, lang)}")])
    s_desc = strongest_desc(y, lang)
    tbl = table([t["date"], t["mag"], t["depth"], t["dist"], t["place"]], event_rows(latest, lang, True), num_cols=(1, 2, 3)) if latest else f"<p>{esc(none)}</p>"
    body = (f'<p class="lead">{esc(lead)}</p>{c}' + (f'<p class="note">{esc(t["strongest"])}: {s_desc}</p>' if s_desc else "") +
            f"<h2>{esc(h_latest)}</h2><p>{esc(intro_latest)}</p>{tbl}"
            f"<h2>{esc(h_month)}</h2>{monthly_table(evs, now, lang)}"
            f"<h2>{esc(h_set)}</h2>{setting}<h2>{esc(h_read)}</h2>{read}{cta(lang)}" +
            links_block(lang, ["azerbaijan", "caucasus", "magnitude", "causes"]))
    return body


def build_azerbaijan(lang, ctx):
    t, now, upd = L[lang], ctx["now"], ctx["updated"]
    evs = [e for e in ctx["events"] if is_azerbaijan(e)]
    y = since(evs, now, 365)
    top = sorted(y, key=lambda e: (-e["mag"], -e["t"]))[:10]
    if lang == "en":
        lead = (f"Statistics and the strongest recent earthquakes in Azerbaijan, including the Azerbaijani sector of the Caspian Sea. "
                f"Data come from the GeoQuake dataset (USGS, magnitude 2.5 and above), last updated {upd}.")
        h = ("Earthquakes per month in the last 12 months", "Strongest earthquakes in the last 12 months",
             "Why does Azerbaijan have earthquakes?", "About this data")
        why = ("<p>Azerbaijan is part of the Arabia–Eurasia collision zone. A convergence of roughly 10 mm per year between the Arabian and Eurasian plates "
               "is largely taken up by the Kura fold-and-thrust belt along the southern front of the Greater Caucasus. Destructive historical earthquakes are "
               "documented near Shamakhi (1668 and 1902) and in the Caspian Sea off Baku (2000).</p>")
        about = ("<p>The USGS catalog is most complete for larger earthquakes (roughly magnitude 4 and above in this region), so many small local events are not included. "
                 "This page lists events (between about 38–42°N and 44.5–51.5°E) whose USGS location name refers to a place in Azerbaijan or to the Caspian Sea, "
                 "so earthquakes near the borders may be assigned to a neighbouring country. For official and more detailed local information, consult the "
                 "Republican Seismic Survey Center of ANAS.</p>")
    else:
        lead = (f"Azərbaycan, o cümlədən Xəzərin Azərbaycan sektoru üçün statistika və ən güclü son zəlzələlər. "
                f"Məlumat GeoQuake məlumat bazasından götürülüb (USGS, magnitude 2,5 və yuxarı), son yenilənmə: {upd}.")
        h = ("Son 12 ayda aylar üzrə zəlzələ sayı", "Son 12 ayın ən güclü zəlzələləri",
             "Azərbaycanda zəlzələlər niyə olur?", "Bu məlumat haqqında")
        why = ("<p>Azərbaycan Ərəb–Avrasiya toqquşma zonasının bir hissəsidir. Ərəb və Avrasiya plitələri arasında təxminən ildə 10 mm yaxınlaşma "
               "əsasən Böyük Qafqazın cənub cəbhəsi boyunca uzanan Kür qırışıq-üstəgəlmə qurşağı tərəfindən udulur. Dağıdıcı tarixi zəlzələlər "
               "Şamaxı yaxınlığında (1668 və 1902) və Bakı qarşısında Xəzər dənizində (2000) qeydə alınıb.</p>")
        about = ("<p>USGS kataloqu daha böyük zəlzələlər üçün daha tamdır (bu regionda təxminən magnitude 4 və yuxarı), ona görə çoxlu kiçik yerli hadisə daxil deyil. "
                 "Bu səhifədə (təxminən 38–42°N və 44,5–51,5°E arasında) USGS yer adı Azərbaycandakı məntəqəyə və ya Xəzər dənizinə istinad edən hadisələr göstərilir, "
                 "ona görə sərhədyanı zəlzələlər qonşu ölkəyə aid edilə bilər. Rəsmi və daha ətraflı yerli məlumat üçün AMEA-nın Respublika Seysmoloji Xidmət Mərkəzinə müraciət edin.</p>")
    c = cards([(t["s30"], count(len(since(evs, now, 30)), lang)), (t["s365"], count(len(y), lang)),
               (t["sm4"], count(sum(1 for e in y if e["mag"] >= 4), lang)), (t["strongest"], strongest_card(y, lang))])
    s_desc = strongest_desc(y, lang)
    tbl = table([t["date"], t["mag"], t["depth"], t["place"]], event_rows(top, lang, False), num_cols=(1, 2)) if top else f"<p>{esc(t['none'])}</p>"
    return (f'<p class="lead">{esc(lead)}</p>{c}' + (f'<p class="note">{esc(t["strongest"])}: {s_desc}</p>' if s_desc else "") +
            f"<h2>{esc(h[0])}</h2>{monthly_table(evs, now, lang)}<h2>{esc(h[1])}</h2>{tbl}"
            f"<h2>{esc(h[2])}</h2>{why}<h2>{esc(h[3])}</h2>{about}{cta(lang)}" +
            links_block(lang, ["baku", "caucasus", "causes", "magnitude"]))


def build_caucasus(lang, ctx):
    t, now, upd = L[lang], ctx["now"], ctx["updated"]
    evs = [e for e in ctx["events"] if in_box(e, CAUCASUS_BOX)]
    y = since(evs, now, 365)
    top = sorted(y, key=lambda e: (-e["mag"], -e["t"]))[:10]
    sh = sum(1 for e in y if e["depth"] < 70)
    mid = sum(1 for e in y if 70 <= e["depth"] < 300)
    dp = sum(1 for e in y if e["depth"] >= 300)
    if lang == "en":
        lead = (f"Seismic activity in the region around the Caucasus (about 39–44.5°N, 39–50.5°E), which also includes parts of eastern Türkiye, "
                f"north-western Iran and the Black Sea and Caspian Sea coasts. Data come from the GeoQuake dataset (USGS, magnitude 2.5 and above), last updated {upd}.")
        h = ("Earthquakes by depth (last 12 months)", "Strongest earthquakes in the last 12 months", "Earthquakes per month",
             "Tectonic setting", "Notable earthquakes of the region")
        tect = ("<p>The Greater Caucasus mountains stretch for about 900 km between the Black Sea and the Caspian Sea. They are the result of the long convergence "
                "between the Arabian and Eurasian plates, which is still going on. GPS measurements show shortening across the front of the range of about "
                "10 mm per year near the Caspian Sea, decreasing westward to about 4 mm per year near Tbilisi.</p>"
                "<p>Most earthquakes in the region are shallow and are linked to thrust faults along the mountain fronts, to strike-slip faults and to the Kura "
                "basin between the Greater and Lesser Caucasus. Beneath the eastern Greater Caucasus, deeper earthquakes (down to roughly 150 km) have been "
                "interpreted by researchers as evidence of a sinking slab.</p>")
        notable = ("<ul><li><b>1139, Ganja</b> — a devastating historical earthquake, estimated above magnitude 7.</li>"
                   "<li><b>1668, Shamakhi</b> (some sources give 1667) — destroyed the city; estimated around magnitude 7.</li>"
                   "<li><b>1902, Shamakhi</b> — about magnitude 7 (6.9 in older catalogs; a recent study suggests it may have reached Mw 7.4).</li>"
                   "<li><b>1991, Racha (Georgia)</b> — Mw 6.9, the largest instrumentally recorded earthquake in the Greater Caucasus.</li>"
                   "<li><b>2000, Caspian Sea near Baku</b> — caused casualties; local magnitude estimate about 6.3, other agencies differ.</li></ul>"
                   "<p class=\"note\">Magnitudes of historical events are estimates and differ between studies.</p>")
    else:
        lead = (f"Qafqaz ətrafı regionda (təxminən 39–44,5°N, 39–50,5°E) seysmik fəaliyyət; ərazi Şərqi Türkiyənin, Şimal-Qərbi İranın və Qara dəniz ilə Xəzər sahillərinin bir hissəsini də əhatə edir. "
                f"Məlumat GeoQuake məlumat bazasından götürülüb (USGS, magnitude 2,5 və yuxarı), son yenilənmə: {upd}.")
        h = ("Dərinliyə görə zəlzələlər (son 12 ay)", "Son 12 ayın ən güclü zəlzələləri", "Aylar üzrə zəlzələ sayı",
             "Tektonik quruluş", "Regionun görkəmli zəlzələləri")
        tect = ("<p>Böyük Qafqaz dağları Qara dənizlə Xəzər dənizi arasında təxminən 900 km uzanır. Onlar Ərəb və Avrasiya plitələrinin hələ də davam edən uzunmüddətli yaxınlaşmasının nəticəsidir. "
                "GPS ölçmələri dağ silsiləsinin cəbhəsi boyunca qısalmanın Xəzər dənizi yaxınlığında təxminən ildə 10 mm olduğunu, qərbə doğru azalaraq Tbilisi yaxınlığında təxminən ildə 4 mm-ə düşdüyünü göstərir.</p>"
                "<p>Regionda zəlzələlərin çoxu dayazdır və dağ cəbhələri boyunca üstəgəlmə qırılmaları, sürüşmə qırılmaları və Böyük ilə Kiçik Qafqaz arasındakı Kür çökəkliyi ilə bağlıdır. "
                "Şərqi Böyük Qafqazın altında daha dərin zəlzələləri (təxminən 150 km-ə qədər) tədqiqatçılar batan plitə qalığının əlaməti kimi şərh edirlər.</p>")
        notable = ("<ul><li><b>1139, Gəncə</b> — dağıdıcı tarixi zəlzələ, magnitudu təxminən 7-dən yuxarı qiymətləndirilir.</li>"
                   "<li><b>1668, Şamaxı</b> (bəzi mənbələrdə 1667) — şəhəri dağıdıb; təxminən magnitude 7 qiymətləndirilir.</li>"
                   "<li><b>1902, Şamaxı</b> — təxminən magnitude 7 (köhnə kataloqlarda 6,9; yeni tədqiqat Mw 7,4-ə çata biləcəyini göstərir).</li>"
                   "<li><b>1991, Raça (Gürcüstan)</b> — Mw 6,9, Böyük Qafqazda cihazla qeydə alınmış ən güclü zəlzələ.</li>"
                   "<li><b>2000, Bakı yaxınlığında Xəzər dənizi</b> — insan itkisinə səbəb olub; yerli magnitude qiymətləndirməsi təxminən 6,3, digər qurumlar fərqli verir.</li></ul>"
                   "<p class=\"note\">Tarixi hadisələrin magnitudları təxminidir və tədqiqatlara görə fərqlənir.</p>")
    c = cards([(t["s30"], count(len(since(evs, now, 30)), lang)), (t["s365"], count(len(y), lang)),
               (t["sm5"], count(sum(1 for e in y if e["mag"] >= 5), lang)), (t["strongest"], strongest_card(y, lang))])
    s_desc = strongest_desc(y, lang)
    depth_tbl = table([t["cls"], t["count"]], [[t["shallow"], count(sh, lang)], [t["inter"], count(mid, lang)], [t["deep"], count(dp, lang)]], num_cols=(1,))
    tbl = table([t["date"], t["mag"], t["depth"], t["place"]], event_rows(top, lang, False), num_cols=(1, 2)) if top else f"<p>{esc(t['none'])}</p>"
    return (f'<p class="lead">{esc(lead)}</p>{c}' + (f'<p class="note">{esc(t["strongest"])}: {s_desc}</p>' if s_desc else "") +
            f"<h2>{esc(h[0])}</h2>{depth_tbl}<h2>{esc(h[1])}</h2>{tbl}<h2>{esc(h[2])}</h2>{monthly_table(evs, now, lang)}"
            f"<h2>{esc(h[3])}</h2>{tect}<h2>{esc(h[4])}</h2>{notable}{cta(lang)}" +
            links_block(lang, ["azerbaijan", "baku", "causes", "magnitude"]))


# ----------------------------------------------------------------------------- educational pages
def energy_table(lang):
    t = L[lang]
    rows = []
    for m in range(3, 10):
        j = 10 ** (1.5 * m + 4.8)
        tons = j / 4.184e9
        if tons < 1:
            tnt = f"{num(tons * 1000, 0, lang)} kg"
        elif tons < 1000:
            tnt = f"{num(tons, 0, lang)} t"
        elif tons < 1e6:
            tnt = f"{num(tons / 1e3, 0, lang)} kt"
        else:
            tnt = f"{num(tons / 1e6, 0, lang)} Mt"
        e = int(f"{j:.2e}".split("e+")[1])
        mant = j / 10 ** e
        rows.append([f"M {m}", f"{num(mant, 1, lang)} × 10<sup>{e}</sup>", tnt])
    return table([t["mag"], t["energy"], t["tnt"]], rows, num_cols=(1, 2))


def build_magnitude(lang, ctx):
    t = L[lang]
    if lang == "en":
        lead = ("Magnitude is a number that describes the size of an earthquake at its source. It is not the same as how strongly the ground shakes "
                "where you are, which is called intensity.")
        parts = [
            ("A logarithmic scale", "<p>Magnitude scales are logarithmic. Each whole-number step means about 10 times larger ground-motion amplitude on a seismogram "
             "and about 31.6 times more released energy. A magnitude 6 earthquake therefore releases roughly 1,000 times more energy than a magnitude 4.</p>"),
            ("Richter magnitude and moment magnitude", "<p>The original Richter scale (local magnitude, ML) was introduced by Charles Richter in 1935 for earthquakes recorded in Southern California. "
             "It works well for small and moderate nearby earthquakes but saturates for very large ones. Today agencies such as USGS report the <b>moment magnitude (Mw)</b> for larger earthquakes. "
             "It is calculated from the seismic moment M<sub>0</sub> = rigidity × fault area × average slip, with Mw = ⅔·log<sub>10</sub>(M<sub>0</sub>) − 6.07 (M<sub>0</sub> in newton-metres). "
             "Moment magnitude does not saturate, so it is the standard for great earthquakes.</p>"),
            ("Energy of an earthquake", "<p>The radiated seismic energy can be estimated with the Gutenberg–Richter relation log<sub>10</sub>E = 1.5·M + 4.8 (E in joules). "
             "The TNT column shows the same energy as tonnes of TNT (1 t = 4.184 × 10<sup>9</sup> J). These are approximate values.</p>" + energy_table(lang)),
            ("What magnitudes feel like", table([t["mag"], t["effects"]], [
                ["&lt; 3.0", "Usually not felt, recorded by instruments."],
                ["3.0–3.9", "Often felt indoors, rarely causes damage."],
                ["4.0–4.9", "Noticeable shaking and rattling objects; light damage is unlikely but possible near the epicentre."],
                ["5.0–5.9", "Can damage poorly built structures near the epicentre."],
                ["6.0–6.9", "Can be destructive in populated areas within tens of kilometres."],
                ["7.0 and above", "Major earthquake; can cause serious damage over a wide area."]]) +
             "<p class=\"note\">Real effects depend on depth, distance, local soil and building quality.</p>"),
            ("How often do they happen?", "<p>Approximate global averages per year (USGS): magnitude 8 and above about 1; 7–7.9 about 15; 6–6.9 about 130; 5–5.9 about 1,300; "
             "4–4.9 roughly 13,000 (estimate); 3–3.9 roughly 130,000 (estimate).</p>"),
            ("Why do magnitudes change?", "<p>Agencies publish an early magnitude within minutes and refine it later, so the value can change by a few tenths, "
             "and different agencies can report slightly different numbers for the same earthquake.</p>"),
            ("Estimate it yourself", "<p>The local magnitude can be estimated from the maximum amplitude on a seismogram and the S–P time: "
             "ML ≈ log<sub>10</sub>A + 3·log<sub>10</sub>(8Δt) − 2.92 (A in millimetres, Δt in seconds). The GeoQuake seismic wave calculator "
             "(menu → Calculator → Magnitude / energy) does this for you.</p>"),
        ]
    else:
        lead = ("Magnitude zəlzələnin mənbədəki böyüklüyünü təsvir edən ədəddir. O, sizin olduğunuz yerdə yerin nə qədər güclü sarsıldığı ilə, "
                "yəni intensivliklə eyni deyil.")
        parts = [
            ("Loqarifmik şkala", "<p>Magnitude şkalaları loqarifmikdir. Hər tam vahid artım seysmoqramda yer hərəkətinin amplitudasının təxminən 10 dəfə, "
             "ayrılan enerjinin isə təxminən 31,6 dəfə artması deməkdir. Deməli, magnitude 6 olan zəlzələ magnitude 4 olandan təxminən 1000 dəfə çox enerji ayırır.</p>"),
            ("Rixter magnitudu və moment magnitudu", "<p>Orijinal Rixter şkalası (yerli magnitude, ML) 1935-ci ildə Çarlz Rixter tərəfindən Cənubi Kaliforniyada qeydə alınan zəlzələlər üçün təklif olunub. "
             "Yaxın kiçik və orta zəlzələlər üçün yaxşı işləyir, çox böyük zəlzələlərdə isə doyur. Bu gün USGS kimi qurumlar daha böyük zəlzələlər üçün <b>moment magnitudunu (Mw)</b> verir. "
             "O, seysmik momentdən hesablanır: M<sub>0</sub> = sərtlik modulu × qırılma sahəsi × orta sürüşmə, Mw = ⅔·log<sub>10</sub>(M<sub>0</sub>) − 6,07 (M<sub>0</sub> nyuton-metrlə). "
             "Moment magnitudu doymur, ona görə böyük zəlzələlər üçün standartdır.</p>"),
            ("Zəlzələnin enerjisi", "<p>Şüalanan seysmik enerjini Qutenberq–Rixter münasibəti ilə qiymətləndirmək olar: log<sub>10</sub>E = 1,5·M + 4,8 (E joulla). "
             "TNT sütunu eyni enerjini ton TNT ilə göstərir (1 t = 4,184 × 10<sup>9</sup> J). Bunlar təqribi qiymətlərdir.</p>" + energy_table(lang)),
            ("Magnitudlar necə hiss olunur", table([t["mag"], t["effects"]], [
                ["&lt; 3,0", "Adətən hiss olunmur, cihazlar qeydə alır."],
                ["3,0–3,9", "Çox vaxt binaların içində hiss olunur, nadir hallarda ziyan vurur."],
                ["4,0–4,9", "Nəzərə çarpan sarsıntı və əşyaların titrəməsi; yüngül ziyan ehtimalı azdır, amma episentrə yaxın yerdə mümkündür."],
                ["5,0–5,9", "Episentrə yaxın zəif tikilmiş binalara ziyan vura bilər."],
                ["6,0–6,9", "Əhalisi sıx ərazilərdə onlarla kilometr məsafədə dağıdıcı ola bilər."],
                ["7,0 və yuxarı", "Böyük zəlzələ; geniş ərazidə ciddi ziyan vura bilər."]]) +
             "<p class=\"note\">Real təsir dərinlikdən, məsafədən, yerli qruntdan və binaların keyfiyyətindən asılıdır.</p>"),
            ("Nə qədər tez-tez olur?", "<p>İllik qlobal orta qiymətlər (USGS, təqribi): magnitude 8 və yuxarı təxminən 1; 7–7,9 təxminən 15; 6–6,9 təxminən 130; 5–5,9 təxminən 1300; "
             "4–4,9 təxminən 13 000 (qiymətləndirmə); 3–3,9 təxminən 130 000 (qiymətləndirmə).</p>"),
            ("Magnitude niyə dəyişir?", "<p>Qurumlar ilkin magnitudu dəqiqələr içində verir və sonra dəqiqləşdirir, ona görə qiymət bir neçə ondalıq dəyişə bilər; "
             "müxtəlif qurumlar eyni zəlzələ üçün bir qədər fərqli rəqəmlər verə bilər.</p>"),
            ("Özünüz qiymətləndirin", "<p>Yerli magnitudu seysmoqramdakı maksimum amplituda və S–P fərqindən qiymətləndirmək olar: "
             "ML ≈ log<sub>10</sub>A + 3·log<sub>10</sub>(8Δt) − 2,92 (A millimetrlə, Δt saniyə ilə). GeoQuake seysmik dalğa kalkulyatoru "
             "(menyu → Kalkulyator → Magnitude / enerji) bunu sizin üçün hesablayır.</p>"),
        ]
    body = f'<p class="lead">{esc(lead)}</p>' + "".join(f"<h2>{esc(h)}</h2>{b}" for h, b in parts) + cta(lang)
    return body + links_block(lang, ["causes", "azerbaijan", "baku"])


def build_causes(lang, ctx):
    if lang == "en":
        lead = ("An earthquake is the shaking of the ground caused by a sudden release of energy inside the Earth, most often when rock breaks and slips along a fault.")
        parts = [
            ("Plates, stress and elastic rebound", "<p>The Earth's rigid outer shell is broken into tectonic plates that move slowly, typically a few centimetres per year. "
             "Where plates push, pull or slide past each other, the rock on both sides of a fault is squeezed or sheared but stays locked by friction. Over decades or centuries "
             "the rock bends and stores elastic energy, like a stretched spring. When the stress becomes larger than the friction can hold, the fault suddenly slips and the stored "
             "energy is released as seismic waves. This explanation is called the <b>elastic rebound theory</b>.</p>"),
            ("Three kinds of faults", "<ul><li><b>Normal fault</b> — the crust is stretched and the block above the fault moves down.</li>"
             "<li><b>Reverse (thrust) fault</b> — the crust is compressed and the block above moves up. The largest earthquakes occur on thrust faults at subduction zones.</li>"
             "<li><b>Strike-slip fault</b> — blocks slide horizontally past each other, like along the San Andreas fault.</li></ul>"),
            ("Where do most earthquakes happen?", "<p>The great majority occur along plate boundaries, such as the Pacific “Ring of Fire” and the Alpine–Himalayan belt, which runs from the "
             "Mediterranean through Türkiye and the Caucasus to the Himalaya. Earthquakes also occur inside plates, but less often.</p>"),
            ("How deep are earthquakes?", "<p>Shallow earthquakes (0–70 km) are the most common and cause most of the damage at the surface. Intermediate (70–300 km) and deep (300–700 km) "
             "earthquakes occur mostly in subduction zones, where a cold plate sinks into the mantle. On the GeoQuake map, darker markers mean deeper earthquakes.</p>"),
            ("Other causes", "<ul><li><b>Volcanic activity</b> — moving magma and gas can cause swarms of small earthquakes.</li>"
             "<li><b>Human activity</b> — filling large reservoirs, mining, geothermal energy and injecting wastewater into deep wells can trigger or cause earthquakes (induced seismicity).</li>"
             "<li>Landslides, explosions and meteorite impacts also produce small seismic signals.</li></ul>"),
            ("Seismic waves: P and S", "<p>When a fault slips, it sends out body waves. <b>P waves</b> (primary) are compressional and the fastest, about 6 km/s in the upper crust. "
             "<b>S waves</b> (secondary) are shear waves and slower, about 3.5 km/s. Surface waves arrive later and often cause the strongest shaking. "
             "The delay between the P and S waves grows with distance, and seismologists use it to locate an earthquake. Try it in the GeoQuake seismic wave calculator (menu → Calculator).</p>"),
            ("Can earthquakes be predicted?", "<p>No. Scientists cannot currently predict the exact time, place and size of a future earthquake. What they can do is estimate long-term probabilities "
             "and map the hazard, which is the basis of building codes. GeoQuake shows past earthquakes and does not make predictions.</p>"),
        ]
    else:
        lead = ("Zəlzələ — Yerin daxilində enerjinin qəfil ayrılması nəticəsində yer səthinin sarsılmasıdır; ən çox qaya qırılma boyunca qırılıb sürüşəndə baş verir.")
        parts = [
            ("Plitələr, gərginlik və elastik sıçrayış", "<p>Yerin bərk xarici qabığı tektonik plitələrə bölünüb və onlar yavaş hərəkət edir, adətən ildə bir neçə santimetr. "
             "Plitələrin bir-birinə sıxdığı, bir-birindən uzaqlaşdığı və ya yan-yana sürüşdüyü yerlərdə qırılmanın hər iki tərəfindəki qaya sürtünmə ilə bərkidilmiş qalır, amma əyilib sıxılır. "
             "Onilliklər və ya əsrlər ərzində qaya dartılmış yay kimi elastik enerji toplayır. Gərginlik sürtünmənin tuta biləcəyindən böyük olanda qırılma qəfildən sürüşür və toplanmış enerji "
             "seysmik dalğalar şəklində ayrılır. Bu izah <b>elastik sıçrayış nəzəriyyəsi</b> adlanır.</p>"),
            ("Qırılmaların üç növü", "<ul><li><b>Normal qırılma</b> — qabıq dartılır, qırılmanın üstündəki blok aşağı enir.</li>"
             "<li><b>Əks (üstəgəlmə) qırılması</b> — qabıq sıxılır, üstdəki blok yuxarı qalxır. Ən güclü zəlzələlər subduksiya zonalarındakı üstəgəlmə qırılmalarında baş verir.</li>"
             "<li><b>Sürüşmə (strike-slip) qırılması</b> — bloklar üfüqi istiqamətdə bir-birinin yanından sürüşür, məsələn San-Andreas qırılması boyunca.</li></ul>"),
            ("Zəlzələlərin çoxu harada baş verir?", "<p>Zəlzələlərin böyük əksəriyyəti plitə sərhədlərində olur: Sakit okeanın “Od halqası” və Aralıq dənizindən Türkiyə və Qafqaz vasitəsilə "
             "Himalaya qədər uzanan Alp–Himalay qurşağı. Plitələrin daxilində də zəlzələlər olur, amma daha az.</p>"),
            ("Zəlzələlər nə qədər dərində olur?", "<p>Dayaz zəlzələlər (0–70 km) ən çox yayılmışdır və yer səthində ziyanın çoxunu vurur. Orta dərinlikli (70–300 km) və dərin (300–700 km) zəlzələlər "
             "əsasən soyuq plitənin mantiyaya batdığı subduksiya zonalarında olur. GeoQuake xəritəsində tünd markerlər daha dərin zəlzələləri göstərir.</p>"),
            ("Digər səbəblər", "<ul><li><b>Vulkan fəaliyyəti</b> — hərəkət edən maqma və qazlar kiçik zəlzələ yığınları yarada bilər.</li>"
             "<li><b>İnsan fəaliyyəti</b> — böyük su anbarlarının dolması, mədənçıxarma, geotermal enerji və tullantı suların dərin quyulara vurulması zəlzələləri tətikləyə və ya yarada bilər (induksiya olunmuş seysmiklik).</li>"
             "<li>Sürüşmələr, partlayışlar və meteorit zərbələri də kiçik seysmik siqnallar yaradır.</li></ul>"),
            ("Seysmik dalğalar: P və S", "<p>Qırılma sürüşəndə həcm dalğaları yayılır. <b>P dalğaları</b> (primary) sıxılma dalğalarıdır və ən sürətlidir, yuxarı qabıqda təxminən 6 km/s. "
             "<b>S dalğaları</b> (secondary) kəsmə dalğalarıdır və daha yavaşdır, təxminən 3,5 km/s. Səth dalğaları daha gec gəlir və çox vaxt ən güclü sarsıntını yaradır. "
             "P və S dalğaları arasındakı gecikmə məsafə ilə artır və seysmoloqlar zəlzələnin yerini bununla təyin edirlər. Bunu GeoQuake seysmik dalğa kalkulyatorunda sınayın (menyu → Kalkulyator).</p>"),
            ("Zəlzələləri qabaqcadan demək olarmı?", "<p>Xeyr. Elm bu gün gələcək zəlzələnin dəqiq vaxtını, yerini və gücünü proqnozlaşdıra bilmir. Seysmoloqların edə bildiyi uzunmüddətli ehtimalları "
             "qiymətləndirmək və təhlükə xəritələri hazırlamaqdır; tikinti normaları da buna əsaslanır. GeoQuake keçmiş zəlzələləri göstərir və proqnoz vermir.</p>"),
        ]
    body = f'<p class="lead">{esc(lead)}</p>' + "".join(f"<h2>{esc(h)}</h2>{b}" for h, b in parts) + cta(lang)
    return body + links_block(lang, ["magnitude", "azerbaijan", "caucasus"])


BUILDERS = {"baku": build_baku, "azerbaijan": build_azerbaijan, "caucasus": build_caucasus, "magnitude": build_magnitude, "causes": build_causes}


# ----------------------------------------------------------------------------- page shell
def render_page(lang, key, ctx):
    t = L[lang]
    title, desc, h1 = META[key][lang]
    other = "az" if lang == "en" else "en"
    canon = url(lang, key)
    lastmod = ctx["lastmod"] if key in LIVE else EDU_LASTMOD
    locale = {"en": "en_US", "az": "az_AZ"}[lang]
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "GeoQuake", "item": SITE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": h1, "item": canon}]},
        {"@type": "WebPage" if key in LIVE else "Article", "headline": h1, "name": title, "description": desc, "url": canon,
         "inLanguage": lang, "dateModified": lastmod, "author": {"@type": "Person", "name": AUTHOR},
         "isPartOf": {"@type": "WebSite", "name": "GeoQuake", "url": SITE_URL + "/"}}]}
    ld_json = json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
    nav = "".join(f'<a href="{path(lang, k)}">{esc(META[k][lang][2])}</a>' for k in ORDER)
    foot = "".join(f'<li><a href="{path(lang, k)}">{esc(META[k][lang][2])}</a></li>' for k in ORDER)
    body = BUILDERS[key](lang, ctx)
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
<link rel="canonical" href="{canon}">
<link rel="alternate" hreflang="{lang}" href="{canon}">
<link rel="alternate" hreflang="{other}" href="{url(other, key)}">
<link rel="alternate" hreflang="x-default" href="{url('en', key)}">
<link rel="icon" type="image/svg+xml" href="/favicon.svg">
<meta name="theme-color" content="#0b2545">
<meta property="og:type" content="article">
<meta property="og:site_name" content="GeoQuake">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:locale" content="{locale}">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<script type="application/ld+json">{ld_json}</script>
<style>{CSS}</style>
</head>
<body>
<header class="site"><div class="in">
<a class="brand" href="/">🌍 GeoQuake</a>
<nav aria-label="{esc(t['guides'])}"><a href="/">{esc(t['map'])}</a>{nav}<a href="{path(other, key)}" hreflang="{other}" lang="{other}">{esc(L[lang]['other'])}</a></nav>
</div></header>
<main>
<h1>{esc(h1)}</h1>
{body}
<p class="note">{esc(t['by'])} {esc(AUTHOR)} · {esc(t['updated'])}: {esc(ctx['updated'] if key in LIVE else EDU_LASTMOD)}</p>
</main>
<footer class="site"><div class="in">
<p>{esc(t['disclaimer'])}</p>
<p>{esc(t['source'])}</p>
<strong>{esc(t['footer'])}</strong><ul>{foot}</ul>
<p><a href="/">{esc(t['map'])}</a> · <a href="{path(other, key)}" hreflang="{other}">{esc(L[lang]['other'])}</a></p>
</div></footer>
<script data-goatcounter="{GOATCOUNTER}" async src="//gc.zgo.at/count.js"></script>
</body>
</html>
"""


def sitemap_xml(ctx):
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">',
           f"<url><loc>{SITE_URL}/</loc><lastmod>{ctx['lastmod']}</lastmod><changefreq>daily</changefreq><priority>1.0</priority></url>"]
    for key in ORDER:
        for lang in LANGS:
            lm = ctx["lastmod"] if key in LIVE else EDU_LASTMOD
            alts = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{url(l, key)}"/>' for l in LANGS)
            alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{url("en", key)}"/>'
            out.append(f"<url><loc>{url(lang, key)}</loc><lastmod>{lm}</lastmod>"
                       f"<changefreq>{'daily' if key in LIVE else 'monthly'}</changefreq><priority>{'0.8' if key in LIVE else '0.7'}</priority>{alts}</url>")
    out.append("</urlset>")
    return "\n".join(out) + "\n"


def robots_txt():
    return f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n"


def write_if_changed(p, text):
    old = None
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            old = f.read()
    if old != text:
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)


def build(public_dir=PUBLIC, data_dir=None, now=None):
    data_dir = data_dir or os.path.join(public_dir, "data", "quakes")
    manifest, rows = load_existing(data_dir)
    if manifest is None:
        sys.exit("No dataset found. Run tools/update_quakes.py first.")
    updated_dt = datetime.strptime(manifest["updated"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    now = now or updated_dt
    ctx = {"events": to_events(rows.values()), "now": now, "updated": updated_dt.strftime("%Y-%m-%d"), "lastmod": updated_dt.strftime("%Y-%m-%d")}
    written = []
    for key in ORDER:
        for lang in LANGS:
            d = os.path.join(public_dir, lang, SLUGS[key][lang])
            os.makedirs(d, exist_ok=True)
            p = os.path.join(d, "index.html")
            text = render_page(lang, key, ctx)
            write_if_changed(p, text)
            written.append(p)
    for name, text in (("sitemap.xml", sitemap_xml(ctx)), ("robots.txt", robots_txt())):
        p = os.path.join(public_dir, name)
        write_if_changed(p, text)
        written.append(p)
    return written


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.parse_args()
    files = build()
    print(f"Wrote {len(files)} files for {SITE_URL}")
