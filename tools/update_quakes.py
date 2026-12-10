#!/usr/bin/env python3
"""Keep a growing, de-duplicated earthquake dataset for the GeoQuake website.

What it does (run once a day by GitHub Actions, or by hand):
  1. Reads the dataset that is already stored in 03_Frontend/public/data/quakes/
  2. Asks USGS only for what is new (everything since the last update, minus a 7-day overlap
     so that revised or deleted events are corrected)
  3. Merges by event id: new earthquakes are appended, revised ones replaced, deleted ones removed
  4. Writes one small file per month (2026-12.json, ...) plus manifest.json

Uses only the Python standard library (no pip install needed).

Usage:
  python tools/update_quakes.py                 # normal daily update
  python tools/update_quakes.py --days 730      # first run: how many days of history to download
  python tools/update_quakes.py --rebuild --days 365   # throw away stored data and start over
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

USGS_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "03_Frontend", "public", "data", "quakes")
MIN_MAG = 2.5          # smallest magnitude stored
OVERLAP_DAYS = 7       # re-download this many days on every run to pick up revisions / deletions
CHUNK_DAYS = 10        # USGS returns at most 20000 events per request, 10 days of M2.5+ is far below that
PAGE_LIMIT = 20000
FIELDS = ["id", "time", "lat", "lon", "depth", "mag", "place"]


def utcnow():
    return datetime.now(timezone.utc)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S")


def http_json(params, retries=4):
    url = USGS_URL + "?" + urllib.parse.urlencode(params)
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "GeoQuake-data-updater (github.com/mickael044/GeoQuake)"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = resp.read()
            return json.loads(body) if body.strip() else {"features": []}
        except Exception as exc:  # network error, 5xx, bad JSON ...
            if attempt == retries - 1:
                raise
            print(f"  retry {attempt + 1} after error: {exc}", file=sys.stderr)
            time.sleep(2 ** (attempt + 1))


def to_row(feature):
    p, c = feature["properties"], feature["geometry"]["coordinates"]
    if p.get("mag") is None or p.get("time") is None:
        return None
    return [feature["id"], int(p["time"] // 1000), round(c[1], 3), round(c[0], 3),
            round(c[2] or 0, 1), round(p["mag"], 2), p.get("place") or ""]


def fetch_range(start, end, min_mag):
    rows, cur = [], start
    while cur < end:
        nxt = min(cur + timedelta(days=CHUNK_DAYS), end)
        data = http_json({"format": "geojson", "eventtype": "earthquake", "orderby": "time-asc",
                          "limit": PAGE_LIMIT, "minmagnitude": min_mag,
                          "starttime": iso(cur), "endtime": iso(nxt)})
        feats = data.get("features", [])
        if len(feats) >= PAGE_LIMIT:
            raise RuntimeError("USGS page limit reached; lower CHUNK_DAYS")
        rows += [r for r in map(to_row, feats) if r]
        print(f"  {iso(cur)} → {iso(nxt)}: {len(feats)} events")
        cur = nxt
        time.sleep(0.3)
    return rows


def load_existing(out_dir):
    path = os.path.join(out_dir, "manifest.json")
    if not os.path.exists(path):
        return None, {}
    with open(path, encoding="utf-8") as f:
        manifest = json.load(f)
    rows = {}
    for info in manifest.get("months", {}).values():
        with open(os.path.join(out_dir, info["file"]), encoding="utf-8") as f:
            for r in json.load(f):
                rows[r[0]] = r
    return manifest, rows


def month_key(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m")


def dump_rows(rows):
    # one record per line -> tiny git diffs
    return "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows) + "\n]\n"


def write_dataset(out_dir, rows, now, min_mag):
    os.makedirs(out_dir, exist_ok=True)
    months = {}
    for r in rows.values():
        months.setdefault(month_key(r[1]), []).append(r)
    info = {}
    for key in sorted(months):
        items = sorted(months[key], key=lambda r: (r[1], r[0]))
        text, path = dump_rows(items), os.path.join(out_dir, key + ".json")
        old = None
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                old = f.read()
        if old != text:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        info[key] = {"file": key + ".json", "count": len(items)}
    for name in os.listdir(out_dir):  # drop month files that became empty
        if re.fullmatch(r"\d{4}-\d{2}\.json", name) and name[:-5] not in info:
            os.remove(os.path.join(out_dir, name))
    manifest = {"version": 1, "updated": iso(now) + "Z", "minMagnitude": min_mag,
                "count": len(rows), "fields": FIELDS, "months": info}
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return manifest


def run(days=365, rebuild=False, min_mag=MIN_MAG, out_dir=OUT_DIR):
    now = utcnow()
    manifest, rows = load_existing(out_dir)
    if manifest is None or rebuild:
        rows, start = {}, now - timedelta(days=days)
        print(f"Fresh download: last {days} days")
    else:
        if manifest.get("minMagnitude") != min_mag:
            sys.exit("Stored data uses a different minimum magnitude; run with --rebuild.")
        updated = datetime.strptime(manifest["updated"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        start = min(updated, now) - timedelta(days=OVERLAP_DAYS)
        print(f"Update: stored {len(rows)} events, re-checking since {iso(start)}")
    start_ts = int(start.timestamp())
    before = set(rows)
    rows = {k: v for k, v in rows.items() if v[1] < start_ts}  # the window is replaced by fresh data
    fetched = fetch_range(start, now + timedelta(minutes=1), min_mag)
    for r in fetched:
        rows[r[0]] = r
    manifest = write_dataset(out_dir, rows, now, min_mag)
    added = len(set(rows) - before)
    print(f"Done: {manifest['count']} events stored ({added} new, {len(before - set(rows))} removed).")
    return manifest


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--days", type=int, default=365, help="history to download on the first run (default 365)")
    ap.add_argument("--rebuild", action="store_true", help="delete stored data and download again")
    args = ap.parse_args()
    run(days=args.days, rebuild=args.rebuild)
