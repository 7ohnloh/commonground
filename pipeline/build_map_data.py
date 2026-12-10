"""Put real expert (award) numbers into the map's data (owner: Nat).

Run from the repo root:

    python3 pipeline/build_map_data.py           # update cg.json
    python3 pipeline/build_map_data.py --check   # only show what would change

Reads
- src/artifact/data/awards.json   SIA / PDA winners and the values each jury
                                  text mentions (written by scrape_expert.py;
                                  this script never changes it)
- src/artifact/data/cg.json       the buildings and planning areas on the map

What it does
1. Links each winner to a building: the winner's `bid` in awards.json first,
   then an exact name match, then the EXTRA_MATCHES list below.
2. For each linked building:
     E        number of award texts about it
     exp      how many of those texts mention each value, in cg.json "dims" order
     aw       number of SIA / PDA winners
     expReal  true, so the page can tell real expert numbers from sample ones
   P and pub (public side) are left as they are.
3. For each planning area: E and exp change by the same amount as its
   buildings did, and `awards` becomes the sum of its buildings' `aw`.
   Private homes ("private": true) are left out of area totals, as they
   already are in cg.json.
4. Writes cg.json back in the same layout, so the diff only shows the
   numbers that changed. Running it again gives the same result.

Buildings with no SIA / PDA winner keep their sample numbers and get no
`expReal`. Winners that match no building are listed at the end.
"""

import argparse
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AWARDS = ROOT / "src" / "artifact" / "data" / "awards.json"
CG = ROOT / "src" / "artifact" / "data" / "cg.json"
CODEBOOK = ROOT / "pipeline" / "codebook.json"

# Winners whose name differs from the building's name on the map.
# Key: "<SRC> <year> <name as in awards.json>", value: building id in cg.json.
EXTRA_MATCHES = {
    "PDA 2008 LASELLE College of the Arts": "lasl",          # typo on the PDA site
    "PDA 2007 Bishan Community Library": "blib",
    "PDA 2006 Esplanade – Theatres on the Bay": "espl",
    "PDA 2006 Fullerton Hotel & One Fullerton": "full",
    # Part of a building already on the map
    "PDA 2009 Genexis Theatre Fusionopolis": "fusi",
    "SIA 2023 Singtel Waterfront Theatre": "espl",
    # Buildings added to cg.json for their awards (2026-11-23)
    "SIA 2026 MY FIRST SKOOL at 3 Pasir Ris Drive 6": "mfsp",
    "PDA 2025 SJ Campus": "sjc",
    "SIA 2022 The Temasek Shophouse": "tmsk",
    "SIA 2026 The Canopy, 1 and 7 Science Park Drive at Geneo": "cnpy",
    "SIA 2025 St. Joseph Church": "sjch",
    "SIA 2024 Bukit Timah Railway Station & 9 Mile Platform": "btrs",
    "SIA 2024 Church of The Navity of the Blessed Virgin Mary": "cnbvm",  # typo on the SIA site
    "SIA 2022 A Scintillating Tapestry at 61 Robinson Road": "r61",
    "SIA 2022 Additions and Alterations to St James Power Station": "sjps",
    "PDA 2018 Singapore Changi Airport Terminal 4": "t4",
}

# Buildings whose P, E, pub and exp come from a hand-checked case-study sheet
# (src/artifact/data/<id>-case-study/meta.json). Both this script and
# build_public_map_data.py leave those numbers alone; aw is still updated here.
# Every case-study folder counts, so a deep dive made by run_case.py (which copies its
# numbers in with case_sync_map.py) is kept too.
CASE_STUDY = {"mbs"} | {p.parent.name[:-len("-case-study")] for p in CG.parent.glob("*-case-study/meta.json")}

# cg.json "dims" holds labels; the codebook and awards.json use keys.
# Every label except Technical is the codebook label.
LABEL_FIX = {"technical": "Technical"}


def key(name):
    return re.sub(r"[^a-z0-9]+", "", unicodedata.normalize("NFKC", name or "").lower())


def winner_label(r):
    return f"{r['src'].upper()} {r['y']} {r['name']}"


