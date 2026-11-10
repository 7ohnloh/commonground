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
```json
{ "id": "kampung-admiralty", "name": "Kampung Admiralty", "aliases": [],
  "lat": 1.4396, "lng": 103.801, "planning_area": "Woodlands",
  "type": "Mixed-use / housing", "year_completed": 2017, "architect": null,
  "sources": { "google_place_id": null, "tripadvisor_id": null } }
```

## mentions.json
```json
{ "id": "m00012", "building_id": "kampung-admiralty",
  "group": "public",                 // "public" | "expert"
  "source": "google",                // google | tripadvisor | youtube | sia_award | pda_award | paper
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
