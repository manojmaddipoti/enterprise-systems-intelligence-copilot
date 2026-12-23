# Policy Replay

**Can a procurement assistant find the right rule, and can it decline requests outside its knowledge?** A reproducible, offline comparison of three lexical search strategies over synthetic finance policies. No model keys, API calls, container or real finance records.

## Try it in 60 seconds

From this directory use Python 3.11+ with SQLite FTS5:

```sh
python3 replay.py
python3 -m unittest -v
python3 replay.py --check
```

The first command prints ranked source IDs for every question. The second checks eligibility boundaries, failure handling and metrics. The third compares against [the saved replay](REPORT.md); it intentionally fails if the ranking changes.

| Method | Expected document first | Expected in top 3 | Correct empty result |
|---|---:|---:|---:|
| Substring baseline | 16/20 | 16/20 | 4/8 |
| SQLite FTS5 + basic filtering | 17/20 | 17/20 | 8/8 |
| FTS5 + domain glossary | 19/20 | 20/20 | 8/8 |

**Interpretation:** the glossary recovered two extra first-place matches over FTS alone. These are development examples, not a blind test, measured business impact, or an end-to-end answer quality score. One label per question means top-3 is a hit count, not a measure of every document's relevance.

## What to inspect

- **P05:** "Which rule covers urgent buying?" Neither baseline nor plain FTS found a match. The glossary connects urgent to emergency and buying to purchases.
- **P04:** "Who signs off on a large purchase?" The target is the approval matrix. The glossary puts it second below invoice matching. Ask for amount and category before giving a decision. Retrieving a source does not authorize an action.
- **S03/S04:** the receipt policy changes at day 9. A scope and effective-date filter runs before each ranker, which never sees other versions. S05/S06 exercise no applicable evidence. This simulates applicability, not authenticated access.
- **N01:** a vacation policy request returns irrelevant finance documents under the original broad fallback. The candidate returns nothing. Empty results here are retrieval outcomes, not LLM refusals.

## How the comparison works

[Cases](cases.json) contain ID, group, simulated scope, integer day, query and expected ID ('-' means no match). Eight literal, eight paraphrase, six scope/date and six unsupported prompts. All rankers receive the same filtered documents. Baseline uses word substrings with a broad policy fallback; the second uses normalized OR terms, stop words and SQLite BM25; the third adds seven deterministic synonyms. Ties are deterministic. The tiny in-memory index is rebuilt for each query for clarity, not throughput. The harness rejects any out-of-scope result ID, even below first place.

Five synthetic documents are a snapshot of the author's [Copilot](https://github.com/manojmaddipoti/enterprise-systems-intelligence-copilot) data/policies at local revision a6a34aa. Two extra records and **all** region/time metadata are invented fixtures. No customer or employer documents. This is a standalone evaluation experiment, not an application change.

## Optional integration check

With a trusted local Copilot checkout and its dependencies installed, run from the checkout root (adjust the script path as needed):

```sh
python experiments/policy-replay/compare_copilot.py .
```

This checks the five documents byte-for-byte and compares all 28 frozen hybrid rankings in hybrid.json against the current application method on that fixed corpus. It deliberately ignores region and date here: the original method does not take them. This drift test and the scoped report answer different questions.

## Next experiment

Freeze the glossary. Have a second person label new paraphrases, unrelated questions containing finance vocabulary and ambiguous approval cases before seeing outputs. Keep them out of tuning. Record regressions as well as wins. Compare citation support separately from retrieval and test latency on a larger representative corpus before proposing a release. No vectors or LLMs are used here.

To review a change, inspect the console output against REPORT.md before deliberately updating the snapshot. Do not change expected labels just to make tests pass.
