"""Domain logic: shape wa.de's official RSS feeds and article pages
into compact dicts (stdlib only).

Data source: the official Westfälischer Anzeiger (wa.de) RSS
feeds (no key, no login) — main feed https://www.wa.de/rssfeed.rdf
(40 items, newest first, channel title "wa.de - wa.de") and
the twelve section feeds https://www.wa.de/<section>/rssfeed.rdf
(politik, lokales, sport, nordrhein-westfalen, deutschland,
welt, wirtschaft, stars-tv, verbraucher, leben, hamm — 40
items each — and kultur, 20 items) — plus article pages,
whose full text comes from the server-rendered <article>
paragraphs (verified live 2026-12-13: a Politik article
yields 8 body paragraphs, a Lokales/Bergkamen article 6).

Honest limitations (verified live 2026-12-13):
- The feeds carry NO <category> tags — the section is derived
  from the link path (/politik/, /lokales/, ...), and the
  city from the second segment of /lokales/<city>/ links
  (boenen, drensteinfurt, bergkamen, welver, werne, ...) or
  the Hamm district of /hamm/<district>-ort<id>/ links.
- Feed items DO carry an author (dc:creator, on 24 of the 40
  main-feed items) and an image (media:thumbnail, 1280x720,
  on all 40) — both are exposed on the item.
- Many plausible section slugs are NOT sections: /bvb/,
  /schalke/, /polizei/, /wissen/, /auto/, /reise/,
  /gesundheit/, /karriere/, /soest/, /ahlen/, /bergkamen/
  and more return HTTP 200 but carry the main feed verbatim
  (same 40 items) — they are not exposed as sections.
- Article pages carry ONE JSON-LD block of type WebPage whose
  mainEntity is a NewsArticle (headline, description,
  datePublished, author, isAccessibleForFree) — there is NO
  articleBody, so the body is read from the <article>
  paragraphs. The chrome paragraphs are dropped: the
  "Von: ..." byline (kept as the author), the merged header
  paragraph of local articles ("<headline>Erstellt: vor ...
  Von: <author>"), and the "KommentareDruckenRegistrierung
  nötigTeilen..." share-widget blob (merged into a <p>
  together with the image caption and the lede — the whole
  paragraph is dropped; the teaser comes from the JSON-LD
  description instead).
- Registration wall (verified live 2026-12-13): local
  articles carry a regWall badge and
  isAccessibleForFree=false. Some still carry the full body
  in the server-rendered HTML (Bergkamen sample: 6 body
  paragraphs — returned with paywalled=true as the
  published sample); others carry only the lede paragraph
  merged with the share-widget blob (Bönen gallery sample —
  after filtering no body remains, so the tool returns
  paywalled=true with the teaser only). National/section
  articles sampled are free (isAccessibleForFree=true).
  A page with no usable body and no wall signal raises
  ValueError, never a fabricated paywall claim.
- No video pages were found in any feed (all sampled links
  end in .html) — there is no video branch.
- Fixture hygiene: the recorded article pages contain the
  site's own public Braze API key (brazeConf apiKey) — it
  was replaced with REDACTED in the fixtures; no test
  depends on it.
"""
from __future__ import annotations

import html
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

BASE = "https://www.wa.de"
MAIN_FEED = f"{BASE}/rssfeed.rdf"
SECTION_FEEDS = {
    "politik": f"{BASE}/politik/rssfeed.rdf",
    "lokales": f"{BASE}/lokales/rssfeed.rdf",
    "sport": f"{BASE}/sport/rssfeed.rdf",
    "nordrhein-westfalen": f"{BASE}/nordrhein-westfalen/rssfeed.rdf",
    "deutschland": f"{BASE}/deutschland/rssfeed.rdf",
    "welt": f"{BASE}/welt/rssfeed.rdf",
    "wirtschaft": f"{BASE}/wirtschaft/rssfeed.rdf",
    "stars-tv": f"{BASE}/stars-tv/rssfeed.rdf",
    "verbraucher": f"{BASE}/verbraucher/rssfeed.rdf",
    "leben": f"{BASE}/leben/rssfeed.rdf",
    "hamm": f"{BASE}/hamm/rssfeed.rdf",
    "kultur": f"{BASE}/kultur/rssfeed.rdf",
}
SECTION_LABELS = {
    "politik": "Politik",
    "lokales": "Lokales",
    "sport": "Sport",
    "nordrhein-westfalen": "Nordrhein-Westfalen",
    "deutschland": "Deutschland",
    "welt": "Welt",
    "wirtschaft": "Wirtschaft",
    "stars-tv": "Stars & TV",
    "verbraucher": "Verbraucher",
    "leben": "Leben",
    "hamm": "Hamm",
    "kultur": "Kultur",
}
SECTIONS = tuple(SECTION_FEEDS)
# Feeds searched by wa_search_news / wa_by_author /
# wa_by_city: main + all twelve section feeds (13 feeds;
# the section feeds carry distinct items).
SEARCH_FEEDS = (MAIN_FEED, *SECTION_FEEDS.values())
BERLIN_TZ = ZoneInfo("Europe/Berlin")


