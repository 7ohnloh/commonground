"""Export real quotes with source links for the building pages (owner: Dae).

Reads the comments and expert texts kept by filter_basic.py
(pipeline/raw/filtered.json) and writes src/artifact/data/quotes.json, which
the "Sources behind this" list on each building page shows instead of its
sample quotes.

It also writes, per building, up to MAX_PER_VALUE real quotes for each value
("values", keyed by the value name in cg.json "dims"), taken from comments that
classify.py tagged with that value: the sentence holding the tag's evidence.
The building page shows these instead of its sample quotes. This needs
pipeline/raw/tagged.json (classify.py); without it "values" is left out.

Run from the repo root, after the scrapers and filter_basic.py (and classify.py):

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

import build_map_data  # Nat's script: value names -> codebook keys

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "pipeline" / "raw"
OUT = ROOT / "src" / "artifact" / "data" / "quotes.json"
BUILDINGS = ROOT / "public" / "data" / "buildings.json"
CG = ROOT / "src" / "artifact" / "data" / "cg.json"

MAX_PUBLIC = 8
MAX_EXPERT = 6
MAX_WORDS = 45
MIN_WORDS = 8
MAX_PER_VALUE = 3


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


def around(text, evidence, max_words=MAX_WORDS):
    """The sentence(s) of text that hold the evidence, cut to about max_words words."""
    text = re.sub(r"\s+", " ", text).strip()
    sentences = re.split(r"(?<=[.!?])\s+", text)
    hit = next((i for i, s in enumerate(sentences) if evidence.lower() in s.lower()), None)
    if hit is None:
        return excerpt(text, max_words)
    out = sentences[hit]
    if len(out.split()) > max_words:  # one long sentence: a window around the evidence
        words = out.split()
        at = len(out[:out.lower().index(evidence.lower())].split())
        start = max(0, at - max_words // 3)
        return ("…" if start else "") + " ".join(words[start:start + max_words]) + "…"
    return out


def pick_values(mentions, dims, keys, names):
    """{value name: up to MAX_PER_VALUE quotes}, from tagged public comments, sources taking turns."""
    out = {}
    for label, key in zip(dims, keys):
        tagged = [(m, t) for m in mentions for t in (m.get("tags") or []) if t["dimension"] == key]
        # Positive first, then comments that name the building, then the most specific evidence
        tagged.sort(key=lambda mt: (mt[1]["polarity"] == "+", score(mt[0], names)[0], len(mt[1]["evidence"].split())),
                    reverse=True)
        by_source, seen = defaultdict(list), set()
        for m, t in tagged:
            if m["id"] not in seen:
                seen.add(m["id"])
                by_source[m["source"]].append((m, t))
        picked = []
        while len(picked) < MAX_PER_VALUE and any(by_source.values()):
            for s in sorted(by_source, key=lambda s: -len(by_source[s])):
                if by_source[s] and len(picked) < MAX_PER_VALUE:
                    picked.append(by_source[s].pop(0))
        if picked:
            out[label] = [{"text": around(m["text"], t["evidence"]), "polarity": t["polarity"],
                           "source": m.get("source_name") or m.get("source"), "url": safe_url(m.get("url"))}
                          for m, t in picked]
    return out


def build(mentions, buildings, dims=(), keys=()):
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
        values = pick_values(sides["pub"], dims, keys, names) if dims else {}
        if items or values:
            out[bid] = {"public_total": len(sides["pub"]), "expert_total": len(sides["exp"]), "items": items}
            if values:
                out[bid]["values"] = values
    return out


def main():
    tagged = RAW / "tagged.json"
    filtered = tagged if tagged.exists() else RAW / "filtered.json"
    if not filtered.exists():
        raise SystemExit("pipeline/raw/filtered.json not found: run the scrapers and filter_basic.py first")
    mentions = json.loads(filtered.read_text(encoding="utf-8"))
    buildings = {b["id"]: b for b in json.loads(BUILDINGS.read_text(encoding="utf-8"))}
    for b in json.loads(CG.read_text(encoding="utf-8"))["buildings"]:
        if b.get("private") and b["id"] not in buildings:
            buildings[b["id"]] = {"id": b["id"], "name": b["name"], "aliases": [], "private": True}
    dims = json.loads(CG.read_text(encoding="utf-8"))["dims"]
    keys = build_map_data.value_order(dims) if filtered == tagged else []
    print(f"reading {filtered.relative_to(ROOT)}" + ("" if keys else " (no tags yet: no per-value quotes)"))
    data = build(mentions, buildings, dims if keys else (), keys)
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
