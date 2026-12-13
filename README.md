# westfaelischer-anzeiger-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/westfaelischer-anzeiger-mcp

Unofficial **read-only** MCP server for **[wa.de](https://www.wa.de)** (Westfälischer Anzeiger) — the Hamm regional daily (Ippen group, ~91.6k sold circulation incl. its Kopfblätter Soester Anzeiger, Lüdenscheider Nachrichten and Der Patriot, IVW 3/2026), the only daily newspaper in Hamm, covering Hamm, Bönen, Bergkamen, Drensteinfurt, Werne, Welver and the Hellweg region — via its official RSS feeds (no key, no login) and article pages, whose full text comes from the server-rendered `<article>` paragraphs. Latest news, news by section and city, keyword search, news by author, the sections directory, and full article text. No key, no login.

> Built by Mohammad Abbasi as part of the "Germany MCP factory". Not affiliated with wa.de.

## For AI agents

Add to your MCP client config (stdio):

```json
{
  "mcpServers": {
    "westfaelischer-anzeiger": {
      "command": "uvx",
      "args": ["westfaelischer-anzeiger-mcp==0.1.0"]
    }
  }
}
```

Or run locally: `python -m wa_mcp.server` (needs `mcp<2`, `httpx`).

## Tools

| Tool | Description |
|------|-------------|
| `wa_latest` | Latest wa.de news (the official main RSS feed, 40 items), newest first — `limit` 1..40. Every item carries a title, a per-article link, a teaser, the section (from the link path), the city slug (boenen, bergkamen, hamm, …), the author (dc:creator — empty on about 40% of the items), an image URL (media:thumbnail, 1280x720) and publish time |
| `wa_by_section` | Latest wa.de news from one section (the official section RSS feed; 40 items, kultur 20) — `section`: `politik`, `lokales`, `sport`, `nordrhein-westfalen`, `deutschland`, `welt`, `wirtschaft`, `stars-tv`, `verbraucher`, `leben`, `hamm` or `kultur`; `limit` 1..40. bvb, schalke, polizei, wissen, auto, reise, gesundheit, karriere and city slugs are NOT sections (their feeds return HTTP 200 but carry the main feed verbatim) |
| `wa_by_city` | Latest wa.de news about one city/place (the city slug from the link path) across the main + section feeds — `city` (e.g. "hamm", "boenen", "bergkamen", "drensteinfurt" or a Hamm district like "rhynern"; substring match, case-insensitive), `limit` 1..40 |
| `wa_search_news` | Search wa.de news by keyword (title + teaser + section + city + author) across the official main RSS feed and the twelve section feeds — `query` (e.g. "Hamm" or "Weihnachtsmarkt"), `limit` 1..40. Newest first, de-duplicated by link |
| `wa_by_author` | Latest wa.de news by one author (the feeds' dc:creator field) across the main + section feeds — `author` (e.g. "Jens Kiffmeier", substring match, case-insensitive), `limit` 1..40. About 40% of the feed items carry no author, so those never match |
| `wa_sections` | The wa.de sections with their official RSS feed URLs — politik, lokales, sport, nordrhein-westfalen, deutschland, welt, wirtschaft, stars-tv, verbraucher, leben, hamm, kultur |
| `wa_get_article` | Full text of one wa.de article page (the server-rendered `<article>` paragraphs) — `url`: a wa.de article URL (/politik/<slug>-zr-<id>.html, /lokales/bergkamen/<slug>-<id>.html). Returns title, publish time, author, section, city, body text and word count. Local articles carry a registration wall: a walled page returns `paywalled: true` with the teaser only (or the published sample, when the page carries one). Feed URLs, the home page and off-site links are refused |
| `wa_health` | Reachability probe (ok / blocked / error) — one polite request |

Example output (`wa_latest`, `limit` 1):

```json
{"feed_title": "wa.de - wa.de", "total_results": 40, "count": 1,
 "items": [
  {"title": "Dobrindt schiebt syrischen Geflüchteten nach Italien ab: \u201eaus dem neuen Leben und der Integration gerissen\u201c",
   "link": "https://www.wa.de/politik/geas-asylreform-deutschland-schiebt-nach-italien-ab-zr-94636209.html",
   "description": "Deutschland nutzt die neuen GEAS-Regeln für Abschiebungen nach Italien. Ein Fall aus Regensburg sorgt für Kritik \u2013 und bringt Giorgia Meloni in Bedrängnis.",
   "published": "2026-12-13T10:20:22+00:00",
   "section": "politik", "city": "", "author": "Katja Thorwarth",
   "image_url": "https://www.wa.de/assets/images/45/229/45229711-in-italien-leben-gefluechtete-meist-unter-prekaeren-bedingungen-archivbild-2P89.jpg"},
  ...]}
```

Notes:
- The server reads the official **RSS feeds** — main feed `https://www.wa.de/rssfeed.rdf` (40 items, channel title "wa.de - wa.de", verified live 2026-12-13) and the twelve section feeds `https://www.wa.de/<section>/rssfeed.rdf` (politik, lokales, sport, nordrhein-westfalen, deutschland, welt, wirtschaft, stars-tv, verbraucher, leben, hamm — 40 items each — and kultur, 20 items; all verified live 2026-12-13, each carrying only its own section's items).
- **Many plausible slugs are the main feed verbatim and are NOT sections:** /bvb/, /schalke/, /polizei/, /wissen/, /auto/, /reise/, /gesundheit/, /karriere/, /immobilien/, /trauer/, /soest/, /ahlen/, /beckum/, /bergkamen/, /boenen/, /drensteinfurt/, /kamen/, /luenen/, /selm/, /werne/, /unna/ and more each return HTTP 200 with the same 40 main-feed items. They are rejected by `wa_by_section`; use `wa_by_city` for places.
- **Feed items carry an author, a city and an image, but no category** — the section is derived from the link path (/politik/, /lokales/, …) and the city from the second segment of /lokales/<city>/ links (boenen 11, drensteinfurt 10, bergkamen 10, welver 5, werne 4 in the sampled Lokales feed) or the Hamm district of /hamm/<district>-ort<id>/ links. 24 of 40 main-feed items carry a `dc:creator` author; all 40 carry a `media:thumbnail` image (1280x720).
- **Article text, honestly:** wa.de pages carry **one JSON-LD block of type WebPage whose mainEntity is a NewsArticle** (headline, description, datePublished, author, isAccessibleForFree — NO articleBody) — the body is read from the `<article>` paragraphs. The chrome paragraphs are filtered out: the "Von: …" byline (kept as the author), the merged local-article header ("<headline>Erstellt: vor … Von: <author>") and the "KommentareDruckenRegistrierung nötigTeilen…" share-widget blob — which is **merged into a `<p>` together with the image caption and the lede, so the whole paragraph is dropped**; the teaser comes from the JSON-LD description instead. Sampled: a Politik article 8 body paragraphs / 461 words, a Lokales/Bergkamen article 6 paragraphs / 332 words.
- **Registration wall (verified live):** local articles carry a regWall badge and `isAccessibleForFree=false`. Some still carry the full body in the server-rendered HTML (the Bergkamen sample — returned with `paywalled: true` as the published sample); others carry only the lede paragraph merged with the share-widget blob (a Bönen gallery sample — after filtering no body remains, so the tool returns `paywalled: true` with the teaser only). National/section articles sampled are free (`isAccessibleForFree=true`). Never fabricated text.
- **No video pages:** no video links were found in any feed (all sampled links end in `.html`) — there is no video branch.
- **Name note:** `wa-mcp` is taken on PyPI and npm by an unrelated CLI, so the package/repo is `westfaelischer-anzeiger-mcp` (free on PyPI and npm, both 404; the official MCP registry and Glama list no wa.de server; GitHub search finds no wa.de MCP server — a totally free lane). The tool prefix stays `wa_`.
- Data: wa.de's public RSS feeds and article pages — no key, no login, read-only.

## Development

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — offline, parses the real captured feeds (main 40 items, Politik 40, Lokales 40) plus three real article pages (Politik free, Lokales/Bergkamen registration-walled with sample, Bönen registration-walled teaser-only)
- `tests/test_live.py` — cautious live requests against wa.de

Tests: 41/41 green (31 offline + 10 live, 2026-12-13).

## License

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — free for personal and non-commercial use; commercial use needs a separate license (see LICENSE).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
