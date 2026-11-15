"""Step 1b - Scrape EXPERT text: design awards (owner: person 2).

Run from the repo root:

    python pipeline/scrape_expert.py            # uses saved pages where it has them
    python pipeline/scrape_expert.py --refresh  # download every page again

Sources
- SIA Design Awards        https://singaporearchitect.sg/awards       (2021 onwards)
- President's Design Award https://pda.designsingapore.org/award-recipients/  (2006 onwards)

Writes
- src/artifact/data/awards.json    what the Award trends page shows. One record
                                   per winner, with a short excerpt in `cite`
                                   and the values its text mentions in `values`
                                   (keyword matching, see VALUE_WORDS below).
- pipeline/raw/expert_sia_award.json, pipeline/raw/expert_pda_award.json
                                   the full text of every write-up / jury
                                   citation as expert mentions (see
                                   docs/DATA_FORMAT.md), ready for the filter
                                   and classify steps. pipeline/raw/ is not
                                   committed, so each person runs this script.

Linking a winner to a building on the map: set `bid` on its record in
src/artifact/data/awards.json to the building id from cg.json. Links are kept
when the script runs again (matched by url), and exact name matches are linked
automatically.

Not done yet: research papers and critic write-ups.
"""

import argparse
import hashlib
import json
import re
import sys
import time
import unicodedata
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "pipeline" / "raw"
CACHE = RAW / "cache"
SITE_AWARDS = ROOT / "src" / "artifact" / "data" / "awards.json"
SITE_BUILDINGS = ROOT / "src" / "artifact" / "data" / "cg.json"

SIA_INDEX = "https://singaporearchitect.sg/awards"
PDA_INDEX = "https://pda.designsingapore.org/award-recipients/"

# PDA also awards products, graphics, apps and so on. Only these categories
# are about buildings and places.
PDA_BUILT = ("architecture", "landscape", "interior", "urban", "spatial")
# Built projects that PDA filed under a broader category. Add slugs here to keep them.
PDA_ALSO_KEEP = {
    "gardens-by-the-bay",  # 2013, Integrated Design
    "bird-paradise",       # 2025, Experience Design
    "singapore-changi-airport-terminal-4",  # 2018, Design Strategy & Management
    "the-future-of-us-pavilion",            # 2018, Engineering Design
    "airmesh-pavilion",                     # 2020, Engineering Design
}

# The SIA site titles this page "The Unfolding House", but its jury text is
# about GSK Asia House (the page address says so too). Corrected by hand.
SIA_NAME_FIXES = {"gsk-asia-house1": "GSK Asia House"}

# First-pass tagging: which of the 10 codebook values a write-up or citation
# mentions, found by simple word matching (each entry is the start of a word).
# This is a stand-in so the Award trends chart can run on real text. It is
# replaced when classify.py tags the same text with AI. Edit the word lists
# freely, then run the script again.
VALUE_WORDS = {
    "aesthetic": ["aesthetic", "beaut", "elegan", "sculpt", "facade", "façade", "proportion", "striking",
                  "iconic", "poetic", "refined", "visual", "massing", "architectural form", "built form",
                  "expression", "composition", "delight", "handsome", "minimalis"],
    "functional": ["functional", "circulation", "layout", "accessib", "flexib", "adaptab", "wayfinding",
                   "efficien", "usab", "practical", "programm", "connectivity", "planning", "barrier-free"],
    "place_attachment": ["memor", "identity", "sense of place", "nostalg", "belong", "familiar", "beloved",
                         "sentiment", "homely", "emotional", "soul", "character", "cherish", "intimate"],
    "social": ["communit", "communal", "social", "gather", "interact", "inclusiv", "public space",
               "public realm", "shared", "neighbo", "resident", "multi-generation", "civic", "kampung",
               "togetherness", "bonding"],
    "cultural": ["heritage", "histor", "conserv", "cultur", "tradition", "vernacular", "shophouse",
                 "restor", "legacy", "adaptive reuse", "adaptive re-use", "monument", "colonial", "the past"],
    "environmental": ["sustainab", "green", "landscap", "garden", "natural ventilation", "passive", "energy",
                      "climat", "tropical", "biophil", "nature", "ecolog", "carbon", "biodivers", "planting",
                      "cross-ventilat", "naturally ventilated", "solar", "rainwater", "environmental"],
    "economic": ["economic", "cost", "budget", "afford", "commercial", "touris", "viab", "maintenance",
                 "business", "retail", "investment", "market", "revenue", "productivity"],
    "technical": ["detail", "craft", "construction", "structur", "engineer", "innovat", "technolog",
                  "prefabricat", "fabricat", "precision", "rigour", "rigor", "modular", "materiality",
                  "execution", "executed", "technical", "inventive"],
    "wellbeing": ["comfort", "wellbeing", "well-being", "wellness", "health", "calm", "seren", "tranquil",
                  "restorative", "daylight", "natural light", "safe", "privacy", "respite", "sanctuary",
                  "healing", "quality of life", "peaceful", "retreat"],
    "contextual": ["context", "neighbourhood", "surrounding", "urban fabric", "streetscape", "sensitiv",
                   "responds to", "response to", "integrat", "setting", "terrain", "topograph", "site",
                   "respectful", "blends", "skyline", "precinct", "adjacent"],
}