def validate_limit(limit: int) -> int:
    """Clamp/validate the page size (feeds carry 40 items)."""
    if not 1 <= limit <= 40:
        raise ValueError(f"limit out of range: {limit} (expected 1..40)")
    return limit


def validate_section(section: str) -> str:
    """Section slug, case-insensitively: politik, lokales,
    sport, nordrhein-westfalen, deutschland, welt,
    wirtschaft, stars-tv, verbraucher, leben, hamm or
    kultur. bvb, schalke, polizei, wissen, auto, reise,
    gesundheit, karriere and city slugs are NOT sections:
    their feeds return HTTP 200 but carry the main feed
    verbatim (verified live 2026-12-13)."""
    key = (section or "").strip().casefold()
    if key not in SECTION_FEEDS:
        raise ValueError(
            "unknown section: "
            f"{section!r} (expected one of {', '.join(SECTIONS)})"
        )
    return key


_TAG_RE = re.compile(r"<[^>]+>")


def _strip_tags(raw: str) -> str:
    text = _TAG_RE.sub("", raw)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _rfc822(date_text: str) -> str | None:
    if not date_text:
        return None
    try:
        dt = parsedate_to_datetime(date_text.strip())
        if dt is None:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError, TypeError):
        return None


def _german_datetime(date_text: str) -> str | None:
    """'03.12.2026, 11:18 Uhr' or '2026-12-03 11:18' (Europe/
    Berlin) or an ISO datetime such as '2026-12-07T10:19:16Z'
    (the <time datetime> form on wa.de pages) -> UTC ISO string."""
    if not date_text:
        return None
    text = date_text.strip()
    if "T" in text:
        try:
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=BERLIN_TZ)
        return dt.astimezone(timezone.utc).isoformat()
    for fmt in ("%d.%m.%Y, %H:%M Uhr", "%Y-%m-%d %H:%M"):
        try:
            dt = datetime.strptime(text, fmt)
        except ValueError:
            continue
        return dt.replace(tzinfo=BERLIN_TZ).astimezone(timezone.utc).isoformat()
    return None


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def canonical_link(link: str) -> str:
    """Strip tracking query params from a feed link."""
    parsed = urlparse(link)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"


def _section_from_link(link: str) -> str:
    """First path segment of a wa.de article URL, e.g.
    'welt' for /welt/wie-elektrische-....html, 'kultur' for
    /kultur/elias-....html — '' when there is no segment
    (e.g. the channel's home-page link)."""
    parts = [p for p in urlparse(link).path.split("/") if p]
    if not parts:
        return ""
    return parts[0].casefold()


def _city_from_link(link: str) -> str:
    """City/place slug of a wa.de article URL: the second
    segment of /lokales/<city>/... (boenen, bergkamen, ...),
    "hamm" for /hamm/... articles, the Hamm district for
    /hamm/<district>-ort<id>/... (rhynern, pelkum, ...), and
    "" for national/section articles."""
    parts = [p for p in urlparse(link).path.split("/") if p]
    if len(parts) < 3:
        return "hamm" if parts and parts[0].casefold() == "hamm" else ""
    section = parts[0].casefold()
    second = parts[1].casefold()
    if section == "lokales":
        return second
    if section == "hamm":
        return re.sub(r"-ort\d+$", "", second)
    return ""


