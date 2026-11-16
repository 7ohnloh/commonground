# CommonGround

Data visualisation for architects: what experts write and what the public says about buildings in Singapore, tagged against 10 value dimensions. SUTD x SIA, Team 2.

> **Currently running on sample data.** Quotes, counts and awards are invented so the site works. Building names and locations are real.

## Run the site

```bash
npm install
npm run dev
```
Open http://localhost:5173. Python 3.9+ is needed for the pipeline.

Regenerate sample data: `npm run data:sample`

Test the pipeline (no API keys needed): `npm run test:pipeline`

## What's in here

```
src/              React site (Vite + TypeScript + Tailwind)
  pages/          Map, Buildings, Building profile, Award trends, About
  components/     PairedBars (value fingerprint), QuoteList, ui
  lib/            data loading and types
public/data/      JSON the site reads (pipeline output)
pipeline/         Python: scrape -> filter -> classify -> count
  codebook.json   the 10 dimensions + thresholds (shared with the site)
  build_buildings.py  done: real building list (public/data/buildings.json)
  scrape_public.py    done: Google + Tripadvisor reviews (needs API keys in .env)
  filter_basic.py     done: code filters (too short, spam, duplicates) + PDPA name blanking
  count.py        done: builds summary.json
  scrape_expert.py    award write-ups (SIA, PDA)
  run.py          to do: runs every step in one command
  filter_ai.py    to do (prompt drafted)
  classify.py     to do (prompt drafted)
  sample_data.py  makes sample data until the real pipeline runs
docs/DATA_FORMAT.md  the contract between pipeline and site
```

## Features

| Page | Questions it answers |
|---|---|
| Map: Value signature | Which places carry which values? |
| Map: Gap | Where do experts and the public differ? |
| Map: Coverage | Where is the evidence thin? |
| Map: Recognition | Do design awards go where people live? |
| Building profile | Context card, value fingerprint, quotes behind every number, removed comments, buildings like this |
| Award trends | What juries value over time, juries vs public on awarded buildings, awards vs public voices by building type |

**Award trends use the expert data.** Every award's jury citation is an expert mention with `award_id` set, classified into the 10 values like any comment. `count.py` turns that into a per-year trend.

## Team split

Full step-by-step instructions for each person, with a prompt to paste into Claude Code, are in the team doc: [CommonGround: Team Split and Roles](https://claude.ai/artifact/FPkBZBLixYeE5s2LGajzcR) (Instructions tab).

| # | Who | Area | Files |
|---|---|---|---|
| 1 | Dae | Building list, public scraping (Google, Tripadvisor), basic filters, PDPA name blanking | `buildings.json`, `scrape_public.py`, `filter_basic.py` |
| 2 | Shan | Expert scraping, awards and citations, Award trends page | `scrape_expert.py`, `awards.json`, `src/pages/AwardsPage.tsx` |
| 3 | John | AI filter, AI tagging, codebook, pipeline integration, Vercel (Week 12) | `filter_ai.py`, `classify.py`, `codebook.json`, `run.py` |
| 4 | Nat | Map, planning areas, hand-labelling | `src/pages/MapPage.tsx`, `pipeline/labels/` |
| 5 | Reb | Building profile, 3D deep dives from OpenStreetMap | `src/pages/BuildingPage.tsx`, `pipeline/parts/`, `fetch_osm.py`, `SitePage.tsx` |

Keep to `docs/DATA_FORMAT.md` and the two halves fit together without extra work.

## Before using real data
- Google Places and Tripadvisor APIs return about 5 reviews per place, and Google limits storing review text. Check both.
- Put API keys in `.env` (copy `.env.example`). Never commit it.
- Map tiles: OneMap, © Singapore Land Authority.
