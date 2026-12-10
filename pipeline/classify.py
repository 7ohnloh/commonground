"""Step 3 - Tag comments with the 10 value dimensions, using Claude (owner: person 3, John).

First version written by Dae so the heat map's public side can use real
per-value numbers; John, please review and change freely (it's your step).

Run from the repo root, after filter_basic.py, with an Anthropic API key
(ANTHROPIC_API_KEY in .env, or `ant auth login`):

    python3 pipeline/classify.py --dry-run          # how many comments, rough cost, no API calls
    python3 pipeline/classify.py --limit 40         # a small trial: check the tags by hand first
    python3 pipeline/classify.py                    # everything not tagged yet (asks before spending)
    python3 pipeline/classify.py --only mbs fortune-centre

Input:  pipeline/raw/filtered.json  (kept PUBLIC comments; expert texts are passed through)
Output: pipeline/raw/tagged.json    (same mentions, plus for each kept public comment:
          "tags": [{"dimension": <codebook key>, "polarity": "+"|"-", "evidence": "<exact words>"}]
          and, if Claude judges it is not about the place at all,
          "filter": {"status": "removed", "reason": "off_topic"})
Then:   python3 pipeline/build_public_map_data.py   (real per-value numbers on the map)

Each tag: {"dimension": <codebook key>, "polarity": "+" | "-", "evidence": "<exact words from the comment>"}
"Stunning facade, but so hot inside" ->
  [{"dimension": "aesthetic", "polarity": "+", "evidence": "Stunning facade"},
   {"dimension": "wellbeing", "polarity": "-", "evidence": "so hot inside"}]

How it works
- Comments go to Claude in batches of BATCH_SIZE, with the codebook in a cached
  system prompt, and come back as JSON that must match a schema (structured
  output), so every dimension is a real codebook key.
- A tag whose evidence is not copied from the comment is dropped.
- Results are saved per comment in pipeline/raw/tags_cache.json, keyed by the
  comment's id and text, so a re-run only pays for new or changed comments.
- The off-topic check (food price only, a pasted news article, chatter that
  says nothing about the place) overlaps with filter_ai.py; it's here so one
  call does both. Removed comments stay in the file with reason off_topic.

Check the tags against the ~100 hand-labelled comments before trusting the
numbers on the map.

Case-study mode (the deep dives; see "Case study data collection SOP")
    python3 pipeline/classify.py --case reference/<slug>-sheet.xlsx --dry-run   # what would be tagged, rough cost
    python3 pipeline/classify.py --case reference/<slug>-sheet.xlsx             # tag, write <slug>-sheet-tagged.xlsx
    python3 pipeline/classify.py --case reference/mbs-sheet.xlsx --compare      # re-tag MBS, compare with its sheet

- Reads the sheet's Comments, Features and Tags tabs. Every comment or expert text with no Tags rows
  yet is sent to Claude with the SOP's Stage 4 rules, the building's feature list and about 12 tagged
  comments from the example sheet (default reference/mbs-sheet.xlsx) as worked examples.
- Each result is Tags rows: feature + values (+ or the minus sign) + exact-word evidence. Rows whose
  evidence is not in the text, or whose feature is not on the list, are dropped. Claude marks rows a
  person should check; the reason goes in a "Check (classify.py)" column, so the review is only those.
- Writes a copy of the sheet (never the original), Tagged by "Claude (classify.py)". Results are cached
  in pipeline/raw/case_<slug>_cache.json, so re-runs only pay for new or changed texts.
- No API key? --export DIR writes the rules and the texts in batches; tag them in Claude Code (on a
  Claude subscription) into DIR/answer_NN.json, then run the same command with --import DIR instead of
  --export. The answers go through the same checks and end in the same sheet copy (or comparison).
- --compare re-tags comments that already have rows (minus the examples) and prints how often the
  script agrees with the sheet. That checks consistency with the sheet, not accuracy against
  independent human tags.
Needs openpyxl (pip install -r pipeline/requirements.txt).
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "pipeline" / "raw"
CODEBOOK = json.loads((ROOT / "pipeline" / "codebook.json").read_text(encoding="utf-8"))
DIM_KEYS = [d["key"] for d in CODEBOOK["dimensions"]]

MODEL = "claude-opus-5-5"
EFFORT = "medium"          # reading short, informal comments; raise to "high" if a trial shows misses
BATCH_SIZE = 20
MAX_TOKENS = 16000
# Rough cost per comment for --dry-run (input incl. a share of the system prompt, plus output
# with thinking), from Claude Opus 5.5 prices ($4 / $20 per million tokens). A guide, not a quote.
EST_USD_PER_COMMENT = 0.004


def load_env():
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv(ROOT / ".env")


def system_prompt():
    dims = "\n".join(f"- {d['key']} ({d['label']}): {d['definition']} Example: \"{d['example']}\""
                     for d in CODEBOOK["dimensions"])
    return f"""You tag what members of the public say about a building or place in Singapore with the value dimensions below. The tags feed a research map that compares what the public and architecture experts care about, so accuracy matters more than coverage.

Dimensions:
{dims}

