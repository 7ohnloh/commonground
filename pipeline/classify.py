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


def run_batches(client, todo, building_names, cache, save, log=print):
    """Tag every comment in todo, halving a batch that is cut off. Returns comments that failed."""
    import anthropic

    failed, queue = [], [todo[i:i + BATCH_SIZE] for i in range(0, len(todo), BATCH_SIZE)]
    done = 0
    while queue:
        batch = queue.pop(0)
        try:
            results, usage = tag_batch(client, batch, building_names)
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


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--import", dest="import_file", metavar="FILE",
                    help="add tags made elsewhere (keyed by comment id) to the cache; no API calls")
    ap.add_argument("--dry-run", action="store_true", help="count comments and estimate cost; no API calls")
    ap.add_argument("--limit", type=int, help="tag at most this many new comments (a trial run)")
    ap.add_argument("--only", nargs="+", metavar="ID", help="building ids to tag (default: all)")
    ap.add_argument("--yes", action="store_true", help="don't ask before spending")
    args = ap.parse_args()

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