def compact_item(item: ET.Element) -> dict | None:
    """One RSS <item>: title, canonical link, teaser (the plain-
    text description), publish time, section (from the link
    path), author (dc:creator, "" when absent) and image_url
    (media:thumbnail, "" when absent).

    Returns None for off-site links (none seen in the feeds as
    of 2026-12-07 — all 40 sampled links are wa.de — but
    the guard stays) and for the channel's own home-page link.
    """
    link = ""
    for child in item:
        if _local(child.tag) == "link" and (child.text or "").strip():
            link = canonical_link(child.text.strip())
            break
    if not link.startswith("https://www.wa.de/"):
        return None
    if urlparse(link).path.rstrip("/") in ("", "/index.html"):
        return None
    title = ""
    description = ""
    published = None
    author = ""
    image_url = ""
    for child in item:
        name = _local(child.tag)
        if name == "title":
            title = html.unescape((child.text or "").strip())
        elif name == "description":
            description = _strip_tags(child.text or "")
        elif name == "pubDate":
            published = _rfc822(child.text or "")
        elif name == "creator":
            author = html.unescape((child.text or "").strip())
        elif name == "thumbnail":
            image_url = (child.get("url") or "").strip()
    if not title:
        title = description
    return {
        "title": title,
        "link": link,
        "description": description,
        "published": published,
        "section": _section_from_link(link),
        "city": _city_from_link(link),
        "author": author,
        "image_url": image_url,
    }