def tag_values(text):
    """Codebook keys of every value the text mentions."""
    t = clean(text).lower()
    return [k for k, words in VALUE_WORDS.items()
            if any(re.search(r"\b" + re.escape(w), t) for w in words)]


HEADERS = {"User-Agent": "CommonGround student research project (SUTD x SIA); polite scraper"}
DELAY = 0.6      # seconds between downloads
EXCERPT = 220    # longest excerpt shown on the page, in characters


# ---------- helpers ----------

def fetch(url, refresh=False):
    """Download a page once and keep a copy, so re-runs do not hit the site again."""
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / (hashlib.sha1(url.encode()).hexdigest()[:16] + ".html")
    if f.exists() and not refresh:
        return f.read_text(encoding="utf-8")
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=30)
            if r.status_code == 404:
                return ""
            r.raise_for_status()
            r.encoding = "utf-8"
            f.write_text(r.text, encoding="utf-8")
            time.sleep(DELAY)
            return r.text
        except requests.RequestException as e:
            if attempt == 2:
                print(f"  ! could not load {url}: {e}", file=sys.stderr)
                return ""
            time.sleep(3)


def soup(url, refresh=False):
    return BeautifulSoup(fetch(url, refresh), "html.parser")


def clean(s):
    """Tidy text: plain letters (SIA uses fancy bold unicode in some titles), single spaces."""
    s = unicodedata.normalize("NFKC", s or "").replace(" ", " ")
    return re.sub(r"\s+", " ", s).strip()


def para_text(el):
    """Text of an element, one line per paragraph."""
    if el is None:
        return ""
    ps = [clean(p.get_text(" ", strip=True)) for p in el.find_all("p")]
    ps = [p for p in ps if p]
    return "\n".join(ps) if ps else clean(el.get_text(" ", strip=True))


