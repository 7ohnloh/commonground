"""Step 2b - AI filters, one LLM call per comment batch (owner: person 3).

Input:  pipeline/raw/filtered.json
Output: same file, with off_topic / abuse removed and usefulness 1-3 set.
Then: export a 5% random sample for the human audit.

Planned model (from the mid review): a small, fast model for this step.
Expert text only gets a relevance check.
"""

PROMPT = """You are filtering comments about a building in Singapore.
For each comment, return JSON: {{"id": ..., "off_topic": bool, "abuse": bool, "usefulness": 1|2|3}}
- off_topic: only about food, price, service or events, not the building or place
- abuse: attacks on people, hate, threats
- usefulness: 1 = vague, 2 = some detail, 3 = specific about the space
Comments:
{comments}
"""


def main():
    raise NotImplementedError("Batch kept comments, call the model with PROMPT, write results back")


if __name__ == "__main__":
    main()
