# westfaelischer-anzeiger-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/westfaelischer-anzeiger-mcp

Inoffizieller **schreibgeschützter** MCP-Server für **[wa.de](https://www.wa.de)** (Westfälischer Anzeiger) — die Regionalzeitung aus Hamm (Ippen-Gruppe, ca. 91.600 verkaufte Auflage inkl. der Kopfblätter Soester Anzeiger, Lüdenscheider Nachrichten und Der Patriot, IVW 3/2026), die einzige Tageszeitung in Hamm, für Hamm, Bönen, Bergkamen, Drensteinfurt, Werne, Welver und die Hellweg-Region — über die offiziellen RSS-Feeds (kein Schlüssel, kein Login) und die Artikelseiten, deren Volltext aus den serverseitig gerenderten `<article>`-Absätzen kommt. Neueste Meldungen, Meldungen nach Ressort und Stadt, Stichwortsuche, Meldungen nach Autor, das Ressortverzeichnis und der volle Artikeltext. Kein Schlüssel, kein Login.

> Gebaut von Mohammad Abbasi als Teil der „Germany MCP factory". Nicht mit wa.de verbunden.

## Für KI-Agenten

In die Konfiguration des MCP-Clients aufnehmen (stdio):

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

Oder lokal ausführen: `python -m wa_mcp.server` (braucht `mcp<2`, `httpx`).

## Werkzeuge

| Werkzeug | Beschreibung |
|----------|--------------|
| `wa_latest` | Neueste Meldungen von wa.de (offizieller Haupt-RSS-Feed, 40 Einträge), neueste zuerst — `limit` 1..40. Jeder Eintrag trägt Titel, Artikel-Link, Teaser, Ressort (aus dem Linkpfad), Stadt-Slug (boenen, bergkamen, hamm, …), Autor (dc:creator — bei ca. 40 % der Einträge leer), Bild-URL (media:thumbnail, 1280x720) und Veröffentlichungszeit |
| `wa_by_section` | Neueste Meldungen von wa.de aus einem Ressort (offizieller Ressort-RSS-Feed; 40 Einträge, kultur 20) — `section`: `politik`, `lokales`, `sport`, `nordrhein-westfalen`, `deutschland`, `welt`, `wirtschaft`, `stars-tv`, `verbraucher`, `leben`, `hamm` oder `kultur`; `limit` 1..40. bvb, schalke, polizei, wissen, auto, reise, gesundheit, karriere und Stadt-Slugs sind KEINE Ressorts (ihre Feeds liefern HTTP 200, enthalten aber den Haupt-Feed wortgleich) |
| `wa_by_city` | Neueste Meldungen von wa.de zu einer Stadt/einem Ort (Stadt-Slug aus dem Linkpfad) über Haupt- und Ressort-Feeds — `city` (z. B. „hamm", „boenen", „bergkamen", „drensteinfurt" oder ein Hammer Stadtteil wie „rhynern"; Teilstring, Groß-/Kleinschreibung egal), `limit` 1..40 |
| `wa_search_news` | Nachrichtensuche nach Stichwort (Titel + Teaser + Ressort + Stadt + Autor) im offiziellen Haupt-RSS-Feed und den zwölf Ressort-Feeds von wa.de — `query` (z. B. „Hamm" oder „Weihnachtsmarkt"), `limit` 1..40. Neueste zuerst, nach Link dedupliziert |
| `wa_by_author` | Neueste Meldungen von wa.de von einem Autor (das dc:creator-Feld der Feeds) über Haupt- und Ressort-Feeds — `author` (z. B. „Jens Kiffmeier", Teilstring, Groß-/Kleinschreibung egal), `limit` 1..40. Ca. 40 % der Feed-Einträge tragen keinen Autor und treffen nie |
| `wa_sections` | Die Ressorts von wa.de mit ihren offiziellen RSS-Feed-URLs — politik, lokales, sport, nordrhein-westfalen, deutschland, welt, wirtschaft, stars-tv, verbraucher, leben, hamm, kultur |
| `wa_get_article` | Text eines Artikels von wa.de (die serverseitig gerenderten `<article>`-Absätze) — `url`: eine wa.de-Artikel-URL (/politik/<slug>-zr-<id>.html, /lokales/bergkamen/<slug>-<id>.html). Liefert Titel, Veröffentlichungszeit, Autor, Ressort, Stadt, Text und Wortzahl. Lokale Artikel tragen eine Registrierungswand: eine gewandete Seite liefert `paywalled: true` nur mit dem Teaser (oder der veröffentlichten Leseprobe, wenn die Seite eine trägt). Feed-URLs, Startseite und externe Links werden abgelehnt |
| `wa_health` | Erreichbarkeitsprüfung (ok / blocked / error) — eine höfliche Anfrage |

Hinweise:
- Der Server liest die offiziellen **RSS-Feeds** — Haupt-Feed `https://www.wa.de/rssfeed.rdf` (40 Einträge, Kanaltitel „wa.de - wa.de", live geprüft 2026-12-13) und die zwölf Ressort-Feeds `https://www.wa.de/<section>/rssfeed.rdf` (politik, lokales, sport, nordrhein-westfalen, deutschland, welt, wirtschaft, stars-tv, verbraucher, leben, hamm — je 40 Einträge — und kultur, 20 Einträge; alle live geprüft 2026-12-13, jeder nur mit den Einträgen seines Ressorts).
- **Viele plausible Slugs sind der Haupt-Feed wortgleich und KEINE Ressorts:** /bvb/, /schalke/, /polizei/, /wissen/, /auto/, /reise/, /gesundheit/, /karriere/, /immobilien/, /trauer/, /soest/, /ahlen/, /beckum/, /bergkamen/, /boenen/, /drensteinfurt/, /kamen/, /luenen/, /selm/, /werne/, /unna/ und mehr liefern jeweils HTTP 200 mit denselben 40 Haupt-Feed-Einträgen. Sie werden von `wa_by_section` abgelehnt; für Orte `wa_by_city` nutzen.
- **Feed-Einträge tragen Autor, Stadt und Bild, aber keine Kategorie** — das Ressort kommt aus dem Linkpfad (/politik/, /lokales/, …), die Stadt aus dem zweiten Segment von /lokales/<city>/-Links (boenen 11, drensteinfurt 10, bergkamen 10, welver 5, werne 4 im geprüften Lokales-Feed) oder dem Hammer Stadtteil von /hamm/<stadtteil>-ort<id>/-Links. 24 von 40 Haupt-Feed-Einträgen tragen einen `dc:creator`-Autor; alle 40 tragen ein `media:thumbnail`-Bild (1280x720).
- **Artikeltext, ehrlich:** wa.de-Seiten tragen **einen JSON-LD-Block vom Typ WebPage, dessen mainEntity ein NewsArticle ist** (headline, description, datePublished, author, isAccessibleForFree — KEIN articleBody) — der Text wird aus den `<article>`-Absätzen gelesen. Die Chrome-Absätze werden herausgefiltert: die „Von: …"-Zeile (als Autor behalten), der zusammengeführte Kopfabsatz lokaler Artikel („<headline>Erstellt: vor … Von: <autor>") und der „KommentareDruckenRegistrierung nötigTeilen…"-Share-Widget-Blob — der **mit Bildunterschrift und Lede in einem `<p>` zusammengeführt ist, sodass der ganze Absatz verworfen wird**; der Teaser kommt stattdessen aus der JSON-LD-description. Geprüft: ein Politik-Artikel 8 Textabsätze / 461 Wörter, ein Lokales/Bergkamen-Artikel 6 Absätze / 332 Wörter.
- **Registrierungswand (live geprüft):** Lokale Artikel tragen ein regWall-Badge und `isAccessibleForFree=false`. Manche tragen trotzdem den vollen Text im serverseitig gerenderten HTML (das Bergkamen-Beispiel — mit `paywalled: true` als veröffentlichte Leseprobe geliefert); andere nur den mit dem Share-Widget-Blob zusammengeführten Lede-Absatz (ein Bönen-Galerie-Beispiel — nach dem Filtern bleibt kein Text, das Werkzeug liefert `paywalled: true` nur mit dem Teaser). Geprüfte überregionale/Ressort-Artikel sind frei (`isAccessibleForFree=true`). Nie erfundener Text.
- **Keine Videoseiten:** In keinem Feed wurden Video-Links gefunden (alle geprüften Links enden auf `.html`) — es gibt keinen Video-Zweig.
- **Namenshinweis:** `wa-mcp` ist auf PyPI und npm von einer fremden CLI belegt, daher heißt das Paket/Repo `westfaelischer-anzeiger-mcp` (frei auf PyPI und npm, beide 404; das offizielle MCP-Registry und Glama listen keinen wa.de-Server; GitHub-Suche findet keinen wa.de-MCP-Server — eine völlig freie Spur). Das Werkzeug-Präfix bleibt `wa_`.
- Daten: die öffentlichen RSS-Feeds und Artikelseiten von wa.de — kein Schlüssel, kein Login, schreibgeschützt.

## Entwicklung

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — offline, parst die echten aufgezeichneten Feeds (Haupt 40 Einträge, Politik 40, Lokales 40) plus drei echte Artikelseiten (Politik frei, Lokales/Bergkamen registrierungswandig mit Leseprobe, Bönen registrierungswandig nur Teaser)
- `tests/test_live.py` — vorsichtige Live-Anfragen an wa.de

Tests: 41/41 grün (31 offline + 10 live, 2026-12-13).

## Lizenz

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — frei für persönliche und nicht-kommerzielle Nutzung; kommerzielle Nutzung braucht eine separate Lizenz (siehe LICENSE).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