def excerpt(text, limit=EXCERPT):
    """First sentence or two, cut at a sentence end where possible."""
    text = clean(text)
    if len(text) <= limit:
        return text
    out = ""
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if len(out) + len(sentence) + 1 > limit:
            break
        out = (out + " " + sentence).strip()
    if out:
        return out
    return text[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def key(name):
    return re.sub(r"[^a-z0-9]+", "", clean(name).lower())


def title_case(s):
    s = clean(s)
    return s.title().replace(" Of ", " of ").replace(" The ", " the ") if s.isupper() else s


# ---------- SIA ----------

def sia_years(refresh):
    """[(year, url)] for every SIA Design Awards edition (Gold Medal is a person award, skipped)."""
    out = {}
    for a in soup(SIA_INDEX, refresh).find_all("a", href=re.compile(r"^/awards/[^/]+$")):
        title = clean(a.get_text(" ", strip=True))
        m = re.search(r"(20\d\d)", title) or re.search(r"(20\d\d)", a["href"])
        if not m or "gold medal" in title.lower() or "gold-medal" in a["href"]:
            continue
        out[int(m.group(1))] = urljoin(SIA_INDEX, a["href"])
    return sorted(out.items())


def sia_project(url, refresh):
    s = soup(url, refresh)
    box = s.select_one("main span.font-serif.text-3xl")
    if not box:
        return None
    info = box.parent
    labels = [clean(x.get_text(" ", strip=True)) for x in info.select("div.font-serif > span")]
    labels = [x for x in labels if x]
    text = "\n".join(t for t in (clean(p.get_text(" ", strip=True)) for p in info.find_all("p", recursive=False)) if t)
    firm = ""
    members = info.select(".team-member")
    for role, who in zip(members[0::2], members[1::2]):
        if "architecture firm" in clean(role.get_text()).lower():
            firm = clean(who.get_text(" ", strip=True))
            break
    if key(text) == key(firm):   # a few pages have the firm name where the write-up should be
        text = ""
    slug = url.rstrip("/").rsplit("/", 1)[-1]
    return {
        "name": SIA_NAME_FIXES.get(slug) or clean(box.get_text(" ", strip=True)),
        "level": labels[0] if labels else "",
        "category": labels[1] if len(labels) > 1 else "",
        "firm": firm,
        "text": text,
    }


def scrape_sia(refresh):
    records = []
    for year, year_url in sia_years(refresh):
        links = []
        for a in soup(year_url, refresh).find_all("a", href=re.compile(r"/awards/projects/")):
            u = urljoin(year_url, a["href"])
            if u not in links:
                links.append(u)
        print(f"SIA {year}: {len(links)} project pages")
        for u in links:
            p = sia_project(u, refresh)
            if not p or not p["name"]:
                print(f"  ! nothing readable at {u}", file=sys.stderr)
                continue
            records.append({"src": "sia", "y": year, "url": u, "kind": "writeup", **p})
    return merge_repeats(records)


def merge_repeats(records):
    """SIA lists a project once per award it won that year. Keep one record, with every level."""
    order = ["Design of the Year", "Design Award", "Merit Award"]
    out = {}
    for r in records:
        k = (r["y"], key(r["name"]), key(r["text"]))
        if k not in out:
            out[k] = {**r, "levels": []}
        for lv in (r["level"], r["category"]):
            if lv and lv not in out[k]["levels"]:
                out[k]["levels"].append(lv)
    for r in out.values():
        lv = sorted(r.pop("levels"), key=lambda x: order.index(x) if x in order else len(order))
        awards = [x for x in lv if x in order]
        r["level"] = " + ".join(awards) if awards else (lv[0] if lv else "")
        r["category"] = " · ".join(x for x in lv if x not in order and x != r["level"])
    return list(out.values())


# ---------- PDA ----------

def pda_years(refresh):
    s = soup(PDA_INDEX, refresh)
    years = {int(x.get_text(strip=True)) for x in s.select(".v_selectyear .s_listing span")
             if re.fullmatch(r"20\d\d", x.get_text(strip=True))}
    return sorted(years)


def pda_project(url, refresh):
    s = soup(url, refresh)
    writeup = para_text(s.select_one(".s_writeup .s_content"))
    jury = ""
    tabs = s.select(".s_citations .s_citationsdesktop .s_item")
    bodies = s.select(".s_citations .s_citationdesktop .s_item")
    for tab, body in zip(tabs, bodies):
        if "jury" in clean(tab.get_text(" ", strip=True)).lower():
            jury = para_text(body)
            break
    return writeup, jury


def scrape_pda(refresh):
    records = []
    for year in pda_years(refresh):
        year_url = f"{PDA_INDEX}{year}/"
        cards = soup(year_url, refresh).select(".s_designoftheyear .s_recipient")
        kept = 0
        for c in cards:
            a = c.find("a", href=True)
            if not a:
                continue
            u = a["href"]
            slug = u.rstrip("/").rsplit("/", 1)[-1]
            name = clean(c.h2.get_text(" ", strip=True)) if c.h2 else ""
            firm = clean(c.p.get_text(" ", strip=True)) if c.p else ""
            # some years print a role label in front of the firm ("Designer WOHA Architects")
            firm = re.sub(r"^(Architect/Urban Designer|Architect|Designer)\s+", "", firm)
            firm = firm.replace(" In collaboration with ", " in collaboration with ")
            category = title_case(c.label.get_text(" ", strip=True)) if c.label else ""
            if not (any(w in category.lower() for w in PDA_BUILT) or slug in PDA_ALSO_KEEP):
                continue
            writeup, jury = pda_project(u, refresh)
            records.append({
                "src": "pda", "y": year, "url": u, "name": name, "firm": firm,
                "level": "Design of the Year", "category": category,
                "text": jury or writeup, "kind": "jury" if jury else "writeup",
                "writeup": writeup,
            })
            kept += 1
        print(f"PDA {year}: kept {kept} built projects of {len(cards)} designs")
    return records


# ---------- output ----------

def link_buildings(records):
    """Fill `bid`: keep links already in awards.json, then try exact name matches."""
    by_url, names = {}, {}
    if SITE_AWARDS.exists():
        for o in json.loads(SITE_AWARDS.read_text(encoding="utf-8")):
            if o.get("bid"):
                by_url[o["url"].rstrip("/")] = o["bid"]
    if SITE_BUILDINGS.exists():
        for b in json.loads(SITE_BUILDINGS.read_text(encoding="utf-8")).get("buildings", []):
            for n in [b.get("name"), *(b.get("aliases") or [])]:
                if n:
                    names[key(n)] = b["id"]
    for r in records:
        r["bid"] = by_url.get(r["url"].rstrip("/")) or names.get(key(r["name"]), "")


def write_outputs(records):
    link_buildings(records)
    records.sort(key=lambda r: (-r["y"], r["src"] != "sia", r["name"].lower()))

    site = [{
        "y": r["y"], "name": r["name"], "firm": r["firm"],
        "level": " · ".join(x for x in (r["level"], r["category"]) if x),
        "url": r["url"], "cite": excerpt(r["text"]), "kind": r["kind"],
        "values": tag_values(r["text"]),
        "bid": r["bid"], "src": r["src"],
    } for r in records]
    SITE_AWARDS.write_text(json.dumps(site, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    RAW.mkdir(parents=True, exist_ok=True)
    names = {"sia": "SIA Design Awards", "pda": "President's Design Award"}
    for src in ("sia", "pda"):
        mentions = []
        for r in records:
            if r["src"] != src or not r["text"]:
                continue
            slug = r["url"].rstrip("/").rsplit("/", 1)[-1]
            mentions.append({
                "id": f"{src}-{r['y']}-{slug}", "building_id": r["bid"] or None,
                "group": "expert", "source": f"{src}_award", "source_name": names[src],
                "date": f"{r['y']}-01-01", "text": r["text"], "text_kind": r["kind"],
                "keyword_values": tag_values(r["text"]),
                "url": r["url"], "award_id": f"{src}-{r['y']}-{slug}",
                "award_name": r["name"], "award_level": r["level"], "award_category": r["category"],
                "firm": r["firm"],
            })
        (RAW / f"expert_{src}_award.json").write_text(
            json.dumps(mentions, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print(f"\nWrote {len(site)} winners to {SITE_AWARDS.relative_to(ROOT)}")
    for src in ("sia", "pda"):
        part = [r for r in records if r["src"] == src]
        years = sorted({r["y"] for r in part})
        print(f"  {src.upper()}: {len(part)} winners, {years[0]}-{years[-1]}, "
              f"{sum(1 for r in part if r['text'])} with text, {sum(1 for r in part if r['bid'])} linked to a building")


def main():
    ap = argparse.ArgumentParser(description="Scrape SIA and PDA award winners.")
    ap.add_argument("--refresh", action="store_true", help="download every page again")
    args = ap.parse_args()
    records = scrape_sia(args.refresh) + scrape_pda(args.refresh)
    if len(records) < 50:
        sys.exit("Too few winners found - a site layout may have changed. Nothing written.")
    write_outputs(records)


if __name__ == "__main__":
    main()
