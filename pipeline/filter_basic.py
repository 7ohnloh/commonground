"""Step 2a - Basic filters in code, no AI (owner: person 1).

Input:  pipeline/raw/*.json  (raw mentions)
Output: pipeline/raw/filtered.json (same mentions, with filter.status/reason set)

Removed comments are kept in the file with a reason, so the site can still
count and show them.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "pipeline" / "raw"

LINK = re.compile(r"https?://|www\.", re.I)
PHONE = re.compile(r"(\+65[\s-]?)?[689]\d{3}[\s-]?\d{4}")
PROMO = re.compile(r"\b(promo|discount|deal|whatsapp|call now)\b", re.I)


def words(text):
    return re.findall(r"[A-Za-z一-鿿]+", text)


def basic_filter(m, seen):
    text = (m.get("text") or "").strip()
    if len(words(text)) < 4:
        return "too_short"
    if LINK.search(text) or PHONE.search(text) or PROMO.search(text):
        return "spam"
    key = (m["building_id"], re.sub(r"\W+", " ", text.lower()).strip())
    if key in seen:
        return "duplicate"
    seen.add(key)
    return None


def main():
    mentions = []
    for f in sorted(RAW.glob("public_*.json")) + sorted(RAW.glob("expert_*.json")):
        mentions += json.loads(f.read_text())
    seen = set()
    for m in mentions:
        reason = basic_filter(m, seen) if m["group"] == "public" else None
        m["filter"] = {"status": "removed" if reason else "kept", "reason": reason}
        # TODO: blank personal names (PDPA) and translate non-English text here
    (RAW / "filtered.json").write_text(json.dumps(mentions, indent=2, ensure_ascii=False))
    print(f"{sum(m['filter']['status'] == 'kept' for m in mentions)} kept of {len(mentions)}")


if __name__ == "__main__":
    main()
