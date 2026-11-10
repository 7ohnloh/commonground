"""Step 1b - Scrape EXPERT text (owner: person 2).

Writes pipeline/raw/expert_<source>.json (raw mentions, group="expert")
and public/data/awards.json.

Award trends depend on this step: every award record needs a jury citation
saved as an expert mention with award_id set to the award's id. The
citation is then filtered and classified like any other comment, which is
what lets the site chart "what juries value over time".

TODO:
- SIA Architectural Design Awards: winners per year + citation text
  (BeautifulSoup; Playwright if pages are rendered by JavaScript).
- President's Design Award: same.
- Research papers / critic write-ups: building_id, date, text, url.
- Match each award to a building id (use names + aliases in buildings.json).
"""


def main():
    raise NotImplementedError


if __name__ == "__main__":
    main()
