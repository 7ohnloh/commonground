"""Put a deep dive's numbers on the heat map and in Value shapes (owner: John).

    python3 pipeline/case_sync_map.py <building id>          # e.g. fortune-centre
    python3 pipeline/case_sync_map.py <building id> --check  # show the changes, don't write cg.json

The deep-dive page counts values from the case-study sheet (data/<id>-case-study/meta.json), where every
comment is tagged one by one. The map, the map popup and Value shapes read cg.json, which the general tagging
fills. This step copies the case-study counts into the building's entry in cg.json (P, E, pub, exp), so all of
them show the same numbers, and moves the building's planning area by the same amounts (private homes have no
area numbers). build_map_data.py and build_public_map_data.py leave every case-study building's counts alone
(their CASE_STUDY set), so a later re-run of the map scripts keeps them.

run_case.py runs this as its last data step. Only the counts of this one building and its area change; the
rest of cg.json is written back exactly as it was (json.dumps indent=1, as the map scripts write it).
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "src" / "artifact" / "data"
CG = DATA / "cg.json"


def case_counts(meta, dims):
    """(P, E, pub, exp) from a case study's meta.json, in the order of cg.json "dims"."""
    bv = meta["by_value"]
    missing = [d for d in dims if d not in bv]
    if missing:
        raise SystemExit(f"meta.json has no counts for: {', '.join(missing)}")
    pub = [bv[d]["public"]["comments"] for d in dims]
    exp = [bv[d]["expert"]["comments"] for d in dims]
    return meta["counts"]["public_comments"], meta["counts"]["expert_texts"], pub, exp


def apply(cg, bid, P, E, pub, exp):
    """Write the counts into cg (in place). Returns lines saying what changed (empty when nothing did)."""
    b = next((x for x in cg["buildings"] if x["id"] == bid), None)
    if b is None:
        raise SystemExit(f"No building with id {bid!r} in cg.json")
    old = (b["P"], b["E"], b["pub"], b["exp"])
    if old == (P, E, pub, exp) and b.get("pubReal") and b.get("pubTagged") and (b.get("expReal") or not E):
        return []
    out = [f"  {b['name']} ({bid}): P {b['P']} -> {P}   E {b['E']} -> {E}",
           f"      pub {b['pub']} -> {pub}", f"      exp {b['exp']} -> {exp}"]
    if not b.get("private"):
        a = next((x for x in cg["areas"] if x["id"] == b["area"]), None)
        if a is not None:
            # take out what the area held for this building and put the new numbers in (never below zero)
            nP, nE = max(0, a["P"] - b["P"]) + P, max(0, a["E"] - b["E"]) + E
            npub = [max(0, x - o) + n for x, o, n in zip(a["pub"], b["pub"], pub)]
            nexp = [max(0, x - o) + n for x, o, n in zip(a["exp"], b["exp"], exp)]
            out.append(f"  area {a['id']}: P {a['P']} -> {nP}   E {a['E']} -> {nE}")
            a["P"], a["E"], a["pub"], a["exp"] = nP, nE, npub, nexp
    b["P"], b["E"], b["pub"], b["exp"] = P, E, pub, exp
    b["pubReal"], b["pubTagged"] = True, True
    if E:
        b["expReal"] = True
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("bid", help="building id in cg.json")
    ap.add_argument("--check", action="store_true", help="show changes, don't write cg.json")
    a = ap.parse_args(argv)
    meta_path = DATA / f"{a.bid}-case-study" / "meta.json"
    if not meta_path.exists():
        raise SystemExit(f"{meta_path.relative_to(ROOT)} not found: run case_export_sheet.py first")
    raw = CG.read_text(encoding="utf-8")
    cg = json.loads(raw)
    counts = case_counts(json.loads(meta_path.read_text(encoding="utf-8")), cg["dims"])
    changed = apply(cg, a.bid, *counts)
    if not changed:
        print(f"Map numbers for {a.bid} already match its deep dive.")
        return 0
    print("Map numbers set from the deep dive:\n" + "\n".join(changed))
    out = json.dumps(cg, ensure_ascii=False, indent=1)
    if a.check:
        print("--check: cg.json not written.")
    else:
        CG.write_text(out, encoding="utf-8")
        print(f"Wrote {CG.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
