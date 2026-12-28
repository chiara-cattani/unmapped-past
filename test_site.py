import hashlib
import json
import re
import tempfile
import unittest
import urllib.parse
from pathlib import Path

import build_site

SITE = Path(build_site.SITE)
DATA = json.loads((SITE / "cases.json").read_text(encoding="utf-8"))
REQUIRED = ["id", "slug", "title", "place", "status", "status_note", "forum", "summary", "images",
            "envelope", "questions", "clues", "steps", "rejected", "open", "hints", "evidence", "log"]
PRIVATE_WORD_HASHES = {"4603f221898a365d", "7e68460cbff7d6cb", "c5ba4f844dc2bbf8", "f192b4920001d2c7",
                       "388b8b9ed08c86a3", "f157a01345f243e5"}
IMAGES_PRESENT = all((SITE / "img" / im["file"]).exists() for c in DATA["cases"] for im in c["images"])


class DataTests(unittest.TestCase):
    def test_every_text_is_translated(self):
        missing = []

        def walk(o, key=None):
            if isinstance(o, str):
                if o and not o.startswith("http") and key not in build_site.KEEP and o != DATA["site"]["name"]:
                    missing.extend((l, o) for l, texts in build_site.CONTENT.items() if not texts.get(o))
            elif isinstance(o, dict):
                for k, v in o.items():
                    if k not in build_site.KEEP:
                        walk(v, k)
            elif isinstance(o, list):
                for v in o:
                    walk(v, key)
        walk(DATA)
        self.assertEqual(missing, [], "add these to site/nl.json or site/it.json")

    def test_case_fields_and_unique_ids(self):
        ids = [c["id"] for c in DATA["cases"]]
        slugs = [c["slug"] for c in DATA["cases"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(slugs), len(set(slugs)))
        for c in DATA["cases"]:
            for k in REQUIRED:
                self.assertIn(k, c, f"{c.get('id')} missing {k}")
            self.assertIn(c["status"], build_site.STATUS_LABEL)
            for key, _ in build_site.SLOTS:
                self.assertIn(c["envelope"][key]["state"], build_site.STATE_LABEL)
            for q in c["questions"]:
                for o in q["options"]:
                    self.assertIn(o["verdict"], build_site.VERDICT_LABEL)

    def test_no_case_is_solved_without_review_record(self):
        # Project rule: never call a case solved without independent human review.
        for c in DATA["cases"]:
            if c["status"] == "confirmed":
                self.assertTrue(c.get("reviewed_by"), f"{c['id']} confirmed without reviewed_by")
                self.assertTrue(c["reviewed_by"]["date"] and c["reviewed_by"]["text"], c["id"])

    def test_every_image_has_credit_source_and_safe_name(self):
        for c in DATA["cases"]:
            self.assertTrue(c["images"], c["id"])
            for im in c["images"]:
                for k in ("file", "caption", "credit", "source"):
                    self.assertTrue(im.get(k), f"{c['id']} image missing {k}")
                self.assertTrue(im["source"].startswith("https://"))
                for p in im.get("pins", []):
                    self.assertTrue(0 <= p["x"] <= 100 and 0 <= p["y"] <= 100)

    def test_no_personal_data_in_content(self):
        text = (SITE / "cases.json").read_text(encoding="utf-8").lower()
        self.assertNotIn("gmail", text)
        self.assertIsNone(re.search(r"[\w.]+@[\w.]+\.\w+", text))
        # Owner decision 2026-12-18: names and faces in historical images may be shown; we still never
        # write private names into our own text, and no contact data may appear.
        # The words are stored as hashes so this public file does not itself publish them.
        words = {hashlib.sha256(w.encode()).hexdigest()[:16] for w in re.findall(r"[a-z]+", text)}
        self.assertFalse(words & PRIVATE_WORD_HASHES)


@unittest.skipUnless(IMAGES_PRESENT, "site/img is missing")
class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = build_site.build(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_pages_exist(self):
        names = ["index.html", "method.html", "help.html", "toolkit.html", "data/cases.json", "data/sources.csv", "style.css", "game.js"] + [f"{c['slug']}.html" for c in DATA["cases"]]
        for name in names:
            self.assertTrue((self.out / name).exists(), name)

    def test_images_are_local_and_present(self):
        for p in self.out.glob("*.html"):
            text = p.read_text(encoding="utf-8")
            for src in re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', text):
                self.assertTrue(src.startswith("img/"), f"{p.name}: remote or odd image {src}")
                self.assertTrue((self.out / src).exists(), f"{p.name}: missing {src}")
            for alt in re.findall(r'<img\b[^>]*\balt="([^"]*)"', text):
                pass
            self.assertNotRegex(text, r"url\(\s*['\"]?https?:", p.name)
            self.assertNotRegex(text, r"<script[^>]+src=\"https?:", p.name)

    def test_banner_and_rights_note(self):
        for p in self.out.glob("*.html"):
            text = p.read_text(encoding="utf-8")
            self.assertIn("Work in progress", text, p.name)
            self.assertIn("take it down", text, p.name)

    def test_every_exhibit_shows_credit_and_source(self):
        for c in DATA["cases"]:
            text = (self.out / f"{c['slug']}.html").read_text(encoding="utf-8")
            gallery = text.split('<div class="gallery">')[1].split("The Solution Envelope")[0]
            self.assertEqual(gallery.count("Credit:"), len(c["images"]), c["id"])

    def test_every_case_has_an_evidence_board_with_valid_links(self):
        for c in DATA["cases"]:
            b = build_site.full_board(c)
            ids = {n["id"] for n in b["nodes"]}
            files = {im["file"] for im in c["images"]}
            self.assertEqual(len(ids), len(b["nodes"]), c["id"])
            for n in b["nodes"]:
                self.assertIn(n["kind"], ("photo", "note", "missing", "ruled", "paper"))
                self.assertIn(n["state"], ("known", "likely", "missing"))
                self.assertTrue(0 <= n["x"] <= 100 and 0 <= n["y"] <= 100, f"{c['id']} {n['id']}")
                if n["kind"] == "photo":
                    self.assertIn(n["image"], files)
            on_board = [n["image"] for n in b["nodes"] if n["kind"] == "photo"]
            self.assertEqual(sorted(on_board), sorted(files), f"{c['id']}: every exhibit must be on the board, once")
            linked = {i for lk in b["links"] for i in (lk["a"], lk["b"])}
            if len(b["nodes"]) > 1:
                self.assertEqual(ids - linked, set(), f"{c['id']}: cards without a thread")
            for lk in b["links"]:
                self.assertIn(lk["a"], ids)
                self.assertIn(lk["b"], ids)
                self.assertIn(lk.get("style", "solid"), ("solid", "dashed", "missing"))
            text = (self.out / f"{c['slug']}.html").read_text(encoding="utf-8")
            self.assertIn("The Evidence Board", text)
            self.assertEqual(text.count('class="string '), len(b["links"]) + 3, c["id"])  # +3 legend strokes

    def test_every_source_is_a_visible_proof(self):
        """A source is shown as a picture, or as written proof on the board and among the exhibits."""
        general = {"https://reliwiki.nl", "https://www.molendatabase.nl"}   # search sites, no proof of a place
        norm = lambda s: urllib.parse.unquote(s).rstrip("/")
        for c in DATA["cases"]:
            pictures = {norm(im["source"]) for im in c["images"]} | {norm(c["forum"])}
            on_board = {u for n in build_site.full_board(c)["nodes"] for u in n.get("urls", [])}
            papers = build_site.papers_html(c)
            for e in c["evidence"]:
                if norm(e["url"]) in pictures or norm(e["url"]) in general:
                    continue
                self.assertIn(e["url"], on_board, f"{c['id']}: source not on the board")
                self.assertIn(build_site.E(e["url"]), papers, c["id"])

    def test_assets_are_versioned_and_strings_never_render_black(self):
        text = (self.out / "index.html").read_text(encoding="utf-8")
        self.assertRegex(text, r'style\.css\?v=[0-9a-f]{10}')
        self.assertRegex(text, r'game\.js\?v=[0-9a-f]{10}')
        for c in DATA["cases"]:
            page = (self.out / f"{c['slug']}.html").read_text(encoding="utf-8")
            for path in re.findall(r'<path class="string [^>]*>', page):
                self.assertIn('fill="none"', path)  # without CSS an SVG path would fill black
                self.assertIn("stroke=", path)

    def test_escaping(self):
        data = json.loads(json.dumps(DATA))
        data["cases"][0]["title"] = "<script>alert(1)</script>"
        html_text = build_site.case_page(data["cases"][0], data)
        self.assertNotIn("<script>alert(1)</script>", html_text)

    def test_translated_pages_and_language_links(self):
        for p in self.out.glob("*.html"):
            for lang, banner, removal in (("en", "Work in progress", "take it down"), ("nl", "Werk in uitvoering", "halen we het weg"),
                                          ("it", "Lavori in corso", "la toglieremo")):
                f = self.out / build_site.sub(lang) / p.name
                self.assertTrue(f.exists(), f)
                text = f.read_text(encoding="utf-8")
                self.assertIn(f'<html lang="{lang}">', text)
                for other in build_site.LANGS:
                    self.assertIn(f'rel="alternate" hreflang="{other}"', text)
                    if other != lang:
                        href = re.search(f'<a class="lang" href="([^"]+)" hreflang="{other}"', text).group(1)
                        self.assertTrue((f.parent / href).exists(), f"{f}: {href}")
                self.assertIn(banner, text, f)
                self.assertIn(removal, text, f)
                self.assertIn('style.css' if lang == "en" else 'href="../style.css', text)
        self.assertEqual(build_site.MISSING, set(), "interface text without translation")

    def test_review_requests_are_visible_and_not_called_solved(self):
        for c in DATA["cases"]:
            if c["status"] == "confirmed":
                self.assertIn("review done", (self.out / f"{c['slug']}.html").read_text(encoding="utf-8"), c["id"])
            if c.get("review"):
                self.assertNotEqual(c["status"], "confirmed", c["id"])
                self.assertIn("Waiting for confirmation", (self.out / f"{c['slug']}.html").read_text(encoding="utf-8"))
                self.assertIn("In attesa di conferma", (self.out / "it" / f"{c['slug']}.html").read_text(encoding="utf-8"))

    def test_letters_are_shown_on_their_case(self):
        for c in DATA["cases"]:
            for l in c.get("letters", []):
                self.assertTrue(l["from"] and l["date"] and l["text"], c["id"])
                self.assertIn("class='letter'", (self.out / f"{c['slug']}.html").read_text(encoding="utf-8"), c["id"])

    def test_solved_cases_link_to_the_place_today(self):
        for c in DATA["cases"]:
            text = (self.out / f"{c['slug']}.html").read_text(encoding="utf-8")
            # "no_streetview": Street View does not reach the place (a courtyard, for example).
            expected = c["status"] == "confirmed" and not c.get("no_streetview")
            self.assertEqual("map_action=pano" in text, expected, c["id"])
            if expected:
                s = c["streetview"]
                self.assertLess(abs(s["lat"] - c["map"]["lat"]) + abs(s["lon"] - c["map"]["lon"]), 0.002, c["id"])

    def test_author_about_page_and_sitemap(self):
        about = (self.out / "about.html").read_text(encoding="utf-8")
        self.assertIn("Chiara Cattani", about)
        self.assertIn('"@type": "Person"', about)
        for p in self.out.glob("*.html"):
            self.assertIn('<meta name="author" content="Chiara Cattani">', p.read_text(encoding="utf-8"), p.name)
        sitemap = (self.out / "sitemap.xml").read_text(encoding="utf-8")
        for p in self.out.glob("*.html"):
            name = "" if p.name == "index.html" else p.name
            self.assertIn(f"<loc>{DATA['site']['base_url']}{name}</loc>", sitemap)
            for lang in ("nl/", "it/"):
                self.assertIn(f"<loc>{DATA['site']['base_url']}{lang}{name}</loc>", sitemap)

    def test_index_counts_honest(self):
        text = (self.out / "index.html").read_text(encoding="utf-8")
        n_conf = sum(1 for c in DATA["cases"] if c["status"] == "confirmed")
        self.assertIn(f"<b>{n_conf}</b><span>solved</span>", text)

    def test_home_page_map(self):
        prov = json.loads((build_site.SITE / "nl_map.json").read_text(encoding="utf-8"))["provinces"]
        text = (self.out / "index.html").read_text(encoding="utf-8")
        board = text.split('class="mapboard"')[1].split("The Case Board")[0]
        for c in DATA["cases"]:
            self.assertIn(f'href="{c["slug"]}.html"', board, c["id"])  # every case is on the map or around it
            m = c.get("map")
            if c["status"] == "open":
                self.assertTrue(m is None or m.get("guess"), f"{c['id']}: an open case can only have a guess")
            elif c["status"] != "rejected":
                self.assertIsNotNone(m, f"{c['id']}: no place on the map")
                self.assertFalse(m.get("guess"), c["id"])
            if m:
                found = build_site.province_of(m["lat"], m["lon"], prov)
                self.assertIsNotNone(found, f"{c['id']}: the pin is not on land")
                named = [n for n in prov if re.search(rf"\b{n}\b", c["place"])]
                if named:
                    self.assertIn(found, named, c["id"])
        for lang in ("nl", "it"):
            self.assertEqual((self.out / lang / "index.html").read_text(encoding="utf-8").count('class="mpin'), text.count('class="mpin'))

    def test_no_original_scans_published(self):
        for p in (self.out / "img").glob("*"):
            self.assertNotIn("original", p.name.lower())


if __name__ == "__main__":
    unittest.main()
