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
# Advertising, not opinion. Words reviewers use about prices ("cheap", "good
# deal", "promotion") are NOT here: real reviews of malls and hawker centres
# use them all the time. Only phrasing that asks the reader to act is.
PROMO = re.compile(
    r"\b(promo code|discount code|coupon code|use (my |our )?code|whats ?app (me|us|now)|"
    r"call (me|us|now)|dm (me|us)|click (here|the link)|limited time offer|"
    r"visit our (website|page|shop)|order now at)\b", re.I)
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
# @handles, but not "@Admiralty" or "@ Middle Road", which mean "at" a place:
# a single capitalised word after @ is left alone.
HANDLE = re.compile(r"(?<![\w@])@(?![A-Z][a-z]+\b(?![_.\d]))[A-Za-z0-9_.]{2,}")
TAG = re.compile(r"<[^>]{1,200}>")
CJK = re.compile(r"[぀-ヿ㐀-䶿一-鿿가-힯]")
LATIN_WORD = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")

# People named in reviews. A name is 1-3 capitalised words after a title, a
# role word or a thank-you. Titles must be capitalised ("Miss Tan", not "a
# miss"), except the Singlish "uncle" / "auntie". Kept narrow on purpose:
# blanking "Bishan Park" would be worse than missing an odd name, and names
# with no title or thank-you ("Marvin from the dining team") are left for the
# AI step, which is told to blank any it sees.
NAME = r"[A-Z][a-z]+(?:\s[A-Z][a-z]+){0,2}"
TITLES = r"Mr|Mrs|Ms|Mdm|Madam|Miss|Dr|Prof|Nurse|Sister|Chef|RN|SN|EN|PSA|Uncle|Auntie|Aunty|uncle|auntie|aunty"
TITLE_NAME = re.compile(rf"\b({TITLES})\.?\s+{NAME}")
ROLE_NAME = re.compile(
    rf"\b((?i:staff|guide|guard|security|officer|manager|cleaner|lady|guy|man|woman|"
    rf"receptionist|ranger|volunteer|driver|cashier|employee)\s+(?i:named|called|by the name of))\s+{NAME}")
NOT_A_PERSON = r"(?!(?:The|This|That|God|Goodness|Heavens|Gardens?|Park|Team|Staff|Everyone|All)\b)"
THANKS_NAME = re.compile(
    rf"\b((?i:special thanks|thanks|thank you|thank|kudos|shout ?out)\s+(?:to\s+)?){NOT_A_PERSON}{NAME}"
    rf"(?=\s+(?:for|and|who|from|at)\b|[!.,])")
# "Thank you [name], Weylin and Edel": names listed straight after a blanked one.
NAME_LIST = re.compile(rf"(\[name\](?:,\s*|\s+and\s+|\s*&\s*)){NOT_A_PERSON}{NAME}\b(?!\s+[A-Z])")

# First names that the patterns above miss, found by people reading the data
# (staff thanked in reviews, people in blog posts). Whole word, case-sensitive.
# Add to this list whenever a name shows up in quotes or tags.
KNOWN_NAMES = ["Mark", "Hima", "Shawn", "Marvin", "Weylin", "Nicole", "Sophia", "Charles", "Leslie", "Valen",
               "Fazail", "Hui Huat", "Pei Si", "Hemlata", "Ling Ling", "Jaeda Aaliyah", "Tom", "Misa", "Yuna",
               "Nurfirdaus", "Huang YunYa", "Austin", "Harrison Xu", "Christine", "Patrick", "Avina", "Sohee Kim",
               "Ridzwan", "Choo Meng Foo", "Maya Vance", "Lim Siew Bee", "Syah", "Nick", "Hwee Li", "Izzy", "Bruce",
               "Jason", "Joe", "carol", "Nazil", "Naimah", "Lydia", "Lyn", "Edna", "Max", "CJ", "isma", "JJ",
               "Kai/Ifah", "Cayden", "Raymond", "Sherwin", "Rahul", "Jasmine Seah", "Safe travels, Mega",
               "Sanga", "SANGAR", "SANGA", "Snoe", "by Snow", "Snow was", "Amy", "Ali", "Darrick", "Sarah"]
KNOWN_NAME = re.compile(r"(?<![\w\[])(?:" + "|".join(sorted(map(re.escape, KNOWN_NAMES), key=len, reverse=True)) + r")(?![\w])")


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
    text = KNOWN_NAME.sub("[name]", text)
    while True:
        listed = NAME_LIST.sub(lambda m: f"{m.group(1)}[name]", text)
        if listed == text:
            return text
        text = listed


def guess_language(text):
    cjk = len(CJK.findall(text))
    latin = sum(len(w) for w in LATIN_WORD.findall(text))
    return "other" if cjk > latin else "en"


def long_enough(text):
    if len(CJK.findall(text)) >= MIN_CJK_CHARS:
        return True
    return len(LATIN_WORD.findall(text)) >= MIN_WORDS


# On a forum, a link usually backs up an opinion ("it's by Safdie <link>"), so
# links are removed from forum posts and the rest is judged as usual. A post
# that was only a link is then too short. On review sites a link stays spam.
FORUM_SOURCES = {"hardwarezone"}
URL = re.compile(r"(?:https?://|www\.)\S+", re.I)


def strip_urls(text):
    return re.sub(r"\s+", " ", URL.sub(" ", text)).strip()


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
            if m.get("source") in FORUM_SOURCES:
                safe = strip_urls(safe)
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
