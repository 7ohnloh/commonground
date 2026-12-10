"""Put real public numbers into the map's data (owner: Dae).

The public-side partner of build_map_data.py (Nat), which does the same for
the expert side. Run from the repo root, after the scrapers and filter_basic.py
(and classify.py, once it has run):

    python3 pipeline/build_public_map_data.py           # update cg.json
    python3 pipeline/build_public_map_data.py --check   # only show what would change

Reads
- pipeline/raw/tagged.json        public comments with AI value tags, from
                                  classify.py, if it exists; otherwise
- pipeline/raw/filtered.json      public comments kept by filter_basic.py
- src/artifact/data/cg.json       the buildings and planning areas on the map

What it does, for each building with at least one kept public comment:
  P          number of kept public comments about it (real)
  pubReal    true: P is real
  pub        per value, in cg.json "dims" order:
             - if the comments have AI tags: how many comments mention each
               value (real), and pubTagged is set to true
             - if not: the building's SAMPLE pattern, scaled so it matches the
               real P (sample shares, real total); pubTagged stays unset
  E, exp, aw and expReal (expert side, build_map_data.py) are left as they are.

Why not keyword matching for pub: the expert keyword lists (scrape_expert.py)
match only 3-33% of public comments, because the public writes "so peaceful",
"cheap", "otters", not "biophilic" or "massing". Counting with them would make
the public side look far less value-rich than it is.

Planning areas: the changed buildings' old numbers are taken out of the area and
their real numbers put in (the rest of the area, still sample, never below zero). Private homes never get public numbers.
Writes cg.json in the same layout, so the diff shows only numbers that
changed. Running it again gives the same result.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import build_map_data  # Nat's script: value order and file layout

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "pipeline" / "raw"
CG = build_map_data.CG


def public_counts(mentions, order):
    """{building id: (P, pub list or None)} from kept public comments. pub is
    None unless every kept comment for that building has AI tags."""
    P = defaultdict(int)
    pub = defaultdict(lambda: [0] * len(order))
    untagged = set()
    for m in mentions:
        if m.get("group") != "public" or (m.get("filter") or {}).get("status") != "kept":
            continue
        bid = m["building_id"]
        P[bid] += 1
        if "tags" not in m:
            untagged.add(bid)
            continue
        found = {t["dimension"] for t in m["tags"] or []}
        for i, k in enumerate(order):
            if k in found:
                pub[bid][i] += 1
    return {bid: (P[bid], None if bid in untagged else pub[bid]) for bid in P}


def scaled(sample, old_total, new_total):
    """The sample pattern, resized to a new total (each value can't exceed the total)."""
    if not old_total:
        return [0] * len(sample)
    return [min(new_total, round(v * new_total / old_total)) for v in sample]


def apply(cg, counts, order, log=print):
    """Write real public numbers into cg (in place). Returns (buildings changed, areas changed).

    Planning areas: what the area held for the changed buildings is taken out and
    their real numbers are put in. The sample areas are not always consistent with
    their buildings (e.g. ROCHOR's sample P is lower than the sum of its buildings'),
    so the part left after taking a building out is never allowed below zero."""
    old = {}  # area id -> [P of changed buildings before, pub before, P after, pub after]
    changed_b = []
    for b in cg["buildings"]:
        if b["id"] not in counts or b.get("private") or b["id"] in build_map_data.CASE_STUDY:
            continue
        P, tagged = counts[b["id"]]
        pub = tagged if tagged is not None else scaled(b["pub"], b["P"], P)
        if (b["P"], b["pub"], b.get("pubReal"), b.get("pubTagged")) != (P, pub, True, tagged is not None or None):
            changed_b.append(f"  {b['name']} ({b['id']}): P {b['P']} -> {P}   pub {b['pub']} -> {pub}")
        d = old.setdefault(b["area"], [0, [0] * len(order), 0, [0] * len(order)])
        d[0] += b["P"]
        d[1] = [x + v for x, v in zip(d[1], b["pub"])]
        d[2] += P
        d[3] = [x + v for x, v in zip(d[3], pub)]
        b["P"], b["pub"], b["pubReal"] = P, pub, True
        if tagged is not None:
            b["pubTagged"] = True
        else:
            b.pop("pubTagged", None)

    changed_a = []
    for a in cg["areas"]:
        if a["id"] not in old:
            continue
        oP, opub, nP, npub = old[a["id"]]
        new_P = max(0, a["P"] - oP) + nP
        new_pub = [max(0, x - o) + n for x, o, n in zip(a["pub"], opub, npub)]
        if (new_P, new_pub) == (a["P"], a["pub"]):
            continue
        clipped = a["P"] < oP or any(x < o for x, o in zip(a["pub"], opub))
        changed_a.append(f"  {a['id']}: P {a['P']} -> {new_P}" + ("  (sample area was smaller than its buildings)" if clipped else ""))
        a["P"], a["pub"] = new_P, new_pub
    return changed_b, changed_a


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="show changes, don't write cg.json")
    args = ap.parse_args()

    filtered = RAW / "tagged.json" if (RAW / "tagged.json").exists() else RAW / "filtered.json"
    if not filtered.exists():
        raise SystemExit("pipeline/raw/filtered.json not found: run the scrapers and filter_basic.py first")
    print(f"Reading {filtered.relative_to(ROOT)}")
    raw = CG.read_text(encoding="utf-8")
    cg = json.loads(raw)
    order = build_map_data.value_order(cg["dims"])
    counts = public_counts(json.loads(filtered.read_text(encoding="utf-8")), order)

    unknown = sorted(set(counts) - {b["id"] for b in cg["buildings"]})
    changed_b, changed_a = apply(cg, counts, order)
    real = [b for b in cg["buildings"] if b.get("pubReal")]
    tagged = [b for b in real if b.get("pubTagged")]
    print(f"Real public totals for {len(real)} of {len(cg['buildings'])} buildings "
          f"({sum(b['P'] for b in real)} comments); real per-value numbers for {len(tagged)} "
          f"(the rest keep their sample pattern until classify.py has tagged them).")
    print(f"\nBuildings changed ({len(changed_b)}):")
    print("\n".join(changed_b) or "  none")
    print(f"\nPlanning areas changed ({len(changed_a)}):")
    print("\n".join(changed_a) or "  none")
    thin = [b["name"] for b in real if b["P"] < 30]
    if thin:
        print(f"\n{len(thin)} of these have fewer than 30 comments, so the map shows them as thin evidence.")
    if unknown:
        print(f"\nComments for buildings not in cg.json (ignored): {', '.join(unknown)}")

    out = json.dumps(cg, ensure_ascii=False, indent=1)
    if out == raw:
        print("\ncg.json is already up to date.")
    elif args.check:
        print("\n--check: cg.json not written.")
    else:
        CG.write_text(out, encoding="utf-8")
        print(f"\nWrote {CG.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
