"""Offline tests for the SEO page generator:  python -m unittest tools/test_build_seo_pages.py -v"""
import json
import os
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(__file__))
import build_seo_pages as b  # noqa: E402
import update_quakes as uq  # noqa: E402

NOW = datetime(2026, 12, 23, 10, 0, tzinfo=timezone.utc)
TS = int(NOW.timestamp())
VOID = {"meta", "link", "br", "img", "hr", "input"}


class Checker(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.errors, self.h1, self.links, self.ids = [], [], 0, [], 0

    def handle_starttag(self, tag, attrs):
        if tag == "h1":
            self.h1 += 1
        if tag == "a":
            self.links.append(dict(attrs).get("href"))
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            self.errors.append(f"unexpected </{tag}> (open: {self.stack[-3:]})")
        else:
            self.stack.pop()


def make_dataset(out):
    rows = {}
    def add(i, hours_ago, lat, lon, depth, mag, place):
        rows[f"ev{i}"] = [f"ev{i}", TS - hours_ago * 3600, lat, lon, depth, mag, place]
    add(1, 5, 40.2, 49.6, 12.0, 4.6, "10 km S of Baku <script>alert(1)</script>, Azerbaijan")   # near Baku, must be escaped
    add(2, 24 * 40, 40.6, 49.1, 30.0, 3.1, "20 km NW of Sumqayit, Azerbaijan")
    add(3, 24 * 100, 40.9, 48.6, 8.0, 5.2, "5 km E of Quba, Azerbaijan")
    add(4, 30, 38.5, 45.0, 10.0, 4.4, "16 km S of Khowy, Iran")                       # inside the box but Iranian -> not on the Azerbaijan page
    add(5, 48, 43.6, 40.1, 15.0, 4.0, "20 km SW of Sochi, Russia")                    # Caucasus page only
    add(6, 24 * 20, -20.0, -70.0, 100.0, 6.0, "far away, Chile")                       # nowhere
    uq.write_dataset(out, rows, NOW, 2.5)


class SeoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.public = cls.tmp.name
        make_dataset(os.path.join(cls.public, "data", "quakes"))
        cls.files = b.build(public_dir=cls.public)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def page(self, lang, key):
        p = os.path.join(self.public, lang, b.SLUGS[key][lang], "index.html")
        with open(p, encoding="utf-8") as f:
            return f.read()

    def test_all_ten_pages_plus_sitemap_and_robots(self):
        self.assertEqual(len(self.files), 12)
        for key in b.ORDER:
            for lang in b.LANGS:
                self.assertTrue(os.path.exists(os.path.join(self.public, lang, b.SLUGS[key][lang], "index.html")))

    def test_html_is_balanced_with_one_h1_and_head_tags(self):
        for key in b.ORDER:
            for lang in b.LANGS:
                h = self.page(lang, key)
                c = Checker(); c.feed(h)
                self.assertEqual(c.errors, [], f"{lang}/{key}")
                self.assertEqual(c.stack, [], f"{lang}/{key} unclosed {c.stack}")
                self.assertEqual(c.h1, 1, f"{lang}/{key} h1")
                self.assertIn(f'<html lang="{lang}">', h)
                self.assertIn(f'<link rel="canonical" href="{b.url(lang, key)}">', h)
                other = "az" if lang == "en" else "en"
                self.assertIn(f'hreflang="{other}" href="{b.url(other, key)}"', h)
                self.assertIn('hreflang="x-default"', h)
                title = re.search(r"<title>(.*?)</title>", h).group(1)
                desc = re.search(r'name="description" content="(.*?)"', h).group(1)
                self.assertTrue(30 < len(title) <= 75, title)
                self.assertTrue(70 < len(desc) <= 170, f"{lang}/{key} description {len(desc)}")

    def test_json_ld_parses(self):
        for key in b.ORDER:
            h = self.page("en", key)
            data = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S).group(1))
            types = [g["@type"] for g in data["@graph"]]
            self.assertIn("BreadcrumbList", types)
            self.assertIn("WebPage" if key in b.LIVE else "Article", types)

    def test_internal_links_resolve_to_generated_files(self):
        for key in b.ORDER:
            for lang in b.LANGS:
                c = Checker(); c.feed(self.page(lang, key))
                for href in c.links:
                    if href.startswith("/") and href != "/":
                        target = os.path.join(self.public, href.strip("/"), "index.html")
                        self.assertTrue(os.path.exists(target), f"{lang}/{key}: broken link {href}")

    def test_sitemap_and_robots(self):
        root = ET.parse(os.path.join(self.public, "sitemap.xml")).getroot()
        locs = [e.text for e in root.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        self.assertEqual(len(locs), 11)
        self.assertIn(b.SITE_URL + "/", locs)
        with open(os.path.join(self.public, "robots.txt")) as f:
            r = f.read()
        self.assertIn(f"Sitemap: {b.SITE_URL}/sitemap.xml", r)

    def test_live_statistics_use_the_dataset(self):
        baku = self.page("en", "baku")
        self.assertIn("10 km S of Baku", baku)
        self.assertNotIn("<script>alert(1)</script>", baku)          # place names are escaped
        self.assertIn("&lt;script&gt;", baku)
        self.assertNotIn("far away, Chile", baku)
        az = self.page("en", "azerbaijan")
        self.assertIn("Quba", az)
        self.assertNotIn("Khowy", az)                                 # Iranian event is filtered out
        cau = self.page("en", "caucasus")
        self.assertIn("Sochi", cau)

    def test_azerbaijani_numbers_use_comma_decimals(self):
        self.assertIn("4,6", self.page("az", "baku"))

    def test_rebuild_is_idempotent(self):
        before = {f: os.path.getmtime(f) for f in self.files}
        b.build(public_dir=self.public)
        for f, t in before.items():
            self.assertEqual(os.path.getmtime(f), t)


if __name__ == "__main__":
    unittest.main()
