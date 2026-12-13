"""MCP server: unofficial read-only access to wa.de, the
Westfälischer Anzeiger — the Hamm regional daily (Ippen
group) for Hamm and the Hellweg region — via its official
RSS feeds (no key, no login) and article pages (full text
from the server-rendered <article> paragraphs)."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP

from . import domain as _dom
from . import http as _http

INSTRUCTIONS = """\
Unofficial read-only MCP server for wa.de, the
Westfälischer Anzeiger — the Hamm regional daily (Ippen
group, ~91.6k sold circulation incl. its Kopfblätter,
IVW 3/2026) for Hamm, Bönen, Bergkamen, Drensteinfurt,
Werne and the Hellweg region — via its official RSS feeds
(no key, no login) and article pages. The latest news (the
main feed, 40 items, newest first), news by section
(politik, lokales, sport, nordrhein-westfalen, deutschland,
welt, wirtschaft, stars-tv, verbraucher, leben, hamm,
kultur — the twelve section feeds; kultur carries 20
items, the rest 40), news by city (the /lokales/<city>/
slug or a Hamm district), keyword search across the main +
section feeds (title + teaser + section + city + author),
news by author (the feeds' dc:creator field), the sections
directory, and full article text (the server-rendered
<article> paragraphs — a Politik article sampled 8 body
paragraphs, a Lokales/Bergkamen article 6 — with the Von
byline, the merged local-article header and the
share-widget blob filtered out; the headline, teaser, date
and author come from the page's JSON-LD NewsArticle). Feed
items carry an author (dc:creator, on 24 of the 40
main-feed items), a city slug and an image
(media:thumbnail, 1280x720, on all items); they carry no
category, so the section comes from the link path. Slugs
like bvb, schalke, polizei, wissen, auto or soest are NOT
sections — their feeds return the main feed verbatim. No
JSON-LD articleBody exists on wa.de pages. Local articles
carry a registration wall (isAccessibleForFree=false):
some still carry the full body in the HTML (returned with
paywalled=true as the published sample), others only the
lede (paywalled=true with the teaser only) — never
fabricated text. Built by Mohammad Abbasi \
(mohammad-abbasi-sh) — https://almanibama.ir · https://mabbasi.ir \
— Germany MCP factory.\
"""


_SOURCE = "wa.de"
_DISCLAIMER = "Unofficial read-only data from wa.de's public RSS feeds and article pages; verify on the site before acting on it."


def _envelope() -> dict:
    return {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source": _SOURCE,
        "disclaimer": _DISCLAIMER,
    }


def _ok(payload: dict) -> str:
    return json.dumps({**_envelope(), **payload}, ensure_ascii=False)


def _err(e: Exception) -> str:
    return _ok({"error": str(e)})


mcp = FastMCP("westfaelischer-anzeiger-mcp", instructions=INSTRUCTIONS)


def _feed_items(url: str) -> dict:
    parsed = _dom.parse_rss(_http.fetch_feed(url))
    merged = _dom.dedupe_sort(parsed["items"])
    return {
        "feed_title": parsed["feed_title"],
        "total_results": len(merged),
        "items": merged,
    }


def _feed_page(url: str, limit: int) -> dict:
    data = _feed_items(url)
    return {
        "feed_title": data["feed_title"],
        "total_results": data["total_results"],
        "count": min(limit, data["total_results"]),
        "items": data["items"][:limit],
    }


def _search_all_feeds() -> list:
    all_items: list = []
    for url in _dom.SEARCH_FEEDS:
        all_items.extend(_feed_items(url)["items"])
    return _dom.dedupe_sort(all_items)


@mcp.tool()
def wa_latest(limit: int = 10) -> str:
    """Top wa.de news (the official main RSS feed, 40 items),
    newest first. limit: 1..40 (default 10). Every item carries
    a title, a per-article link for wa_get_article, a teaser,
    the section (from the link path: politik, lokales, sport,
    nordrhein-westfalen, deutschland, welt, wirtschaft,
    stars-tv, verbraucher, leben, hamm, kultur), the city
    slug (boenen, bergkamen, hamm, ... — empty on national
    pieces), the author (dc:creator — empty on about 40% of
    the items), an image URL (media:thumbnail, 1280x720) and
    publish time. The feed carries no category."""
    try:
        lim = _dom.validate_limit(limit)
        out = _feed_page(_dom.MAIN_FEED, lim)
    except (_http.WaError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def wa_by_section(section: str, limit: int = 10) -> str:
    """Latest wa.de news from one section (the official
    section RSS feed; 40 items, kultur 20).
    section: "politik", "lokales", "sport",
    "nordrhein-westfalen", "deutschland", "welt",
    "wirtschaft", "stars-tv", "verbraucher", "leben",
    "hamm" or "kultur". bvb, schalke, polizei, wissen, auto,
    reise, gesundheit, karriere and city slugs are NOT
    sections (their feeds return HTTP 200 but carry the main
    feed verbatim).
    limit: 1..40 (default 10). Same item shape as wa_latest."""
    try:
        if not (section or "").strip():
            return _ok({"error": "section must not be empty"})
        key = _dom.validate_section(section)
        lim = _dom.validate_limit(limit)
        out = _feed_page(_dom.SECTION_FEEDS[key], lim)
        out["section"] = _dom.SECTION_LABELS[key]
    except (_http.WaError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def wa_by_city(city: str, limit: int = 10) -> str:
    """Latest wa.de news about one city/place (the city slug
    from the link path) across the official main RSS feed and
    the twelve section feeds. city: e.g. "hamm", "boenen",
    "bergkamen", "drensteinfurt", "werne", "welver" or a Hamm
    district like "rhynern" / "pelkum" (substring match,
    case-insensitive; "hamm" also matches its districts).
    limit: 1..40 (default 10). Newest first, de-duplicated
    by link. National/section pieces carry no city and
    never match."""
    try:
        if not (city or "").strip():
            return _ok({"error": "city must not be empty"})
        lim = _dom.validate_limit(limit)
        merged = _search_all_feeds()
        found = _dom.filter_by_city(merged, city.strip())
        out = {
            "city": city.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.WaError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def wa_search_news(query: str, limit: int = 10) -> str:
    """Search wa.de news by keyword (title + teaser + section
    + city + author) across the official main RSS feed and
    the twelve section feeds. query: free text, e.g. "Hamm"
    or "Weihnachtsmarkt". limit: 1..40 (default 10). Newest
    first, de-duplicated by link."""
    try:
        if not (query or "").strip():
            return _ok({"error": "query must not be empty"})
        lim = _dom.validate_limit(limit)
        merged = _search_all_feeds()
        found = _dom.search_items(merged, query.strip())
        out = {
            "query": query.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.WaError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def wa_by_author(author: str, limit: int = 10) -> str:
    """Latest wa.de news by one author (the feeds'
    dc:creator field) across the official main RSS feed and
    the twelve section feeds. author: free text, e.g.
    "Jens Kiffmeier" (substring match, case-insensitive).
    limit: 1..40 (default 10). Newest first, de-duplicated
    by link. About 40% of the feed items carry no author,
    so those never match."""
    try:
        if not (author or "").strip():
            return _ok({"error": "author must not be empty"})
        lim = _dom.validate_limit(limit)
        merged = _search_all_feeds()
        found = _dom.filter_by_author(merged, author.strip())
        out = {
            "author": author.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.WaError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def wa_sections() -> str:
    """The wa.de sections with their official RSS feed URLs
    — politik, lokales, sport, nordrhein-westfalen,
    deutschland, welt, wirtschaft, stars-tv, verbraucher,
    leben, hamm, kultur. Use wa_by_section to read one
    section's stories. (Static directory: the feeds carry
    no category data to derive this from live.)"""
    out = {
        "total_results": len(_dom.sections_directory()),
        "count": len(_dom.sections_directory()),
        "sections": _dom.sections_directory(),
    }
    return _ok(out)


@mcp.tool()
def wa_get_article(url: str) -> str:
    """Full text of one wa.de article page (the
    server-rendered <article> paragraphs — the Von byline,
    the merged local-article header and the share-widget
    blob are filtered out; the headline, teaser, date and
    author come from the page's JSON-LD NewsArticle). url: a
    wa.de article URL, e.g. from wa_latest
    (/politik/<slug>-zr-<id>.html or
    /lokales/bergkamen/<slug>-<id>.html). Returns title,
    publish time, author ("" on agency pieces without a
    byline), section, city, body text and its word count.
    wa.de pages carry no JSON-LD articleBody. Local articles
    carry a registration wall: a walled page returns
    paywalled=true with the teaser only (or the published
    sample, when the page carries one) — never fabricated
    text. Feed URLs, the home page and off-site links are
    refused. Nothing is ever fabricated."""
    try:
        if not (url or "").strip():
            return _ok({"error": "url must not be empty"})
        url = url.strip()
        article = _dom.parse_article(_http.fetch_article(url), url)
        note = ""
        if article["paywalled"]:
            note = (
                "This article is behind the wa.de registration "
                "wall: only the teaser is available, the full "
                "text is not."
                if not article["body"]
                else "This article is behind the wa.de "
                "registration wall: the body below is the "
                "published sample."
            )
        out = {
            "url": url,
            "title": article["title"],
            "author": article["author"],
            "published": article["published"],
            "section": article["section"],
            "city": article["city"],
            "kind": article["kind"],
            "teaser_only": article["teaser_only"],
            "paywalled": article["paywalled"],
            "word_count": article["word_count"],
            "body": article["body"],
            "description": article["description"],
            "note": note,
        }
    except (_http.WaError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def wa_health() -> str:
    """Check whether the wa.de RSS feed is reachable right now.

    Returns status ok (HTTP 200), blocked (HTTP 403/429 — bot wall
    or rate limit) or error, plus the HTTP status and the probed
    URL. One polite request; it does not fetch any listings."""
    return _ok(_http.health_check())


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    sys.exit(main())
