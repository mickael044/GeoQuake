"""Offline tests (fake USGS):  python -m unittest tools/test_update_quakes.py -v"""
import json
import os
import random
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
import update_quakes as uq  # noqa: E402

NOW = datetime(2026, 12, 10, 3, 0, tzinfo=timezone.utc)


def make_event(i, when, mag=3.0):
    return {"id": f"ev{i}", "t": int(when.timestamp() * 1000), "mag": mag, "place": f"Place {i}",
            "lon": 10.0 + i * 0.001, "lat": 20.0, "depth": 5.0}


class FakeUSGS:
    def __init__(self, events):
        self.events = {e["id"]: e for e in events}

    def __call__(self, params, retries=4):
        s = datetime.strptime(params["starttime"], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp() * 1000
        e = datetime.strptime(params["endtime"], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp() * 1000
        feats = [{"id": ev["id"], "properties": {"mag": ev["mag"], "place": ev["place"], "time": ev["t"]},
                  "geometry": {"coordinates": [ev["lon"], ev["lat"], ev["depth"]]}}
                 for ev in self.events.values() if s <= ev["t"] < e and ev["mag"] >= params["minmagnitude"]]
        feats.append({"id": "nomag", "properties": {"mag": None, "time": s}, "geometry": {"coordinates": [0, 0, 0]}})
        return {"features": feats}


class UpdateTests(unittest.TestCase):
    def run_at(self, now, usgs, out, **kw):
        with mock.patch.object(uq, "utcnow", return_value=now), mock.patch.object(uq, "http_json", usgs), \
                mock.patch.object(uq.time, "sleep"):
            return uq.run(out_dir=out, **kw)

    def test_first_run_then_incremental(self):
        random.seed(1)
        events = [make_event(i, NOW - timedelta(days=random.uniform(0, 59))) for i in range(300)]
        usgs = FakeUSGS(events)
        with tempfile.TemporaryDirectory() as out:
            m = self.run_at(NOW, usgs, out, days=45)
            expected = [e for e in events if e["t"] >= (NOW - timedelta(days=45)).timestamp() * 1000]
            self.assertEqual(m["count"], len(expected))                       # only the requested history
            self.assertNotIn("nomag", json.dumps(m))                           # events without magnitude skipped
            self.assertEqual(sum(v["count"] for v in m["months"].values()), m["count"])

            # a day later: one new quake, one revised quake, one deleted quake inside the overlap window
            later = NOW + timedelta(days=1)
            new = make_event(9001, later - timedelta(hours=2), 5.5)
            recent = [e for e in events if e["t"] >= (later - timedelta(days=3)).timestamp() * 1000]
            old = [e for e in events if e["t"] < (later - timedelta(days=9)).timestamp() * 1000 and e in expected]
            revised, deleted = recent[0], recent[1]
            usgs.events[revised["id"]] = dict(revised, mag=6.1)
            del usgs.events[deleted["id"]]
            usgs.events[new["id"]] = new
            m2 = self.run_at(later, usgs, out)
            rows = {}
            for info in m2["months"].values():
                with open(os.path.join(out, info["file"])) as f:
                    for r in json.load(f):
                        rows[r[0]] = r
            self.assertIn("ev9001", rows)                                      # new event appended
            self.assertEqual(rows[revised["id"]][5], 6.1)                      # revision applied
            self.assertNotIn(deleted["id"], rows)                              # deletion applied
            for e in old:                                                      # untouched history stays
                self.assertIn(e["id"], rows)
            self.assertEqual(m2["count"], len(rows))

    def test_no_new_data_keeps_files(self):
        events = [make_event(i, NOW - timedelta(days=i % 20)) for i in range(50)]
        usgs = FakeUSGS(events)
        with tempfile.TemporaryDirectory() as out:
            self.run_at(NOW, usgs, out, days=30)
            files = {n: os.path.getmtime(os.path.join(out, n)) for n in os.listdir(out) if n != "manifest.json"}
            self.run_at(NOW + timedelta(hours=6), usgs, out)
            for n, t in files.items():
                self.assertEqual(os.path.getmtime(os.path.join(out, n)), t)    # unchanged months are not rewritten


if __name__ == "__main__":
    unittest.main()