For each comment:
- Tag only what the comment actually says about the building or place. A comment can have zero, one or several tags. Never guess from the building's reputation.
- "evidence" must be words copied exactly from the comment (a short phrase, not the whole comment).
- polarity is "+" when the comment values that quality, "-" when it criticises its absence or failure ("so hot inside" is wellbeing "-").
- Comments are often informal, Singlish, or translated. Read them generously: "so shiok to chill here" is wellbeing "+"; "food got no soul" about a new hawker centre is place_attachment "-".
- Food, prices and shops count only when the comment ties them to the place: "cheap vegetarian food, my go-to since young" is economic and place_attachment; "the laksa was bland" alone has no tag.
- A review of food or a stall inside the place still counts when it shows: social life there (meeting or catching up with friends or family, a regular weekly lunch, a hangout, eating with colleagues) -> social; local or Singapore food culture (hawker food, local or heritage dishes such as laksa, nasi lemak or lei cha, affordable local fare, "eat like a local") -> cultural. "We come every Saturday for lunch with the family" is social; "affordable hawker classics like mee rebus" is cultural.
- off_topic is true only when the comment says nothing about the place itself: a pasted news article, a promotion, an argument with another forum user, or a dish review with no word about the place. A short but real opinion about the place is not off topic.
- Names of people have been replaced with [name]; ignore them."""


SCHEMA = {
    "type": "object",
    "properties": {
        "results": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "off_topic": {"type": "boolean"},
                    "tags": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "dimension": {"type": "string", "enum": DIM_KEYS},
                                "polarity": {"type": "string", "enum": ["+", "-"]},
                                "evidence": {"type": "string"},
                            },
                            "required": ["dimension", "polarity", "evidence"],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": ["id", "off_topic", "tags"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["results"],
    "additionalProperties": False,
}


def cache_key(m):
    return m["id"] + ":" + hashlib.sha1(m["text"].encode("utf-8")).hexdigest()[:12]


def clean_tags(tags, text):
    """Keep tags whose evidence really is in the comment; one tag per dimension and polarity."""
    out, seen, low = [], set(), text.lower()
    for t in tags:
        ev = (t.get("evidence") or "").strip()
        if t.get("dimension") not in DIM_KEYS or t.get("polarity") not in ("+", "-") or not ev:
            continue
        if ev.lower() not in low:
            continue  # not copied from the comment
        k = (t["dimension"], t["polarity"])
        if k not in seen:
            seen.add(k)
            out.append({"dimension": t["dimension"], "polarity": t["polarity"], "evidence": ev})
    return out


def tag_batch(client, batch, building_names):
    """{comment id: {"off_topic": bool, "tags": [...]}} for one batch, or raises."""
    payload = [{"id": m["id"], "building": building_names.get(m["building_id"], m["building_id"]),
                "source": m.get("source_name") or m.get("source"), "comment": m["text"]} for m in batch]
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # if a safety classifier declines, the API re-runs on a suitable model
        system=[{"type": "text", "text": system_prompt(), "cache_control": {"type": "ephemeral"}}],
        output_config={"effort": EFFORT, "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": "Tag these comments. Return one result per id.\n\n"
                                              + json.dumps(payload, ensure_ascii=False)}],
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude declined this batch")
    if response.stop_reason == "max_tokens":
        raise OverflowError("answer cut off; batch too big")
    text = next(b.text for b in response.content if b.type == "text")
    by_id = {m["id"]: m for m in batch}
    out = {}
    for r in json.loads(text)["results"]:
        if r["id"] in by_id:
            out[r["id"]] = {"off_topic": bool(r["off_topic"]), "tags": clean_tags(r["tags"], by_id[r["id"]]["text"])}
    return out, response.usage


def run_batches(client, todo, building_names, cache, save, log=print, tag_fn=None, chunks=None):
    """Tag every comment in todo, halving a batch that is cut off. Returns comments that failed.
    Case-study mode passes its own tag_fn(client, batch) and pre-made chunks (batches sized by text length)."""
    import anthropic

    failed = []
    queue = list(chunks) if chunks is not None else [todo[i:i + BATCH_SIZE] for i in range(0, len(todo), BATCH_SIZE)]
    done = 0
    while queue:
        batch = queue.pop(0)
        try:
            results, usage = (tag_fn(client, batch) if tag_fn else tag_batch(client, batch, building_names))
        except OverflowError:
            if len(batch) == 1:
                failed += batch
            else:
                queue[:0] = [batch[:len(batch) // 2], batch[len(batch) // 2:]]
            continue
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError):
            raise  # no point trying the other batches
        except (anthropic.APIError, RuntimeError, json.JSONDecodeError) as e:
            log(f"  batch of {len(batch)} failed ({type(e).__name__}: {e}); skipped, re-run to retry")
            failed += batch
            continue
        for m in batch:
            if m["id"] in results:
                cache[cache_key(m)] = results[m["id"]]
            else:
                failed.append(m)
        done += len(batch)
        save()
        log(f"  {done} of {len(todo)} tagged (input {usage.input_tokens}, cached {usage.cache_read_input_tokens or 0}, "
            f"output {usage.output_tokens} tokens)")
    return failed


def apply_tags(mentions, cache):
    """Copy cached tags onto the mentions. Returns (tagged, off topic) counts."""
    tagged = off = 0
    for m in mentions:
        r = cache.get(cache_key(m)) if m.get("group") == "public" else None
        if r is None or (m.get("filter") or {}).get("status") != "kept":
            continue
        m["tags"] = r["tags"]
        tagged += 1
        if r["off_topic"]:
            m["filter"] = {"status": "removed", "reason": "off_topic"}
            off += 1
    return tagged, off


def import_tags(mentions, by_id, cache):
    """Tags made outside this script (e.g. by Claude in a chat, no API key), keyed by comment id:
    {id: {"off_topic": bool, "tags": [...]}}. Evidence is checked against the comment text here.
    Returns (imported, tags dropped because the evidence was not in the comment, ids not found).
    Optional rule "_rest_off_topic": {"sources": [...], "buildings": [...]} marks every other kept public
    comment from those sources and buildings off topic (used when only the on-topic ones were listed)."""
    by_id = dict(by_id)
    rest = by_id.pop("_rest_off_topic", None) or {}
    seen, imported, dropped = set(), 0, 0
    for m in mentions:
        r = by_id.get(m.get("id"))
        if (r is None and m.get("source") in rest.get("sources", []) and m.get("building_id") in rest.get("buildings", [])
                and (m.get("filter") or {}).get("status") == "kept"):
            r = {"off_topic": True, "tags": []}
        if r is None or m.get("group") != "public" or not m.get("text"):
            continue
        seen.add(m["id"])
        tags = clean_tags(r.get("tags") or [], m["text"])
        dropped += len(r.get("tags") or []) - len(tags)
        cache[cache_key(m)] = {"off_topic": bool(r.get("off_topic")), "tags": tags}
        imported += 1
    return imported, dropped, sorted(set(by_id) - seen)


# ---- Case-study mode (deep dives) ----
# Tags a deep dive's case-study sheet (the format of the MBS sheet, see the "Case study data collection SOP"):
# every comment and expert text gets Tags rows of feature + values (+/−) + exact-word evidence, following the
# SOP's Stage 4 rules, with tagged rows from an example sheet (MBS) shown to Claude as worked examples.
# Rows go into a copy of the sheet; pipeline/mbs_export_sheet.py-style export scripts read it from there.

CASE_VALUES = ["Aesthetic", "Functional", "Place attachment", "Social", "Cultural",
               "Environmental", "Economic", "Technical", "Wellbeing", "Contextual"]
MINUS = "−"                 # the sheet's minus sign
CASE_TAGGED_BY = "Claude (classify.py)"
CASE_CHECK_HEADER = "Check (classify.py)"
CASE_EFFORT = "high"             # fewer, longer texts than the map, and the deep dives are read closely
CASE_BATCH_CHARS = 8000          # comment text per request; a longer text goes on its own
CASE_EXAMPLES = 12               # tagged comments from the example sheet shown to Claude
# Rough cost for --dry-run: a fixed part per comment plus a part per 1,000 characters. A guide, not a quote.
CASE_USD_PER_COMMENT, CASE_USD_PER_1K_CHARS = 0.006, 0.012

# The SOP's Stage 4 value table: (value, tag it when the comment is about..., examples, don't tag it for...)
CASE_VALUE_RULES = [
    ("Aesthetic", "looks, form, beauty, design impression", '"stunning architecture", "OK but dull", "repetitious"',
     "views out of the building (Contextual)"),
    ("Functional", "how well it works: layout, access, wayfinding, capacity, bottlenecks",
     '"well laid out", "massive bottleneck at the food court"', "comfort or crowd stress alone (Wellbeing)"),
    ("Place attachment", "a personal bond: milestones celebrated there, repeat visits, intent to return",
     'birthday and wedding celebrations, "every time I visit"', '"memorable" or "trip highlight" on its own'),
    ("Social", "who it is for and how people gather: public access, inclusion, seating, social life, social harm",
     '"open the whole venue to anyone", "nowhere to sit", casino "dodgy characters"', "prices alone (Economic)"),
    ("Cultural", "meaning, identity, symbol, heritage, moral views", '"symbol of Singapore", "we don\'t gamble"',
     "looks alone (Aesthetic)"),
    ("Environmental", "climate, greenery, sustainability, ecology", "expert notes on climate design and planting",
     "heat as discomfort (Wellbeing)"),
    ("Economic", "luxury, prices, value for money, commerce, the business case", '"premium pricing", "worth every penny"',
     "who can afford it, as exclusion (Social)"),
    ("Technical", "engineering, construction, innovation, being up to date", '"not cutting edge", "infrastructure feels dated"',
     "ordinary maintenance or cleanliness"),
    ("Wellbeing", "comfort and feeling: calm, heat, crowds, noise, relaxation", '"calm and well-organized", "quite noisy", "cool winds"',
     "being impressed (Aesthetic)"),
    ("Contextual", "fit with surroundings: skyline, the water, views out, links to neighbours, urban fit",
     '"defines the city\'s skyline", "floating on the bay"', "transport convenience alone (Functional)"),
]


def polarity_of(v):
    """'+', '-' or None from a sheet cell (the sheet uses the minus sign U+2212)."""
    if v is None:
        return None
    v = str(v).replace(MINUS, "-").strip()
    return v if v in ("+", "-") else None


def _sheet_rows(ws):
    """Rows of a sheet tab as dicts keyed by the header row (the tabs are read by column name, not position)."""
    it = ws.iter_rows(values_only=True)
    header = [str(h).strip() if h is not None else None for h in next(it, [])]
    for r in it:
        if any(c not in (None, "") for c in r):
            yield {h: (c.strip() if isinstance(c, str) else c) for h, c in zip(header, r) if h}


def read_case_sheet(path):
    """{"comments": [...], "features": [...], "tags": [...]} from a case-study .xlsx (Comments, Features, Tags tabs)."""
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True)
    for tab in ("Comments", "Features", "Tags"):
        if tab not in wb.sheetnames:
            sys.exit(f"{path}: no '{tab}' tab. Start from a copy of the MBS case-study sheet (SOP Stage 0).")
    comments = [{"id": str(r["ID"]), "side": r.get("Side") or ("Expert" if str(r["ID"]).startswith("E") else "Public"),
                 "text": str(r.get("Comment / text") or ""), "source": r.get("Source"), "notes": r.get("Notes")}
                for r in _sheet_rows(wb["Comments"]) if r.get("ID")]
    features = [{"name": str(r["Feature"]), "description": r.get("What it is") or ""}
                for r in _sheet_rows(wb["Features"]) if r.get("Feature")]
    tags = []
    for r in _sheet_rows(wb["Tags"]):
        if not r.get("Comment ID"):
            continue
        marks = {v: p for v in CASE_VALUES if (p := polarity_of(r.get(v)))}
        tags.append({"id": str(r["Comment ID"]), "feature": r.get("Feature"), "marks": marks,
                     "evidence": str(r.get("Evidence (exact words)") or ""), "tagged_by": r.get("Tagged by")})
    return {"comments": comments, "features": features, "tags": tags}


def pick_examples(sheet, k=CASE_EXAMPLES, exclude=(), max_public=700, max_expert=2500, max_experts=3):
    """Up to k tagged comments that together cover as many values, polarities and features as possible,
    with two or three expert texts when there are any (experts are few, so most stay out of the examples).
    Deterministic, so the prompt (and cache) is stable."""
    rows_of = {}
    for t in sheet["tags"]:
        rows_of.setdefault(t["id"], []).append(t)
    pool = [c for c in sheet["comments"] if c["id"] in rows_of and c["id"] not in exclude and c["text"]
            and len(c["text"]) <= (max_expert if c["side"] == "Expert" else max_public)]

    def covers(c):
        return ({(v, p) for t in rows_of[c["id"]] for v, p in t["marks"].items()}
                | {("feature", t["feature"]) for t in rows_of[c["id"]]})

    chosen, seen = [], set()
    experts = sorted((c for c in pool if c["side"] == "Expert"), key=lambda c: (-len(covers(c)), c["id"]))[:2]
    for c in experts:
        chosen.append(c)
        seen |= covers(c)
    while len(chosen) < k:
        full = sum(c["side"] == "Expert" for c in chosen) >= max_experts
        rest = [c for c in pool if c not in chosen and not (full and c["side"] == "Expert")]
        if not rest:
            break
        best = max(rest, key=lambda c: (len(covers(c) - seen), -len(c["text"]), c["id"]))
        if not covers(best) - seen and len(chosen) >= k // 2:
            break
        chosen.append(best)
        seen |= covers(best)
    return [{"id": c["id"], "side": c["side"], "text": c["text"],
             "rows": [{"feature": t["feature"], "marks": [{"value": v, "polarity": p} for v, p in t["marks"].items()],
                       "evidence": t["evidence"]} for t in rows_of[c["id"]]]} for c in chosen]


def case_system_prompt(building, features, examples):
    values = "\n".join(f"- {v}: tag it when the comment is about {when}. Examples: {ex}. Don't tag it for {dont}."
                       for v, when, ex, dont in CASE_VALUE_RULES)
    feats = "\n".join(f"- {f['name']}: {f['description']}" if f["description"] else f"- {f['name']}" for f in features)
    shown = "\n\n".join(f"{e['id']} ({e['side']}): {json.dumps(e['text'], ensure_ascii=False)}\nRows: "
                        + json.dumps(e["rows"], ensure_ascii=False) for e in examples)
    return f"""You tag public comments and expert texts about a building in Singapore for a research case study that compares what the public and architecture experts value. Each tag row says: in this comment, about this feature, these exact words show these values as positive (+) or negative (-). Tag what the person actually said, not what they might mean. Accuracy matters more than coverage.

