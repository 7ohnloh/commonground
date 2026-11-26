"""Export real quotes with source links for the building pages (owner: Dae).

Reads the comments and expert texts kept by filter_basic.py
(pipeline/raw/filtered.json) and writes src/artifact/data/quotes.json, which
the "Sources behind this" list on each building page shows instead of its
sample quotes.

Run from the repo root, after the scrapers and filter_basic.py:

    python3 pipeline/export_quotes.py

Per building it keeps up to MAX_PUBLIC public quotes, spread across sources
(Google, HardwareZone, HappyCow ...), and up to MAX_EXPERT expert texts.
Each quote is a short excerpt (about MAX_WORDS words, cut at a sentence end)
with a link to the original post, review or article, so readers can check it.

Privacy and terms
- Reviewer names are never stored; names inside public comments are already
  blanked by filter_basic.py.
- Touching Eden House texts were stripped of location and resident details
  by scrape_web.py before they reached filtered.json.
- Only short excerpts are published, always with a link to the source.
"""

import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "pipeline" / "raw"
OUT = ROOT / "src" / "artifact" / "data" / "quotes.json"
BUILDINGS = ROOT / "public" / "data" / "buildings.json"
CG = ROOT / "src" / "artifact" / "data" / "cg.json"

MAX_PUBLIC = 8
MAX_EXPERT = 6
MAX_WORDS = 45
MIN_WORDS = 8


def excerpt(text, max_words=MAX_WORDS):
    """The first sentences of a text, up to about max_words words."""
    text = re.sub(r"\s+", " ", text).strip()
    words = text.split()
    if len(words) <= max_words:
        return text
    out = ""
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if out and len((out + " " + sentence).split()) > max_words:
            break
        out = (out + " " + sentence).strip()
    if len(out.split()) > max_words or not out:
        out = " ".join(words[:max_words])
    return out.rstrip(" ,;:") + ("" if out.endswith((".", "!", "?")) else "…")


def safe_url(url):
    return url if isinstance(url, str) and re.match(r"https?://", url) else None


def names_for(building):
    return [n.lower() for n in [building["name"], *building.get("aliases", [])] if n]


def score(m, names):
    """Rank quotes: ones that name the building first, then a useful length, then newest."""
    text = m["text"].lower()
    words = len(m["text"].split())
    names_it = any(n in text for n in names)
    good_length = 15 <= words <= 150
    return (names_it, good_length, m.get("date") or "")


def pick_public(mentions, names, limit=MAX_PUBLIC):
    """Up to `limit` quotes, taking turns between sources so one site can't fill the list."""
    by_source = defaultdict(list)
    for m in sorted(mentions, key=lambda m: score(m, names), reverse=True):
        by_source[m["source"]].append(m)
    order = sorted(by_source, key=lambda s: -len(by_source[s]))
    out = []
    while len(out) < limit and any(by_source.values()):
        for s in order:
            if by_source[s] and len(out) < limit:
                out.append(by_source[s].pop(0))
    return out


def item(m, side):
    return {"side": side, "source": m.get("source_name") or m.get("source"), "date": m.get("date"),
            "text": excerpt(m["text"]), "url": safe_url(m.get("url"))}


def build(mentions, buildings):
    kept = defaultdict(lambda: {"pub": [], "exp": []})
    for m in mentions:
        if (m.get("filter") or {}).get("status") != "kept" or not m.get("text"):
            continue
        if len(m["text"].split()) < MIN_WORDS or not safe_url(m.get("url")):
            continue  # nothing to show, or nothing to link to
        kept[m["building_id"]]["pub" if m["group"] == "public" else "exp"].append(m)

    out = {}
    for bid, sides in kept.items():
        b = buildings.get(bid)
        if b is None:
            continue
        if b.get("private"):
            sides["pub"] = []  # never public comments about a private home
        names = names_for(b)
        pub = pick_public(sides["pub"], names)
        exp = sorted(sides["exp"], key=lambda m: m.get("date") or "", reverse=True)[:MAX_EXPERT]
        items = [item(m, "pub") for m in pub] + [item(m, "exp") for m in exp]
        if items:
            out[bid] = {"public_total": len(sides["pub"]), "expert_total": len(sides["exp"]), "items": items}
    return out


def main():
    filtered = RAW / "filtered.json"
    if not filtered.exists():
        raise SystemExit("pipeline/raw/filtered.json not found: run the scrapers and filter_basic.py first")
    mentions = json.loads(filtered.read_text(encoding="utf-8"))
    buildings = {b["id"]: b for b in json.loads(BUILDINGS.read_text(encoding="utf-8"))}
    for b in json.loads(CG.read_text(encoding="utf-8"))["buildings"]:
        if b.get("private") and b["id"] not in buildings:
            buildings[b["id"]] = {"id": b["id"], "name": b["name"], "aliases": [], "private": True}
    data = build(mentions, buildings)
    OUT.write_text(json.dumps({
        "generated": date.today().isoformat(),
        "note": "Real excerpts with source links, written by pipeline/export_quotes.py. Do not edit by hand.",
        "buildings": dict(sorted(data.items())),
    }, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    n_items = sum(len(v["items"]) for v in data.values())
    print(f"wrote {n_items} quotes for {len(data)} buildings to {OUT.relative_to(ROOT)}")
    for bid in ("fortune-centre", "mbs", "bamk", "kadm", "touching-eden-house", "wcc"):
        v = data.get(bid)
        print(f"  {bid:20} " + (f"{sum(i['side'] == 'pub' for i in v['items'])} public, "
                                 f"{sum(i['side'] == 'exp' for i in v['items'])} expert shown "
                                 f"(of {v['public_total']} / {v['expert_total']})" if v else "no quotes"))


if __name__ == "__main__":
    main()