def value_order(dims):
    """Codebook keys in the order cg.json lists the values (the order the page reads)."""
    dims_cb = json.loads(CODEBOOK.read_text(encoding="utf-8"))["dimensions"]
    by_label = {LABEL_FIX.get(d["key"], d["label"]): d["key"] for d in dims_cb}
    missing = [d for d in dims if d not in by_label]
    if missing:
        raise SystemExit(f"cg.json values not in the codebook: {missing}")
    return [by_label[d] for d in dims]


def link(awards, buildings):
    ids = {b["id"] for b in buildings}
    names = {}
    for b in buildings:
        for n in [b["name"], *(b.get("aliases") or [])]:
            names[key(n)] = b["id"]
    for label, bid in EXTRA_MATCHES.items():
        if bid not in ids:
            raise SystemExit(f"EXTRA_MATCHES: no building with id {bid!r} ({label})")

    linked, unmatched = {}, []
    for r in awards:
        bid, how = r.get("bid"), "bid in awards.json"
        if not bid:
            bid, how = names.get(key(r["name"])), "same name"
        if not bid:
            bid, how = EXTRA_MATCHES.get(winner_label(r)), "extra match"
        if bid and bid not in ids:
            raise SystemExit(f"{winner_label(r)}: bid {bid!r} is not a building in cg.json")
        if bid:
            linked.setdefault(bid, []).append((r, how))
        else:
            unmatched.append(r)
    return linked, unmatched


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="show changes, don't write cg.json")
    args = ap.parse_args()

    raw = CG.read_text(encoding="utf-8")
    cg = json.loads(raw)
    awards = json.loads(AWARDS.read_text(encoding="utf-8"))
    order = value_order(cg["dims"])
    buildings = {b["id"]: b for b in cg["buildings"]}
    linked, unmatched = link(awards, cg["buildings"])

    # Buildings
    delta = {}  # area id -> [E change, exp changes]
    print(f"Linked {sum(len(v) for v in linked.values())} winners to {len(linked)} buildings:\n")
    for bid in sorted(linked, key=lambda i: buildings[i]["name"].lower()):
        b, rs = buildings[bid], linked[bid]
        if bid in CASE_STUDY:
            print(f"  {b['name']}  ({bid}): case study, E and exp kept as they are")
            b["aw"] = len(rs)
            continue
        texts = [r for r, _ in rs if r.get("cite") or r.get("values")]
        E = len(texts)
        exp = [sum(k in r["values"] for r in texts) for k in order]
        if not b.get("private"):
            d = delta.setdefault(b["area"], [0, [0] * len(order)])
            d[0] += E - b["E"]
            d[1] = [x + n - o for x, n, o in zip(d[1], exp, b["exp"])]
        print(f"  {b['name']}  ({bid}, {b['area']})")
        for r, how in rs:
            print(f"      {winner_label(r)}  [{how}]")
        if (b["E"], b["exp"], b["aw"]) != (E, exp, len(rs)):
            print(f"      E {b['E']} -> {E}   exp {b['exp']} -> {exp}   aw {b['aw']} -> {len(rs)}")
        b["E"], b["exp"], b["aw"], b["expReal"] = E, exp, len(rs), True

    # Planning areas
    changed_areas = []
    for a in cg["areas"]:
        dE, dexp = delta.get(a["id"], (0, [0] * len(order)))
        new_E = a["E"] + dE
        new_exp = [x + y for x, y in zip(a["exp"], dexp)]
        new_aw = sum(b["aw"] for b in cg["buildings"]
                     if b["area"] == a["id"] and not b.get("private"))
        if min(new_E, *new_exp) < 0:
            raise SystemExit(f"Area {a['id']}: expert counts would go below zero")
        if (a["E"], a["exp"], a["awards"]) != (new_E, new_exp, new_aw):
            changed_areas.append(f"  {a['id']}: E {a['E']} -> {new_E}, awards {a['awards']} -> {new_aw}")
        a["E"], a["exp"], a["awards"] = new_E, new_exp, new_aw
    print(f"\nPlanning areas changed ({len(changed_areas)}):")
    print("\n".join(changed_areas) or "  none")

    print(f"\n{len(unmatched)} winners match no building on the map "
          f"(add a pair to EXTRA_MATCHES to link one):")
    for r in unmatched:
        print(f"  {winner_label(r)}")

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
