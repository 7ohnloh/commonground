# CommonGround

What experts write and what the public says about buildings in Singapore, compared across 10 values: Aesthetic, Functional, Place attachment, Social, Cultural, Environmental, Economic, Technical and architectural quality, Wellbeing, Contextual. SUTD x SIA, Team 2.

## Scope: a proof of concept

This site shows what the product should do. It is not the finished product. If SIA wants a live, always-updated version, developers can build it from this.

- **Map.** The award-winning buildings from our original prototype, with real names, locations and award details, coloured by the tagged comment data.
- **Building pages in tiers**, made by one pipeline command (`pipeline/run_case.py`): tier 1 is places with 30+ public comments whose comments single out at least 5 drawn parts (3+ comments each); they get the part-by-part view with an explorer drawing. Tier 2 (other places with 15+) is shown without it. Tier 3 (1–14 public comments) gets the same page with one feature, the whole place: its public comments reuse the value tags from `classify.py` (`pipeline/case_reuse_tags.py`), so only its expert texts are tagged by Claude, and Key findings gives comment counts instead of percentages. Places with no public comments keep the general page. Every page uses the same colours (pink public, yellow expert).
- **Three manual deep dives**: Marina Bay Sands, Fortune Centre and Bishan-Ang Mo Kio Park were made by hand to shape the pipeline for different kinds of place (a landmark, a mall, a park). They sit outside the tiers and the pipeline leaves them as they are.
- **Touching Eden House** is a private home, so the site never shows its address or exact location. With no public comments it keeps the general page; the pipeline never makes a page for it.
- **Award trends.** Which of the 10 values SIA Design Award and President's Design Award juries focus on over the years, based on the real award write-ups.

Data is collected once and tagged once. We are not building a scraper that runs on a schedule.

> The building list, awards and comment counts are real. Places with fewer than 15 public comments say so on their page.

## Run the site

```bash
npm install
npm run dev
```

Open http://localhost:5173. The pipeline scripts need Python 3.9+.

Test the pipeline (no API keys needed): `npm run test:pipeline`

## What's in here

```
src/
  App.tsx, main.tsx     React wrapper: puts the page on screen
  artifact/             the site itself, ported from our prototype
    markup.html         page structure
    app.js              everything the page does (map, building pages, Award trends)
    artifact.css        styles
    data/
      cg.json           buildings on the map and their value counts (source list, edited by hand)
      context.json      building details
      awards.json       real SIA / PDA awards (written by pipeline/scrape_expert.py)
      eras.json         era names and readings for Award trends
      photos.json       photo credits (images in public/photos/)
      quotes.json       real quotes with source links (written by pipeline/export_quotes.py)
      sites/            drawing models the case-study explorers are drawn from
pipeline/               Python, run once by hand
  build_buildings.py    cg.json -> public/data/buildings.json
  scrape_public.py      Google and Tripadvisor reviews (needs API keys in .env)
  scrape_web.py         public posts from listed forum and review pages (web_sources.json), for the deep dives
  scan_attention.py     where each building sits on the public / expert quadrant (chart + CSV in pipeline/raw/)
  classify.py           tags public comments with the 10 values using Claude (needs an Anthropic API key)
  build_public_map_data.py  real public numbers into cg.json (partner of build_map_data.py)
  export_quotes.py      real quotes with source links for the building pages -> src/artifact/data/quotes.json
  scrape_expert.py      SIA and PDA award write-ups -> awards.json
  filter_basic.py       removes short, spam and duplicate comments; blanks personal names (PDPA)
  codebook.json         the 10 values and how to tag them
  fetch_osm.py          building shapes from OpenStreetMap for the drawing models
  model_fortune_centre.py   hand-built model of Fortune Centre (its explorer drawing)
public/data/buildings.json   building list the scrapers use
docs/DATA_FORMAT.md     field-by-field format of the data files
```

Leftovers from the first version: `public/data/awards.json`, `mentions.json` and `summary.json` are old sample data. The site does not read them.

## Working on the shared files

Most features live in the same three files (`markup.html`, `app.js`, `artifact.css`). The full rules are in [CLAUDE.md](CLAUDE.md), which Claude Code reads automatically when you start it in this repo. In short:

- **Work only in your own section.** `app.js` and `markup.html` are split into labelled sections: map, building page, Award trends.
- **Don't reorganise or reformat these files.** No Prettier, no moving code around, no renaming. A reformat changes every line and causes merge conflicts for everyone.
- **CSS: add new rules at the bottom**, under a comment with your feature name, and scope them to your section (e.g. `#awardsView .card`). Don't edit or move rules that are already there.
- **Shared code** (imports, state, helpers, page routing at the top of `app.js`) and **`cg.json`** affect everyone. Change as little as possible and say what you changed in your pull request.
- **Merge your own pull requests.** First merge the latest `main` into your branch, keep everyone's changes when fixing conflicts, and check that the site still builds and loads.
- Pull `main` before you start. Keep pull requests small.
- Never commit `.env` or API keys.

## Data notes

- Google and Tripadvisor return only a few reviews per place, and Google limits storing review text.
- Reviewer names are never stored, and names inside comments are blanked (PDPA).
- Explorer drawings made from OpenStreetMap data © OpenStreetMap contributors.

## Raw data (team only)

The scraped comments, tags and saved web pages (`pipeline/raw/`) are not in this repo. They live in a separate **private** repo, `heyitsdae/commongrounddata`, shared only with invited team members. It holds full comment texts from Google, HardwareZone and HappyCow, so never make it public or share it by link.

To get it, after Dae has invited your GitHub account:
```bash
git clone https://github.com/heyitsdae/commongrounddata.git pipeline/raw
```
After running the scrapers, `filter_basic.py` or `classify.py`, check the counts, then save the new data for everyone:
```bash
python pipeline/save_raw.py -m "What changed, e.g. re-scraped Google for kadm"
```
It pulls teammates' updates, commits and pushes, and stops without pushing if a file looks like a key, is over 100 MB, or a teammate changed the same file. `--check` shows what it would save.
To read the comments in a spreadsheet: `python pipeline/export_comments.py`, then open `pipeline/raw/exports/comments.csv`.
