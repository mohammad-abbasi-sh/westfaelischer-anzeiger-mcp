"""Live tests — cautious requests against the real wa.de
feeds and article pages. Marked `live`; run explicitly:

    pytest tests/test_live.py -v -m live
"""
import json
import pathlib
import sys
import unittest

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from wa_mcp import server as srv


def _call(fn, *args, **kwargs):
    return json.loads(fn(*args, **kwargs))


@pytest.mark.live
class TestLive(unittest.TestCase):
    def test_latest_live(self):
        out = _call(srv.wa_latest, limit=5)
        self.assertNotIn("error", out)
        self.assertEqual(out["count"], 5)
        self.assertGreaterEqual(out["total_results"], 20)
        first = out["items"][0]
        self.assertTrue(first["link"].startswith("https://www.wa.de/"))
        self.assertTrue(first["title"])

    def test_section_live(self):
        out = _call(srv.wa_by_section, "lokales", limit=5)
        self.assertNotIn("error", out)
        self.assertEqual(out["section"], "Lokales")
        self.assertTrue(all(
            i["section"] == "lokales" for i in out["items"]))

    def test_section_invalid_live(self):
        out = _call(srv.wa_by_section, "hamburg")
        self.assertIn("error", out)

    def test_verbatim_section_rejected_live(self):
        # bvb/schalke/polizei/wissen feeds carry the main feed
        # verbatim — they are not sections.
        for slug in ("bvb", "schalke", "polizei", "wissen"):
            out = _call(srv.wa_by_section, slug)
            self.assertIn("error", out)

    def test_by_city_live(self):
        out = _call(srv.wa_by_city, "bergkamen", limit=5)
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["total_results"], 1)
        self.assertTrue(all(
            "bergkamen" in i["city"] for i in out["items"]))

    def test_search_live(self):
        out = _call(srv.wa_search_news, "Hamm", limit=5)
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["total_results"], 1)

    def test_by_author_live(self):
        latest = _call(srv.wa_latest, limit=40)
        authors = [i["author"] for i in latest["items"] if i["author"]]
        self.assertTrue(authors)
        out = _call(srv.wa_by_author, authors[0], limit=5)
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["total_results"], 1)

    def test_sections_live(self):
        out = _call(srv.wa_sections)
        self.assertEqual(out["count"], 12)
        slugs = [s["slug"] for s in out["sections"]]
        self.assertIn("hamm", slugs)
        self.assertIn("lokales", slugs)

    def test_get_article_live(self):
        latest = _call(srv.wa_latest, limit=10)
        url = latest["items"][0]["link"]
        out = _call(srv.wa_get_article, url)
        self.assertNotIn("error", out)
        self.assertTrue(out["title"])
        if not out["paywalled"]:
            self.assertGreater(out["word_count"], 50)
        self.assertNotIn("KommentareDrucken", out["body"])

    def test_health_live(self):
        out = _call(srv.wa_health)
        self.assertEqual(out["status"], "ok")
        self.assertEqual(out["http_status"], 200)


if __name__ == "__main__":
    unittest.main()
