"""Offline tests — parse the recorded wa.de fixtures only,
no network.

Run:  pytest tests/test_domain.py -v
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from wa_mcp import domain as dom

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"


def _read(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


class TestParseRss(unittest.TestCase):
    def setUp(self):
        self.feed = dom.parse_rss(_read("feed.xml"))
        self.items = self.feed["items"]

    def test_feed_shape(self):
        self.assertEqual(self.feed["count"], 40)
        self.assertEqual(len(self.items), 40)
        self.assertEqual(self.feed["feed_title"], "wa.de - wa.de")

    def test_first_item_fields(self):
        first = self.items[0]
        self.assertTrue(first["title"].startswith("Dobrindt schiebt"))
        self.assertEqual(
            first["link"],
            "https://www.wa.de/politik/geas-asylreform-deutschland-"
            "schiebt-nach-italien-ab-zr-94636209.html",
        )
        self.assertTrue(first["description"].startswith("Deutschland nutzt"))
        self.assertEqual(first["published"], "2026-12-13T10:20:22+00:00")
        self.assertEqual(first["section"], "politik")
        self.assertEqual(first["city"], "")
        self.assertEqual(first["author"], "Katja Thorwarth")
        self.assertTrue(first["image_url"].startswith(
            "https://www.wa.de/assets/images/"))

    def test_authors_and_images(self):
        # 24 of 40 items carry a dc:creator; all 40 carry a
        # media:thumbnail image.
        self.assertEqual(sum(1 for i in self.items if i["author"]), 24)
        self.assertEqual(sum(1 for i in self.items if i["image_url"]), 40)

    def test_descriptions_never_empty(self):
        self.assertTrue(all(i["description"] for i in self.items))

    def test_section_from_link_path(self):
        counts = {}
        for i in self.items:
            counts[i["section"]] = counts.get(i["section"], 0) + 1
        self.assertEqual(counts.get("stars-tv"), 9)
        self.assertEqual(counts.get("verbraucher"), 8)
        self.assertEqual(counts.get("wirtschaft"), 7)
        self.assertEqual(counts.get("politik"), 3)
        self.assertEqual(counts.get("lokales"), 2)
        self.assertEqual(counts.get("nordrhein-westfalen"), 2)

    def test_no_offsite_links(self):
        self.assertTrue(all(
            i["link"].startswith("https://www.wa.de/")
            for i in self.items
        ))

    def test_no_query_params_in_links(self):
        self.assertTrue(all("?" not in i["link"] for i in self.items))

    def test_dedupe_sort_newest_first(self):
        merged = dom.dedupe_sort(self.items * 2)
        self.assertEqual(len(merged), 40)
        pubs = [i["published"] for i in merged]
        self.assertEqual(pubs, sorted(pubs, reverse=True))

    def test_invalid_xml(self):
        with self.assertRaises(ValueError):
            dom.parse_rss("<not xml")


class TestSectionFeeds(unittest.TestCase):
    def test_politik_feed(self):
        feed = dom.parse_rss(_read("feed-politik.xml"))
        self.assertEqual(feed["count"], 40)
        self.assertEqual(feed["feed_title"], "wa.de - Politik")
        self.assertTrue(all(i["section"] == "politik" for i in feed["items"]))

    def test_lokales_feed_cities(self):
        feed = dom.parse_rss(_read("feed-lokales.xml"))
        self.assertEqual(feed["count"], 40)
        self.assertEqual(feed["feed_title"], "wa.de - Lokales")
        self.assertTrue(all(i["section"] == "lokales" for i in feed["items"]))
        cities = {}
        for i in feed["items"]:
            cities[i["city"]] = cities.get(i["city"], 0) + 1
        self.assertEqual(cities.get("boenen"), 11)
        self.assertEqual(cities.get("drensteinfurt"), 10)
        self.assertEqual(cities.get("bergkamen"), 10)
        self.assertEqual(cities.get("welver"), 5)
        self.assertEqual(cities.get("werne"), 4)


class TestValidation(unittest.TestCase):
    def test_validate_limit(self):
        self.assertEqual(dom.validate_limit(10), 10)
        self.assertEqual(dom.validate_limit(40), 40)
        with self.assertRaises(ValueError):
            dom.validate_limit(0)
        with self.assertRaises(ValueError):
            dom.validate_limit(41)

    def test_validate_section(self):
        self.assertEqual(dom.validate_section("Politik"), "politik")
        self.assertEqual(dom.validate_section("HAMM"), "hamm")
        self.assertEqual(dom.validate_section("stars-tv"), "stars-tv")
        with self.assertRaises(ValueError):
            dom.validate_section("hamburg")
        # bvb, schalke, polizei, wissen, auto and city slugs
        # are NOT sections: their feeds return HTTP 200 but
        # carry the main feed verbatim (verified 2026-12-13).
        for slug in ("bvb", "schalke", "polizei", "wissen",
                     "auto", "soest", "bergkamen"):
            with self.assertRaises(ValueError):
                dom.validate_section(slug)


class TestSearch(unittest.TestCase):
    def setUp(self):
        self.items = dom.parse_rss(_read("feed.xml"))["items"]

    def test_search_title(self):
        found = dom.search_items(self.items, "Weihnacht")
        self.assertEqual(len(found), 5)

    def test_search_section(self):
        found = dom.search_items(self.items, "politik")
        self.assertEqual(len(found), 3)

    def test_search_empty_query(self):
        with self.assertRaises(ValueError):
            dom.search_items(self.items, "  ")


class TestFilterByAuthor(unittest.TestCase):
    def setUp(self):
        self.items = dom.parse_rss(_read("feed.xml"))["items"]

    def test_by_author(self):
        found = dom.filter_by_author(self.items, "Katja Thorwarth")
        self.assertGreaterEqual(len(found), 1)
        self.assertTrue(all(
            "katja thorwarth" in i["author"].casefold() for i in found
        ))

    def test_by_author_case_insensitive(self):
        found = dom.filter_by_author(self.items, "katja")
        self.assertGreaterEqual(len(found), 1)

    def test_by_author_no_match(self):
        self.assertEqual(dom.filter_by_author(self.items, "Niemand"), [])

    def test_by_author_empty(self):
        with self.assertRaises(ValueError):
            dom.filter_by_author(self.items, "  ")


class TestFilterByCity(unittest.TestCase):
    def setUp(self):
        self.items = dom.parse_rss(_read("feed-lokales.xml"))["items"]

    def test_by_city(self):
        self.assertEqual(len(dom.filter_by_city(self.items, "bergkamen")), 10)
        self.assertEqual(len(dom.filter_by_city(self.items, "Boenen")), 11)

    def test_by_city_no_match(self):
        self.assertEqual(dom.filter_by_city(self.items, "dortmund"), [])

    def test_by_city_empty(self):
        with self.assertRaises(ValueError):
            dom.filter_by_city(self.items, "  ")

    def test_city_from_link(self):
        self.assertEqual(
            dom._city_from_link(
                "https://www.wa.de/hamm/rhynern-ort370524/x-1.html"),
            "rhynern",
        )
        self.assertEqual(
            dom._city_from_link("https://www.wa.de/hamm/x-1.html"), "hamm")
        self.assertEqual(
            dom._city_from_link("https://www.wa.de/politik/x-1.html"), "")


class TestSectionsDirectory(unittest.TestCase):
    def test_directory(self):
        entries = dom.sections_directory()
        self.assertEqual(len(entries), 12)
        slugs = [e["slug"] for e in entries]
        self.assertEqual(
            slugs,
            ["politik", "lokales", "sport", "nordrhein-westfalen",
             "deutschland", "welt", "wirtschaft", "stars-tv",
             "verbraucher", "leben", "hamm", "kultur"],
        )
        self.assertTrue(all(
            e["feed"].startswith("https://www.wa.de/")
            and e["feed"].endswith("/rssfeed.rdf")
            for e in entries
        ))


class TestJsonLd(unittest.TestCase):
    def test_webpage_main_entity_free(self):
        ld = dom._json_ld_news(_read("article-politik.html"))
        self.assertTrue(ld["headline"].startswith("GEAS-Verschärfung"))
        self.assertEqual(ld["author"], "Katja Thorwarth")
        self.assertEqual(ld["datePublished"], "2026-12-13T10:20:22Z")
        self.assertTrue(ld["isAccessibleForFree"])

    def test_webpage_main_entity_regwall(self):
        ld = dom._json_ld_news(_read("article-lokales.html"))
        self.assertEqual(ld["author"], "Sara Akdogan")
        self.assertFalse(ld["isAccessibleForFree"])


class TestParseArticle(unittest.TestCase):
    def test_politik_free_piece(self):
        art = dom.parse_article(
            _read("article-politik.html"),
            "https://www.wa.de/politik/geas-asylreform-deutschland-"
            "schiebt-nach-italien-ab-zr-94636209.html",
        )
        self.assertTrue(art["title"].startswith("GEAS-Verschärfung"))
        self.assertEqual(art["word_count"], 461)
        self.assertEqual(art["body"].count("\n\n") + 1, 8)
        self.assertTrue(art["body"].startswith("Rom – Italiens"))
        self.assertNotIn("KommentareDrucken", art["body"])
        self.assertNotIn("Von: Katja", art["body"])
        self.assertEqual(art["author"], "Katja Thorwarth")
        self.assertEqual(art["kind"], "article")
        self.assertFalse(art["teaser_only"])
        self.assertFalse(art["paywalled"])
        self.assertEqual(art["published"], "2026-12-13T10:20:22+00:00")
        self.assertEqual(art["section"], "politik")
        self.assertEqual(art["city"], "")

    def test_lokales_regwall_with_sample(self):
        # Registration-walled (isAccessibleForFree=false) but
        # the full body is in the SSR HTML — returned as the
        # published sample, paywalled=true. The merged header
        # paragraph ("<headline>Erstellt: ... Von: ...") and
        # the share-widget blob are filtered out.
        art = dom.parse_article(
            _read("article-lokales.html"),
            "https://www.wa.de/lokales/bergkamen/die-hundewiese-"
            "94634838.html",
        )
        self.assertTrue(art["title"].startswith("Geschlossen wegen Sparkurs"))
        self.assertEqual(art["word_count"], 332)
        self.assertEqual(art["body"].count("\n\n") + 1, 6)
        self.assertTrue(art["body"].startswith("Bergkamen – Eigentlich"))
        self.assertNotIn("KommentareDrucken", art["body"])
        self.assertNotIn("Erstellt:", art["body"])
        self.assertEqual(art["author"], "Sara Akdogan")
        self.assertTrue(art["teaser_only"])
        self.assertTrue(art["paywalled"])
        self.assertEqual(art["section"], "lokales")
        self.assertEqual(art["city"], "bergkamen")

    def test_regwall_teaser_only(self):
        # A walled Bönen piece whose only paragraphs are the
        # merged header and the blob+lede — after filtering
        # no body remains: paywalled, teaser only.
        art = dom.parse_article(
            _read("article-regwall.html"),
            "https://www.wa.de/lokales/boenen/bescheidenes-wetter-"
            "94636185.html",
        )
        self.assertTrue(art["paywalled"])
        self.assertTrue(art["teaser_only"])
        self.assertEqual(art["body"], "")
        self.assertEqual(art["word_count"], 0)
        self.assertTrue(art["description"].startswith("Trotz nasskalter"))
        self.assertEqual(art["author"], "Friedrich Kulke")
        self.assertEqual(art["city"], "boenen")

    def test_no_body_no_marker_raises(self):
        with self.assertRaises(ValueError):
            dom.parse_article("<html><body>nothing here</body></html>")


if __name__ == "__main__":
    unittest.main()
