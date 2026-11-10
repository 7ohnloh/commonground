"""Step 3 - Classify into the 10 value dimensions (owner: person 3).

Input:  pipeline/raw/filtered.json (kept comments only)
Output: public/data/mentions.json with tags filled in. Then run count.py.

Each tag: {"dimension": <codebook key>, "polarity": "+" | "-", "evidence": "<exact words from the comment>"}
"Stunning facade, but so hot inside" ->
  [{"dimension": "aesthetic", "polarity": "+", "evidence": "Stunning facade"},
   {"dimension": "wellbeing", "polarity": "-", "evidence": "so hot inside"}]

Check against the ~100 hand-labelled comments before running on everything.
Planned model (from the mid review): a stronger model, to handle mixed
and Singlish comments.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODEBOOK = json.loads((ROOT / "pipeline" / "codebook.json").read_text())


def build_prompt(comments):
    dims = "\n".join(f"- {d['key']}: {d['definition']} e.g. \"{d['example']}\"" for d in CODEBOOK["dimensions"])
    return f"""Tag each comment about a building with the value dimensions it mentions.
Dimensions:
{dims}

Rules: only tag what the comment actually says. A comment can have 0, 1 or several tags.
"evidence" must be copied exactly from the comment. Return a JSON list of
{{"id": ..., "tags": [{{"dimension": ..., "polarity": "+"|"-", "evidence": ...}}]}}.

Comments:
{json.dumps(comments, ensure_ascii=False)}"""


def main():
    raise NotImplementedError("Call the model with build_prompt(batch), validate keys against the codebook, write mentions.json")


if __name__ == "__main__":
    main()
