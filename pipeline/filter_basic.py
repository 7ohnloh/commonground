"""Step 2a - Basic filters in code, no AI (owner: person 1, Dae).

Input:  pipeline/raw/public_*.json and pipeline/raw/expert_*.json (raw mentions)
Output: pipeline/raw/filtered.json (same mentions, with filter.status/reason set)

Run from the repo root:

    python3 pipeline/filter_basic.py

What it does to PUBLIC comments (expert text is passed through untouched):
- Cleans the text: HTML entities, stray tags, repeated whitespace.
- Blanks personal details (PDPA): @handles, emails, and people's names in
  common review phrasings ("thanks to Mr Tan", "staff named Aisha") become
  "[name]" / "[email]". Reviewer names are never scraped in the first place.
- Removes, with a reason the site can count:
    too_short  fewer than 4 words (Chinese/Japanese/Korean: 8 characters)
    spam       links, Singapore phone numbers, promo wording
    duplicate  same text for the same building, after normalising case,
               punctuation and whitespace (first copy kept)
- Sets `language` when the scraper did not ("en" or "other"). Non-English
  comments are kept; Google already translates them (`original_text` holds
  the original). Anything still not in English is left for the AI step.

Removed comments stay in the file with a reason, so the site can still count
and show them.
"""

import html
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "pipeline" / "raw"

MIN_WORDS = 4
MIN_CJK_CHARS = 8

LINK = re.compile(r"https?://|www\.|\b[\w-]+\.(com|sg|net|org|io|co)\b(/|\s|$)", re.I)
PHONE = re.compile(r"(?<!\d)(\+?65[\s-]?)?[3689]\d{3}[\s-]?\d{4}(?!\d)")
PROMO = re.compile(
    r"\b(promo(tion)? code|promo|discount|deal(s)?|whats ?app|call now|dm (me|us)|"
    r"follow (me|us)|subscribe|use code|giveaway|click here|limited offer|"
    r"best price|cheap(est)? (price|rate)s?|book now)\b", re.I)
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
HANDLE = re.compile(r"(?<![\w@])@[A-Za-z0-9_.]{2,}")
TAG = re.compile(r"<[^>]{1,200}>")
CJK = re.compile(r"[぀-ヿ㐀-䶿一-鿿가-힯]")
LATIN_WORD = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")

# People named in reviews. A name is 1-2 capitalised words after a title or a
# role word. Kept narrow on purpose: blanking "Bishan Park" would be worse than
# missing an odd name, and the AI step is told to blank any it sees too.
NAME = r"[A-Z][a-z]+(?:\s[A-Z][a-z]+)?"
TITLE_NAME = re.compile(rf"\b((?i:Mr|Mrs|Ms|Mdm|Madam|Miss|Dr|Uncle|Auntie|Aunty))\.?\s+{NAME}")
ROLE_NAME = re.compile(
    rf"\b((?i:staff|guide|guard|security|officer|manager|cleaner|lady|guy|man|woman|"
    rf"receptionist|ranger|volunteer|driver|cashier|employee)\s+(?i:named|called|by the name of))\s+{NAME}")
THANKS_NAME = re.compile(rf"\b((?i:thanks|thank you|kudos|shout ?out|special thanks)\s+(?:to\s+)?)(?!The\b|This\b|Gardens?\b|Park\b){NAME}(?=\s+(?:for|and|who|from|at)\b|[!.,])")


def clean(text):
    text = html.unescape(text or "")
    text = TAG.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def redact(text):
    text = EMAIL.sub("[email]", text)
    text = HANDLE.sub("@[name]", text)
    text = TITLE_NAME.sub(lambda m: f"{m.group(1)} [name]", text)
    text = ROLE_NAME.sub(lambda m: f"{m.group(1)} [name]", text)
    text = THANKS_NAME.sub(lambda m: f"{m.group(1)}[name]", text)
    return text


def guess_language(text):
    cjk = len(CJK.findall(text))
    latin = sum(len(w) for w in LATIN_WORD.findall(text))
    return "other" if cjk > latin else "en"


def long_enough(text):
    if len(CJK.findall(text)) >= MIN_CJK_CHARS:
        return True
    return len(LATIN_WORD.findall(text)) >= MIN_WORDS


def is_spam(text):
    # Strip what redact() put in so "[email]" doesn't look like a domain.
    t = text.replace("[email]", "")
    return bool(LINK.search(t) or PHONE.search(t) or PROMO.search(t))


def norm(text):
    return re.sub(r"\W+", " ", text.lower()).strip()


def basic_filter(m, seen):
    text = m["text"]
    if not long_enough(text):
        return "too_short"
    if is_spam(text):
        return "spam"
    key = (m["building_id"], norm(text))
    if key in seen:
        return "duplicate"
    seen.add(key)
    return None


def main():
    mentions = []
    files = sorted(RAW.glob("public_*.json")) + sorted(RAW.glob("expert_*.json"))
    if not files:
        print(f"no raw files in {RAW.relative_to(ROOT)}; run the scrapers first")
        return
    for f in files:
        mentions += json.loads(f.read_text(encoding="utf-8"))

    seen, reasons, redacted = set(), Counter(), 0
    for m in mentions:
        if m["group"] == "public":
            text = clean(m.get("text"))
            safe = redact(text)
            redacted += safe != text
            m["text"] = safe
            if m.get("original_text"):
                m["original_text"] = redact(clean(m["original_text"]))
            m.setdefault("language", None)
            m["language"] = m["language"] or guess_language(safe)
            reason = basic_filter(m, seen)
        else:
            reason = None
        m["filter"] = {"status": "removed" if reason else "kept", "reason": reason}
        if reason:
            reasons[reason] += 1

    (RAW / "filtered.json").write_text(json.dumps(mentions, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    kept = sum(m["filter"]["status"] == "kept" for m in mentions)
    detail = ", ".join(f"{n} {r}" for r, n in reasons.most_common()) or "none"
    print(f"{kept} kept of {len(mentions)} (removed: {detail}; personal details blanked in {redacted})")


if __name__ == "__main__":
    main()
