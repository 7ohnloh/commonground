# Data format

The pipeline writes four files into `public/data/`. The website only reads these files, so pipeline and front end can be built in parallel. TypeScript types live in `src/lib/types.ts`.

| File | Written by | What |
|---|---|---|
| `buildings.json` | person 1 (building list) | One record per building |
| `mentions.json` | scrape → filter → classify | Every comment and expert text, including removed ones |
| `awards.json` | person 2 (expert scrape) | One record per award |
| `summary.json` | `pipeline/count.py` | Counts the site shows. Never edit by hand. |

The 10 dimensions and thresholds live in `pipeline/codebook.json`, shared by the pipeline and the site.

## buildings.json
Built by `pipeline/build_buildings.py` from the buildings the site shows (`src/artifact/data/cg.json`), so building ids are the site's short ids (`bamk` = Bishan-Ang Mo Kio Park, `kadm` = Kampung Admiralty). Use these ids everywhere: mentions, awards, labels.
```json
{ "id": "kadm", "name": "Kampung Admiralty", "aliases": [],
  "lat": 1.4396, "lng": 103.801,
  "coords": "site",                  // site | estimated (from map x/y) | google (confirmed by scrape_public.py --find-ids)
  "planning_area": "Woodlands",
  "type": "Mixed-use public housing", "year_completed": 2017, "architect": "WOHA",
  "sources": { "google_place_id": null, "tripadvisor_id": null } }
```
Optional: `sources.google_extra_place_ids`, a list of other Google listings that are part of the building (Marina Bay Sands: the hotel, The Shoppes, the SkyPark). Google gives about 5 reviews per listing, so this is how a deep-dive building gets more. Set it with `scrape_public.py --find-listings` / `--add-listings`.
Private sites (such as a private house) are left out.

Public mentions from `scrape_public.py` also carry `original_text` (the review before Google translated it, or null), `language`, `rating` and, for Google, `listing` (the name of the listing the review was left on, e.g. "The Shoppes at Marina Bay Sands"). Reviewer names are never stored.

## mentions.json
```json
{ "id": "m00012", "building_id": "kampung-admiralty",
  "group": "public",                 // "public" | "expert"
  "source": "google",                // public: google | tripadvisor | hardwarezone | happycow
                                     // expert: sia_award | pda_award | paper | archdaily | clc | cna_luxury | uni_xyz
  "source_name": "Google Reviews",
  "date": "2024-05-02", "text": "Stunning facade, but so hot inside.",
  "url": "https://...", "award_id": null,   // set for award citations
  "filter": { "status": "kept", "reason": null },  // removed: too_short | spam | duplicate | off_topic | abuse
  "usefulness": 3,                   // 1-3 from the AI filter, null if removed
  "tags": [
    { "dimension": "aesthetic", "polarity": "+", "evidence": "Stunning facade" },
    { "dimension": "wellbeing", "polarity": "-", "evidence": "so hot inside" } ] }
```

## awards.json
```json
{ "id": "a001", "award": "SIA Architectural Design Awards", "year": 2018,
  "category": "Building of the Year", "building_id": "kampung-admiralty",
  "citation_url": "https://..." }
```
Each award's jury citation is saved as an expert mention with `award_id` set. That link is what powers the Award trends page.

## Rules in count.py
- **Common ground:** public mentions ≥ 3 and expert mentions ≥ 1 for a value.
- **Gap:** only one of those is true.
- **Thin evidence:** fewer than 10 public voices on a value, or fewer than 30 for a building or area.

## Public comments from web pages
`pipeline/scrape_web.py` adds public mentions from a hand-picked list of pages in `pipeline/web_sources.json` (HardwareZone forum threads, HappyCow reviews of eateries inside a building). They use the same fields as Google reviews, with `source` set to `hardwarezone` or `happycow` and `url` pointing at the single post or review. Usernames are never kept.

Pages from architecture and planning sites (ArchDaily, the Centre for Liveable Cities, CNA Luxury, uni.xyz) become **expert** mentions, one per article, saved in `pipeline/raw/expert_web.json`. Credits, captions and site boilerplate are removed; for a multi-project article only the paragraphs naming the building are kept. For a private home (Touching Eden House) every sentence about its location or the people who live there is dropped before saving, and no public comments are collected.

## Public numbers on the map (cg.json)
`pipeline/build_public_map_data.py` is the public-side partner of `build_map_data.py` (expert side). For each building with kept public comments it writes:
- `P`: number of kept public comments (real), with `pubReal: true`
- `pub`: per value, in `dims` order. Real counts when every comment has AI tags from `pipeline/classify.py` (then `pubTagged: true`); otherwise the building's sample pattern scaled to the real `P`.

Planning areas move by the same amounts. Private homes never get public numbers.

`pipeline/classify.py` writes `pipeline/raw/tagged.json`: `filtered.json` with `tags` on each kept public comment (`dimension`, `polarity`, `evidence` copied from the comment), and `filter.reason: "off_topic"` for comments that say nothing about the place.

