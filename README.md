# Seçim Atlası — Turkish election results on a map, 1923 to today

**Türkiye seçim sonuçları 1923'ten bugüne: il, ilçe, belde ve mahalle düzeyinde, gözlenmiş veriyle.**

**Live:** https://secim-atlasi.enes-dermenci3.workers.dev

![Seçim Atlası: 2024 local elections, winner by province](docs/img/harita.png)

Official Turkish election results are scattered across very different sources: a ballot-box level open-data API for
recent elections, PDF archive tables for older local elections, and a statistical-office publication for parliamentary
elections back to 1923. None of them can be explored on a map, over time, down to the neighbourhood.

Seçim Atlası collects these sources, checks them, links them to one set of boundaries and shows them in a fast map that
also works offline. **Every number is an observed result from an official source** — nothing is estimated, interpolated
or redistributed. Where a source is incomplete or internally inconsistent, the app says so instead of filling the gap.

## Coverage

| Election type | Years | Finest level | Source |
|---|---|---|---|
| Local | 2009, 2014, 2019, 2024 | neighbourhood / village (sum of ballot boxes) | YSK Open Data API |
| Local | 1994, 1999, 2004 | district and town (belde) | YSK archive PDF tables |
| Local | 1984, 1989 | province | YSK archive tables |
| Local | 1963, 1968, 1973, 1977 | national total only | YSK archive (final results) |
| Parliament | 2011–2023 | neighbourhood / village | YSK Open Data API |
| Parliament | 2007 | neighbourhood / village | YSK district tally sheets (PDF) |
| Parliament | 1950–2002 | province | TÜİK, *General Elections 1923–2011* |
| Parliament | 1923–1946 | province (seats only) | same publication |
| President | 2014, 2018, 2023 (both rounds) | neighbourhood / village | YSK Open Data API |
| Referendum | 2010, 2017 | neighbourhood / village | YSK Open Data API |

About 50,000 neighbourhoods and villages; boundaries could be drawn for units holding 91% of voters (the rest are listed in
tables). Historical maps use that year's province layout (67 provinces in 1987, 1923's former provinces, …).

## What you can do

| | |
|---|---|
| **Compare two elections on one map** with a swipe slider — same camera, same race, same colour scale. | ![Swipe comparison, Istanbul 2019 vs 2024](docs/img/surgu.png) |
| **Phone-first layout**: a context line says exactly which race and level the colours show (a district in a metropolitan province shows the metropolitan mayor's race, named), and a short result card expands on demand. | ![Mobile view](docs/img/telefon.png) |
| **Parliament seat charts** for every parliamentary election since 1923, with majority line and party focus. | ![Parliament seats, 2023](docs/img/meclis.png) |

- Zoom from province to district to neighbourhood; search places and mayoral candidates.
- Views: winner, party vote share, turnout, seats, and change between two elections (fixed or local colour scale).
- **Play through time** with a year range, speed control and a full-screen "watch" mode. A year is only shown once all of its
  data has loaded; colours cross-fade in Lab space (winner colours via neutral grey, so mid-transition never looks
  like a third party); units whose winner changed are briefly outlined. Respects *reduced motion*.
- **Provenance on every card:** separate lines for *votes* (which source), *matching* (how the result was linked to
  today's boundary) and *boundary* (OSM / cadastre, overlap score), plus the exact YSK API query or 2007 PDF behind
  the number, with download time and SHA-256 of the raw response.
- **Downloads for analysts:** every election at every level in long format, as Parquet and CSV, with a checksummed
  manifest; a matching registry (CSV) lists every unit linked by name rather than ID, or not linked at all.
- **Offline:** save a province (all elections and boundaries) and use it without a connection; installable as an app.
- Light and dark themes, shareable URLs for every view.

## How it is built

```
YSK Open Data API ──┐  raw responses stored as-is, with URL, timestamp and SHA-256 (data/raw/MANIFEST.jsonl)
YSK archive PDFs ───┼─► parse (pdfplumber) ─► staging tables (Parquet, DuckDB/pandas)
TÜİK publication ───┘                          │
                                               ▼
                         per-election JSON (province / district / neighbourhood files)
OSM + TKGM cadastre ─► boundary matching ─► vector tiles (tippecanoe → PMTiles)
                                               ▼
              static web app (MapLibre GL JS, vanilla JS) on Cloudflare Workers; tiles on R2
```

- **Front end:** MapLibre GL JS + PMTiles, no framework, 14 plain scripts (`web/js/`), service worker for offline use.
- **Data pipeline:** Python (pandas, DuckDB, pdfplumber, shapely), tile build in WSL with tippecanoe.
- **Hosting:** Cloudflare Workers static assets; the 101 MB tile archive on R2.

## Data quality

- **243 automated data checks** (`tests/veri_denetim.py`): in every unit and race, party votes add up to valid votes —
  the 256 units where the *source itself* does not add up are registered with their reason and flagged in the app;
  national vote shares match official YSK announcements within 0.02 points; historical province lists match their boundary files; every
  open-data neighbourhood result can be traced to the YSK query that produced it.
- **100 browser scenarios** (`tests/ui_senaryolar.py`, real Edge via Playwright, run in parallel) and an end-to-end
  offline test that saves a province, cuts the network and reloads.
- **Release script** (`scripts/yayinla.py`): runs all tests, builds, deploys, then verifies the live site file by file
  (SHA-256) and repeats the offline test against production; any failure stops the release.

## Repository

```
web/            the app: turkiye.html, turkiye.css, js/ (14 scripts), sw.js, manifest
scripts/        download (fetch_*, crawl_*), parsing (parse_*), building (build_*), release (build_yayin, yayinla), local server
tests/          data checks, browser scenarios, offline test, register of known source inconsistencies
docs/           detailed documentation (Turkish): methods, validation, coverage, known issues
data/raw/       source register (MANIFEST.jsonl: URL, time, SHA-256) and notes on sources and licences
data/reference/ historical province layouts (laws and dates)
```

The raw downloads and generated data (several GB) are not in the repository; the scripts recreate them and the manifest
records exactly what was downloaded. Developer guide (Turkish): [docs/gelistirme.md](docs/gelistirme.md).

## Known gaps

- Province results for local elections 1963–1977 exist only in printed volumes of the State Statistics Institute;
  no digital copy was found, so those years show national totals only. Nothing online was found for 1930–1960.
- Parliament 1946: no province-level votes; 1923–1943: seats only, no party breakdown.
- Boundaries are not official. Some come from the land registry (TKGM); since redistribution rights are unconfirmed,
  geometry is not offered for download.

## Sources and credits

Election data: Supreme Election Council of Türkiye (YSK) and Turkish Statistical Institute (TÜİK).
Boundaries: © OpenStreetMap contributors (ODbL) and TKGM. Base map: OpenFreeMap.
Details and access dates: [data/raw/README.md](data/raw/README.md).

## License

The code and documentation in this repository are released under the [MIT License](LICENSE).
The election data and boundaries it processes are not covered by this license: they remain subject to the terms of
their original sources (YSK, TÜİK, OpenStreetMap under ODbL, TKGM).

---

Built by **Enes Dermencioğlu** — [github.com/dermencix](https://github.com/dermencix)