def parse_rss(xml_text: str) -> dict:
    """Parse a wa.de RSS feed into {feed_title, count, items}.
    Raises ValueError on malformed XML or a non-RSS document."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise ValueError(f"invalid RSS XML: {e}") from e
    if _local(root.tag) != "rss":
        raise ValueError("unexpected feed shape: no <rss> element")
    channel = root.find("channel")
    if channel is None:
        raise ValueError("unexpected feed shape: no <channel> element")
    title_elem = channel.find("title")
    feed_title = (
        html.unescape((title_elem.text or "").strip())
        if title_elem is not None
        else ""
    )
    items = []
    for item in channel.findall("item"):
        compacted = compact_item(item)
        if compacted is not None:
            items.append(compacted)
    return {
        "feed_title": feed_title,
        "count": len(items),
        "items": items,
    }


def sections_directory() -> list:
    """The sections with their official feed URLs — static (the
    feeds carry no category data to derive this from live)."""
    return [
        {
            "slug": slug,
            "label": SECTION_LABELS[slug],
            "feed": SECTION_FEEDS[slug],
        }
        for slug in SECTIONS
    ]


_H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S | re.I)
_TIME_RE = re.compile(r'<time[^>]*datetime="([^"]+)"', re.I)
_ARTICLE_OPEN_RE = re.compile(r"<article\b[^>]*>", re.S | re.I)
_META_DESC_RE = re.compile(
    r'<meta[^>]*name="description"[^>]*content="([^"]*)"',
    re.S | re.I,
)
_META_DESC_RE2 = re.compile(
    r'<meta[^>]*content="([^"]*)"[^>]*name="description"',
    re.S | re.I,
)
_LD_JSON_RE = re.compile(
    r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',
    re.S | re.I,
)
# Paywall markers (defensive — none seen on any sampled
# article: no "WA+" marker and no dataLayer
# "isPaywallContent" flag on either sampled page). The bare
# word "Paywall" is NOT a marker: it can appear in a
# dataLayer key name even on free pages. The primary paywall
# signal is the JSON-LD isAccessibleForFree flag (see
# _json_ld_news).
_PAYWALL_MARKERS = ('isPaywallContent":true', "WA+", "idjs-Paywall")
# The share-widget blob lives inside a <p> — it starts
# with this. On wa.de it is MERGED into the first <p>
# together with the image caption and the lede, so the
# whole paragraph is dropped (the teaser comes from the
# JSON-LD description instead).
_JS_BLOB_PREFIX = "KommentareDrucken"
# Promo paragraphs that live inside <article> on some pages
# (Ippen pattern; none seen inside wa.de's <article> blocks
# on the sampled pages, kept as a defensive filter).
_PROMO_PREFIXES = (
    "Unser Newsletter versorgt Sie",
    "Ihr Qualitäts-Ticket der",
)


def _article_block(html_text: str) -> str:
    """The <article> block, found by depth-counting <article>
    tags. Returns "" when there is no such block."""
    m = _ARTICLE_OPEN_RE.search(html_text)
    if not m:
        return ""
    start = m.start()
    depth = 0
    for mm in re.finditer(r"</?article\b", html_text[start:]):
        if mm.group(0) == "<article":
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                return html_text[start:start + mm.end()]
    return html_text[start:]


def _ssr_body(html_text: str) -> tuple[str, str, str | None]:
    """Body text from the page's <article> paragraphs, in
    document order, plus the byline author and the Stand date
    (wa.de pages carry no Stand line — the date comes from the
    JSON-LD datePublished or the <time datetime> tag, read
    in parse_article).

    Drops the chrome paragraphs: "Von: <author>" or
    "Von <author>." (kept as the author — "Von: Dieter Sell"
    at the top on one sampled page; the Kultur sample has
    no byline), the "KommentareDrucken..." share-widget
    blob (merged into the first <p> together with the caption
    and the lede — the whole paragraph is dropped) and promo
    paragraphs ("Unser Newsletter versorgt Sie jeden Abend
    ...", "Ihr Qualitäts-Ticket der ..."). De-duplicates
    identical paragraphs. Returns (body, author, published).

    Raises ValueError when no usable body paragraphs are found.
    """
    block = _article_block(html_text)
    if not block:
        raise ValueError(
            "no article text found on this page (no <article> block)"
        )
    paras: list[str] = []
    seen: set[str] = set()
    author = ""
    published = None
    for pm in re.finditer(r"<p[^>]*>(.*?)</p>", block, re.S | re.I):
        text = _strip_tags(pm.group(1))
        if not text:
            continue
        if text.startswith("Stand:"):
            parsed = _german_datetime(text[len("Stand:"):].strip())
            if parsed and not published:
                published = parsed
            continue
        if "Erstellt:" in text and "Von:" in text:
            # Merged local-article header: "<headline>Erstellt:
            # vor ... Von: <author>" — keep the author, drop it.
            if not author:
                author = text.rsplit("Von:", 1)[1].strip().rstrip(".")
            continue
        if text.startswith("Von:"):
            if not author:
                author = text[len("Von:"):].strip().rstrip(".")
            continue
        if text.startswith("Von ") and len(text) < 60:
            # "Von Gretchen Reynolds." — byline at the end.
            if not author:
                author = text[len("Von "):].strip().rstrip(".")
            continue
        if text.startswith(_JS_BLOB_PREFIX) or "function(a,b)" in text:
            continue  # share-widget blob, not article text
        if any(text.startswith(p) for p in _PROMO_PREFIXES):
            continue  # promo paragraph inside <article>, not text
        if text in seen:
            continue  # repeated paragraph
        seen.add(text)
        paras.append(text)
    body = "\n\n".join(paras).strip()
    if not body:
        raise ValueError(
            "no article text found on this page (the <article> body is "
            "empty after filtering)"
        )
    return body, author, published


def _meta_description(html_text: str) -> str:
    for rx in (_META_DESC_RE, _META_DESC_RE2):
        m = rx.search(html_text)
        if m:
            return html.unescape(m.group(1)).strip()
    return ""


def _json_ld_news(html_text: str) -> dict:
    """The NewsArticle data from the page's JSON-LD block.

    wa.de carries ONE JSON-LD block of type WebPage whose
    mainEntity is the NewsArticle (headline, description,
    datePublished, author, isAccessibleForFree — NO
    articleBody). A top-level NewsArticle block is accepted
    too, for robustness. Returns {} when no usable block
    is found. author is normalised to a plain name string
    ("" when absent — the Kultur sample carries no author
    key at all)."""
    for m in _LD_JSON_RE.finditer(html_text):
        try:
            data = json.loads(m.group(1))
        except (ValueError, TypeError):
            continue
        if not isinstance(data, dict):
            continue
        news = data
        if data.get("@type") == "WebPage":
            main = data.get("mainEntity")
            if isinstance(main, dict):
                news = main
            else:
                continue
        if news.get("@type") != "NewsArticle":
            continue
        author = news.get("author")
        name = ""
        if isinstance(author, str):
            name = author.strip()
        elif isinstance(author, dict):
            name = str(author.get("name") or "").strip()
        elif isinstance(author, list):
            for entry in author:
                if isinstance(entry, dict) and entry.get("name"):
                    name = str(entry["name"]).strip()
                    break
                if isinstance(entry, str) and entry.strip():
                    name = entry.strip()
                    break
        return {
            "headline": str(news.get("headline") or "").strip(),
            "description": str(news.get("description") or "").strip(),
            "datePublished": str(news.get("datePublished") or "").strip(),
            "author": name,
            "isAccessibleForFree": news.get("isAccessibleForFree"),
        }
    return {}


def parse_article(html_text: str, url: str = "") -> dict:
    """Extract the article from a wa.de page.

    The body comes from the <article> paragraphs (the Von
    byline, the share-widget blob — merged into the first
    <p> with the caption and lede, so the whole paragraph is
    dropped — and promo paragraphs are filtered out); the
    headline, teaser, date and author come from the JSON-LD
    NewsArticle (mainEntity of the WebPage block), falling
    back to the <h1>, the meta description, the <time
    datetime> tag and the Von line. Returns {title,
    description, body, author, published, section,
    word_count, teaser_only, kind, paywalled}. Raises
    ValueError when no usable text is found and the page
    shows no paywall signal. A paywalled page (marker or
    isAccessibleForFree=false + empty body) returns
    paywalled=true with the teaser only, never fabricated
    text; a flagged page that still carries body text
    returns that text as the free sample (teaser_only=true).
    """
    ld = _json_ld_news(html_text)
    free = ld.get("isAccessibleForFree")
    article_html = _article_block(html_text) or html_text
    h1 = _H1_RE.search(article_html)
    title = ld.get("headline") or (_strip_tags(h1.group(1)) if h1 else "")
    if not title:
        title_match = re.search(
            r"<title[^>]*>(.*?)</title>", html_text, re.S | re.I
        )
        if title_match:
            title = _strip_tags(title_match.group(1))
            title = re.sub(r"\s*\|\s*wa\.de.*$", "", title)
    try:
        body, author, published = _ssr_body(html_text)
    except ValueError:
        if free is False or any(m in html_text for m in _PAYWALL_MARKERS):
            teaser = ld.get("description") or _meta_description(html_text)
            return {
                "title": title,
                "description": teaser,
                "body": "",
                "author": ld.get("author") or "",
                "published": (
                    _german_datetime(ld.get("datePublished") or "")
                    if ld.get("datePublished")
                    else None
                ),
                "section": _section_from_link(url),
                "city": _city_from_link(url),
                "word_count": 0,
                "teaser_only": True,
                "kind": "article",
                "paywalled": True,
            }
        raise
    if not published:
        if ld.get("datePublished"):
            published = _german_datetime(ld["datePublished"])
        if not published:
            time_m = _TIME_RE.search(article_html) or _TIME_RE.search(html_text)
            if time_m:
                published = _german_datetime(time_m.group(1)) or _rfc822(
                    time_m.group(1)
                )
    if not author:
        author = ld.get("author") or ""
    # The teaser is the JSON-LD description (the lede paragraph
    # is dropped together with the share-widget blob it is
    # merged into); fall back to the meta description, then
    # the first body paragraph.
    description = (
        ld.get("description")
        or _meta_description(html_text)
        or (body.split("\n\n", 1)[0] if body else "")
    )
    paywalled = free is False
    return {
        "title": title,
        "description": description,
        "body": body,
        "author": author,
        "published": published,
        "section": _section_from_link(url),
        "city": _city_from_link(url),
        "word_count": len(body.split()),
        "teaser_only": paywalled,
        "kind": "article",
        "paywalled": paywalled,
    }


def search_items(items: list, query: str) -> list:
    """Case-insensitive substring match over title + description
    + section + city + author."""
    q = (query or "").strip().casefold()
    if not q:
        raise ValueError("query must not be empty")
    return [
        it for it in items
        if q in (it.get("title") or "").casefold()
        or q in (it.get("description") or "").casefold()
        or q in (it.get("section") or "").casefold()
        or q in (it.get("city") or "").casefold()
        or q in (it.get("author") or "").casefold()
    ]


def filter_by_author(items: list, author: str) -> list:
    """Case-insensitive substring match over the dc:creator
    author field."""
    q = (author or "").strip().casefold()
    if not q:
        raise ValueError("author must not be empty")
    return [
        it for it in items
        if q in (it.get("author") or "").casefold()
    ]


def filter_by_city(items: list, city: str) -> list:
    """Case-insensitive match over the city slug derived from
    the link path (boenen, bergkamen, drensteinfurt, hamm,
    rhynern, ...). "hamm" also matches Hamm-district items."""
    q = (city or "").strip().casefold()
    if not q:
        raise ValueError("city must not be empty")
    out = []
    for it in items:
        c = (it.get("city") or "").casefold()
        if q in c or (q == "hamm" and (it.get("section") or "") == "hamm"):
            out.append(it)
    return out


def dedupe_sort(items: list) -> list:
    """De-duplicate by canonical link, newest first (empty publish
    time sorts last)."""
    seen: dict[str, dict] = {}
    order: list[dict] = []
    for it in items:
        if it["link"] not in seen:
            seen[it["link"]] = it
            order.append(it)
    order.sort(key=lambda it: it.get("published") or "", reverse=True)
    return order