How to write tag rows
1. One row per piece of evidence. A long review usually needs several rows. Split rows by feature, and by polarity: if a passage praises and criticises the same value, use two rows.
2. "evidence" is the exact words, copied character for character from the text: the shortest passage that supports every mark in the row.
3. Pick the most specific feature from the list below. General praise goes to "Whole complex (general)" (or the list's general feature); transport and links go to "Location & access". Tag the thing being judged: a light show seen from a viewing deck is tagged to the show, not the deck.
4. Mark only values the words support. Most rows have one or two marks, rarely more than three. When two values both fit, mark both. When neither clearly fits, leave the line untagged rather than stretching a definition.
5. Leave untagged: service and staff, food quality, booking problems, "must visit", and lines not about the building. If a text gets no rows at all, say why in "untagged_note".
6. Expert texts are long: tag each passage that judges the building, with the same rules. Facts with no judgement (dates, sizes, who designed it) get no rows.
7. Set "doubtful" to true on a row when a person should check it: the feature or value is a close call, the tone is unclear (irony, a translated or promotional text), or the text may be about a planned expansion rather than the existing building. Give the reason in "doubt_reason"; otherwise leave it empty.

The 10 values
{values}

Features of {building} (use these names exactly)
{feats}

Worked examples, tagged by the research team on another building (follow the same granularity and strictness; their features differ from this building's):
{shown}

Names of people in public comments may be replaced with [name]; ignore them."""


def case_schema(feature_names):
    return {
        "type": "object",
        "properties": {"results": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "rows": {"type": "array", "items": {
                    "type": "object",
                    "properties": {
                        "feature": {"type": "string", "enum": list(feature_names)},
                        "marks": {"type": "array", "items": {
                            "type": "object",
                            "properties": {"value": {"type": "string", "enum": CASE_VALUES},
                                           "polarity": {"type": "string", "enum": ["+", "-"]}},
                            "required": ["value", "polarity"], "additionalProperties": False}},
                        "evidence": {"type": "string"},
                        "doubtful": {"type": "boolean"},
                        "doubt_reason": {"type": "string"},
                    },
                    "required": ["feature", "marks", "evidence", "doubtful", "doubt_reason"],
                    "additionalProperties": False}},
                "untagged_note": {"type": "string"},
            },
            "required": ["id", "rows", "untagged_note"], "additionalProperties": False}}},
        "required": ["results"], "additionalProperties": False,
    }


def find_evidence(ev, text):
    """The evidence as it appears in text (exact, or ignoring case), or None if it was not copied from it."""
    ev = (ev or "").strip()
    if not ev:
        return None
    if ev in text:
        return ev
    i = text.lower().find(ev.lower())
    return text[i:i + len(ev)] if i >= 0 and len(text.lower()) == len(text) else None


def clean_case_rows(rows, text, feature_names):
    """Keep rows with a known feature, at least one mark and evidence copied from the text.
    One mark per value in a row (the first). Returns (kept rows, number dropped)."""
    out, dropped, seen = [], 0, set()
    for r in rows:
        ev = find_evidence(r.get("evidence"), text)
        marks = {}
        for mk in r.get("marks") or []:
            if mk.get("value") in CASE_VALUES and mk.get("polarity") in ("+", "-"):
                marks.setdefault(mk["value"], mk["polarity"])
        if r.get("feature") not in feature_names or not marks or not ev:
            dropped += 1
            continue
        key = (r["feature"], ev, tuple(sorted(marks.items())))
        if key in seen:
            continue
        seen.add(key)
        out.append({"feature": r["feature"], "marks": marks, "evidence": ev,
                    "doubt": (r.get("doubt_reason") or "possible mistake").strip() if r.get("doubtful") else ""})
    return out, dropped


def case_chunks(todo, budget=CASE_BATCH_CHARS):
    """Batches of comments with at most `budget` characters of text each (a longer text goes alone)."""
    chunks, cur, size = [], [], 0
    for c in todo:
        if cur and size + len(c["text"]) > budget:
            chunks.append(cur)
            cur, size = [], 0
        cur.append(c)
        size += len(c["text"])
    if cur:
        chunks.append(cur)
    return chunks


def make_case_tagger(building, features, system, effort=CASE_EFFORT):
    names = [f["name"] for f in features]
    schema = case_schema(names)

    def tag(client, batch):
        payload = [{"id": c["id"], "side": c["side"], "source": c.get("source"), "text": c["text"]} for c in batch]
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
            messages=[{"role": "user", "content": f"Tag these texts about {building}. Return one result per id.\n\n"
                                                  + json.dumps(payload, ensure_ascii=False)}],
        )
        if response.stop_reason == "refusal":
            raise RuntimeError("Claude declined this batch")
        if response.stop_reason == "max_tokens":
            raise OverflowError("answer cut off; batch too big")
        text = next(b.text for b in response.content if b.type == "text")
        by_id = {c["id"]: c for c in batch}
        out = {}
        for r in json.loads(text)["results"]:
            if r["id"] in by_id:
                rows, dropped = clean_case_rows(r["rows"], by_id[r["id"]]["text"], names)
                out[r["id"]] = {"rows": rows, "dropped": dropped, "untagged_note": (r.get("untagged_note") or "").strip()}
        return out, response.usage
    return tag


def compare_tags(reference, predicted, ids):
    """Agreement between two taggings of the same comments, counted per comment as the deep-dive page counts:
    a comment mentions a value (with a polarity) and a feature at most once, however many rows it has.
    reference / predicted: {id: [rows with "feature" and "marks"]}. Returns a dict of counts and scores."""
    def score(tp, fp, fn):
        p = tp / (tp + fp) if tp + fp else 1.0
        r = tp / (tp + fn) if tp + fn else 1.0
        return {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 3), "recall": round(r, 3),
                "f1": round(2 * p * r / (p + r), 3) if p + r else 0.0}

    tot = {"value_polarity": [0, 0, 0], "value": [0, 0, 0], "feature": [0, 0, 0]}
    per_value = {v: {"reference": 0, "script": 0, "both": 0} for v in CASE_VALUES}
    for i in ids:
        ref, pred = reference.get(i, []), predicted.get(i, [])
        sets = {
            "value_polarity": ({(v, p) for r in ref for v, p in r["marks"].items()},
                               {(v, p) for r in pred for v, p in r["marks"].items()}),
            "value": ({v for r in ref for v in r["marks"]}, {v for r in pred for v in r["marks"]}),
            "feature": ({r["feature"] for r in ref}, {r["feature"] for r in pred}),
        }
        for k, (a, b) in sets.items():
            tot[k][0] += len(a & b)
            tot[k][1] += len(b - a)
            tot[k][2] += len(a - b)
        a, b = sets["value"]
        for v in CASE_VALUES:
            per_value[v]["reference"] += v in a
            per_value[v]["script"] += v in b
            per_value[v]["both"] += v in a and v in b
    return {"comments": len(ids), **{k: score(*t) for k, t in tot.items()}, "per_value": per_value}


def write_case_sheet(src, dst, results, comments):
    """Copy the sheet to dst with new Tags rows appended (minus sign U+2212, Tagged by = classify.py, a Check
    column for doubtful rows) and a note in Comments for texts that got no rows. Formulas are kept; the sheet
    recalculates when it is opened. Returns the number of rows written."""
    from openpyxl import load_workbook
    wb = load_workbook(src)
    ws = wb["Tags"]
    header = [c.value for c in ws[1]]
    if CASE_CHECK_HEADER not in header:
        ws.cell(row=1, column=len(header) + 1, value=CASE_CHECK_HEADER)
        header.append(CASE_CHECK_HEADER)
    col = {h: i + 1 for i, h in enumerate(header) if h}
    last = max((r for r in range(1, ws.max_row + 1) if ws.cell(row=r, column=col["Comment ID"]).value), default=1)
    n = 0
    for c in comments:
        for row in (results.get(c["id"]) or {}).get("rows", []):
            last += 1
            n += 1
            ws.cell(row=last, column=col["Comment ID"], value=c["id"])
            ws.cell(row=last, column=col["Feature"], value=row["feature"])
            for v, p in row["marks"].items():
                ws.cell(row=last, column=col[v], value=MINUS if p == "-" else "+")
            ws.cell(row=last, column=col["Evidence (exact words)"], value=row["evidence"])
            if "Tagged by" in col:
                ws.cell(row=last, column=col["Tagged by"], value=CASE_TAGGED_BY)
            if row["doubt"]:
                ws.cell(row=last, column=col[CASE_CHECK_HEADER], value=row["doubt"])
    cw = wb["Comments"]
    ccol = {h: i + 1 for i, h in enumerate(c.value for c in cw[1]) if h}
    if "Notes" in ccol:
        for r in range(2, cw.max_row + 1):
            res = results.get(str(cw.cell(row=r, column=ccol["ID"]).value))
            if res and not res["rows"] and res["untagged_note"]:
                old = cw.cell(row=r, column=ccol["Notes"]).value
                note = f"classify.py left it untagged: {res['untagged_note']}"
                cw.cell(row=r, column=ccol["Notes"], value=f"{old} {note}" if old else note)
    if "Dropdown options" in wb.sheetnames:  # let the Tagged by dropdown accept the new value
        dd = wb["Dropdown options"]
        for dv in ws.data_validations.dataValidation:
            f1 = (dv.formula1 or "")
            if "Tagged by" in col and str(dv.sqref).startswith(ws.cell(row=2, column=col["Tagged by"]).column_letter) \
                    and "Dropdown options" in f1:
                letter = f1.split("!")[1].split(":")[0].replace("$", "").rstrip("0123456789")
                vals = [dd[f"{letter}{i}"].value for i in range(1, dd.max_row + 2)]
                if CASE_TAGGED_BY not in vals:
                    free = next(i for i, v in enumerate(vals, 1) if v in (None, ""))
                    dd[f"{letter}{free}"] = CASE_TAGGED_BY
                    dv.formula1 = f"'Dropdown options'!${letter}$1:${letter}${max(free, int(f1.rsplit('$', 1)[1]))}"
    wb.save(dst)
    return n


CASE_ANSWER_FORMAT = """Answer format (JSON, one result per id in the batch):
{"results": [{"id": "P-01", "untagged_note": "",
              "rows": [{"feature": "<a name from the feature list>",
                        "marks": [{"value": "<one of the 10 values>", "polarity": "+" or "-"}],
                        "evidence": "<exact words copied from the text>",
                        "doubtful": false, "doubt_reason": ""}]}]}
A text with no rows gets "rows": [] and a short untagged_note saying why."""


def export_case(slug, building, system, todo, out_dir):
    """Write the rules and the texts to tag, in batches, so Claude Code (or a chat) can tag them with no API key.
    The answers go back in with --import."""
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "rules.md").write_text(system + "\n\n" + CASE_ANSWER_FORMAT + "\n", encoding="utf-8")
    batches = case_chunks(todo)
    for i, b in enumerate(batches, 1):
        payload = [{"id": c["id"], "side": c["side"], "source": c.get("source"), "text": c["text"]} for c in b]
        (out_dir / f"batch_{i:02d}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n",
                                                    encoding="utf-8")
    print(f"Wrote {out_dir}/rules.md and {len(batches)} batches ({len(todo)} texts about {building}).")
    print(f"Tag each batch_NN.json by rules.md into answer_NN.json in the same folder, then run again with "
          f"--import {out_dir}")


def import_case(path, todo, features, cache, key):
    """Read answers made outside the API (a file, or a folder of answer_*.json) and put them in the cache,
    through the same checks as the API answers."""
    files = sorted(path.glob("answer_*.json")) if path.is_dir() else [path]
    if not files:
        sys.exit(f"No answer_*.json files in {path}")
    names = [f["name"] for f in features]
    by_id = {c["id"]: c for c in todo}
    n = dropped = 0
    unknown = []
    for f in files:
        data = json.loads(f.read_text(encoding="utf-8"))
        for r in data["results"] if isinstance(data, dict) else data:
            c = by_id.get(r.get("id"))
            if not c:
                unknown.append(str(r.get("id")))
                continue
            rows, d = clean_case_rows(r.get("rows") or [], c["text"], names)
            cache[key(c)] = {"rows": rows, "dropped": d, "untagged_note": (r.get("untagged_note") or "").strip()}
            n, dropped = n + 1, dropped + d
    print(f"Imported answers for {n} texts from {len(files)} file(s); {dropped} rows dropped by the checks.")
    if unknown:
        print(f"{len(unknown)} ids are not in this run (ignored): {', '.join(unknown[:10])}")


def case_main(args):
    sheet_path = Path(args.case)
    if not sheet_path.exists():
        sys.exit(f"{sheet_path} not found. Download the case-study sheet as .xlsx into reference/ first (SOP Stage 7).")
    slug = args.slug or sheet_path.stem.removesuffix("-sheet")
    building = args.building or slug.replace("-", " ").title()
    sheet = read_case_sheet(sheet_path)
    if not sheet["features"]:
        sys.exit("The Features tab is empty: fix the feature list first (SOP Stage 1).")

    ex_path = Path(args.examples) if args.examples else ROOT / "reference" / "mbs-sheet.xlsx"
    if not ex_path.exists():
        sys.exit(f"Example sheet {ex_path} not found: pass --examples path/to/mbs-sheet.xlsx")
    ex_sheet = sheet if ex_path.resolve() == sheet_path.resolve() else read_case_sheet(ex_path)
    examples = pick_examples(ex_sheet, args.examples_n)
    example_ids = {e["id"] for e in examples} if ex_sheet is sheet else set()
    system = case_system_prompt(building, sheet["features"], examples)
    prompt_id = hashlib.sha1((system + args.effort).encode("utf-8")).hexdigest()[:8]

    tagged_ids = {t["id"] for t in sheet["tags"]}
    if args.compare:
        todo = [c for c in sheet["comments"] if c["id"] in tagged_ids and c["id"] not in example_ids and c["text"]]
    else:
        todo = [c for c in sheet["comments"] if c["id"] not in tagged_ids and c["text"]]
    todo = [c for c in todo if not args.side or c["side"].lower() == args.side]
    cache_file = RAW / f"case_{slug}_cache.json"
    cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}
    key = lambda c: cache_key(c) + ":" + prompt_id  # noqa: E731  (a new prompt or feature list re-tags)
    if args.export:
        return export_case(slug, building, system, todo, Path(args.export))
    if args.import_file:
        import_case(Path(args.import_file), todo, sheet["features"], cache, key)
        RAW.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(cache, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    new = [c for c in todo if key(c) not in cache]
    if new and args.import_file:
        print(f"{len(new)} texts are still untagged ({', '.join(c['id'] for c in new[:10])}); "
              "they are left out of this run. Tag them and import again.")
        todo = [c for c in todo if key(c) in cache]
        new = []
    if args.limit:
        new = new[:args.limit]
    est = sum(CASE_USD_PER_COMMENT + len(c["text"]) / 1000 * CASE_USD_PER_1K_CHARS for c in new)
    print(f"{building}: {len(sheet['comments'])} comments in the sheet, {len(tagged_ids)} already have Tags rows.")
    print(f"Examples: {len(examples)} tagged comments from {ex_path.name}"
          + (f" ({', '.join(sorted(example_ids))}, left out of the comparison)" if example_ids else "") + ".")
    print(f"{len(todo)} to {'compare' if args.compare else 'tag'}; {len(new)} need Claude ({MODEL}, effort {args.effort}), "
          f"about US${est:.2f}; {len(todo) - len(new)} reused from {cache_file.relative_to(ROOT)}.")

    if new and not args.dry_run:
        if not args.yes and input("Continue? [y/N] ").strip().lower() != "y":
            sys.exit("Stopped; nothing was sent.")
        load_env()
        import anthropic
        client = anthropic.Anthropic()
        tagger = make_case_tagger(building, sheet["features"], system, args.effort)
        keyed = {}

        def save():
            for cid, r in list(keyed.items()):
                cache[cid] = r
            RAW.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(json.dumps(cache, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

        def tag_fn(client, batch):
            out, usage = tagger(client, batch)
            for c in batch:
                if c["id"] in out:
                    keyed[key(c)] = out[c["id"]]
            return out, usage

        failed = run_batches(client, new, {}, {}, save, tag_fn=tag_fn, chunks=case_chunks(new))
        if failed:
            print(f"{len(failed)} texts could not be tagged this time ({', '.join(c['id'] for c in failed[:10])}); "
                  "run again to retry them.")
    if args.dry_run:
        print("--dry-run: nothing sent, nothing written.")
        return

    results = {c["id"]: cache[key(c)] for c in todo if key(c) in cache}
    rows = sum(len(r["rows"]) for r in results.values())
    doubtful = sum(1 for r in results.values() for row in r["rows"] if row["doubt"])
    dropped = sum(r.get("dropped", 0) for r in results.values())
    print(f"{len(results)} texts tagged: {rows} rows, {doubtful} marked doubtful, "
          f"{sum(1 for r in results.values() if not r['rows'])} with no rows, {dropped} rows dropped "
          "(evidence not in the text, unknown feature or no marks).")

    if args.compare:
        ref = {}
        for t in sheet["tags"]:
            ref.setdefault(t["id"], []).append(t)
        ids = sorted(results)
        rep = compare_tags(ref, {i: r["rows"] for i, r in results.items()}, ids)
        print(f"\nAgreement with the sheet's tags on {rep['comments']} comments (per comment, as the page counts):")
        for k, label in (("value_polarity", "value and +/-"), ("value", "value only"), ("feature", "feature")):
            s = rep[k]
            print(f"  {label:14} F1 {s['f1']:.2f}  (precision {s['precision']:.2f}, recall {s['recall']:.2f}; "
                  f"both {s['tp']}, script only {s['fp']}, sheet only {s['fn']})")
        print("\n  Value              sheet  script  both")
        for v, c in rep["per_value"].items():
            print(f"  {v:18} {c['reference']:5} {c['script']:7} {c['both']:5}")
        out = RAW / f"case_{slug}_compare.json"
        out.write_text(json.dumps({"report": rep, "script_rows": {i: results[i]["rows"] for i in ids}},
                                  ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"\nThe script's rows and this report are in {out.relative_to(ROOT)}. The sheet was not changed. "
              "This checks the script tags like the sheet does; it is not an accuracy measure against independent human tags.")
        return

    if not results:
        print("Nothing new to write.")
        return
    dst = Path(args.out) if args.out else sheet_path.with_name(sheet_path.stem + "-tagged.xlsx")
    n = write_case_sheet(sheet_path, dst, results, [c for c in sheet["comments"] if c["id"] in results])
    total = len(sheet["tags"]) + n
    print(f"Wrote {dst}: {n} new Tags rows (Tagged by '{CASE_TAGGED_BY}'), doubtful ones explained in '{CASE_CHECK_HEADER}'.")
    if total > 480:
        print(f"Note: the sheet now has {total} tag rows; extend the Summary ranges past row 500 (SOP 'Known limit').")
    print("Next: open it, check the rows in the Check column, then upload it back as the case-study sheet and export.")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--case", metavar="SHEET",
                    help="case-study mode: tag a deep dive's sheet (.xlsx) by feature and value, following the SOP")
    ap.add_argument("--compare", action="store_true",
                    help="with --case: re-tag comments that already have rows and report agreement; sheet unchanged")
    ap.add_argument("--examples", metavar="SHEET", help="with --case: tagged example sheet (default reference/mbs-sheet.xlsx)")
    ap.add_argument("--examples-n", type=int, default=CASE_EXAMPLES, help=argparse.SUPPRESS)
    ap.add_argument("--building", help="with --case: building name for the prompt (default from the file name)")
    ap.add_argument("--slug", help="with --case: case-study slug (default from the file name, minus '-sheet')")
    ap.add_argument("--side", choices=["public", "expert"], help="with --case: only this side")
    ap.add_argument("--out", metavar="FILE", help="with --case: where to write the tagged copy (default <sheet>-tagged.xlsx)")
    ap.add_argument("--effort", default=CASE_EFFORT, choices=["low", "medium", "high"], help=argparse.SUPPRESS)
    ap.add_argument("--import", dest="import_file", metavar="FILE",
                    help="add tags made elsewhere (keyed by comment id) to the cache; no API calls. With --case: "
                         "an answer file or the --export folder of answer_*.json")
    ap.add_argument("--export", metavar="DIR",
                    help="with --case: write the rules and the texts to tag into DIR, to tag in Claude Code; no API calls")
    ap.add_argument("--dry-run", action="store_true", help="count comments and estimate cost; no API calls")
    ap.add_argument("--limit", type=int, help="tag at most this many new comments (a trial run)")
    ap.add_argument("--only", nargs="+", metavar="ID", help="building ids to tag (default: all)")
    ap.add_argument("--yes", action="store_true", help="don't ask before spending")
    args = ap.parse_args()
    if args.case:
        return case_main(args)
    if args.compare:
        sys.exit("--compare works with --case only")

    src = RAW / "filtered.json"
    if not src.exists():
        sys.exit("pipeline/raw/filtered.json not found: run the scrapers and filter_basic.py first")
    mentions = json.loads(src.read_text(encoding="utf-8"))
    cache_file = RAW / "tags_cache.json"
    cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}
    names = {}
    for path in (ROOT / "src" / "artifact" / "data" / "cg.json",):
        for b in json.loads(path.read_text(encoding="utf-8"))["buildings"]:
            names[b["id"]] = b["name"]

    if args.import_file:
        by_id = json.loads(Path(args.import_file).read_text(encoding="utf-8"))
        n, dropped, missing = import_tags(mentions, by_id, cache)
        cache_file.write_text(json.dumps(cache, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"Imported tags for {n} comments into {cache_file.relative_to(ROOT)}"
              f" ({dropped} tags dropped: evidence not found in the comment).")
        if missing:
            print(f"{len(missing)} ids in {args.import_file} are not in filtered.json (ignored): {', '.join(missing[:10])}")
        todo_left = [m for m in mentions if m.get("group") == "public" and (m.get("filter") or {}).get("status") == "kept"
                     and m.get("text") and cache_key(m) not in cache]
        if todo_left:
            print(f"{len(todo_left)} kept public comments still have no tags; their buildings keep the sample pattern.")
        tagged, off = apply_tags(mentions, cache)
        out = RAW / "tagged.json"
        out.write_text(json.dumps(mentions, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote {out.relative_to(ROOT)}: {tagged} public comments tagged, {off} of them marked off topic.")
        print("Next: python3 pipeline/build_public_map_data.py")
        return

    todo = [m for m in mentions if m.get("group") == "public" and (m.get("filter") or {}).get("status") == "kept"
            and m.get("text") and cache_key(m) not in cache and (not args.only or m["building_id"] in args.only)]
    if args.limit:
        todo = todo[:args.limit]
    est = len(todo) * EST_USD_PER_COMMENT
    print(f"{len(todo)} comments to tag with {MODEL} (effort {EFFORT}), about US${est:.2f}; "
          f"{len(cache)} already tagged and reused for free.")

    if todo and not args.dry_run:
        if not args.yes and input("Continue? [y/N] ").strip().lower() != "y":
            sys.exit("Stopped; nothing was sent.")
        load_env()
        import anthropic
        client = anthropic.Anthropic()

        def save():
            cache_file.write_text(json.dumps(cache, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

        failed = run_batches(client, todo, names, cache, save)
        if failed:
            print(f"{len(failed)} comments could not be tagged this time; run again to retry them.")

    tagged, off = apply_tags(mentions, cache)
    if args.dry_run:
        print(f"--dry-run: {tagged} comments already have tags; nothing written.")
        return
    out = RAW / "tagged.json"
    out.write_text(json.dumps(mentions, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}: {tagged} public comments tagged, {off} of them marked off topic.")
    print("Next: python3 pipeline/build_public_map_data.py")


if __name__ == "__main__":
    main()
