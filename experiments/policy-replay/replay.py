"""Offline policy retrieval replay. Run from any directory with Python 3.11+."""
import argparse
import json
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = {
    "matrix": "approval_matrix.md",
    "matching": "invoice_matching_policy.md",
    "terms": "payment_terms_policy.md",
    "procurement": "procurement_policy.md",
    "onboarding": "supplier_onboarding_policy.md",
}
STOP = set("a an can for from how i if in is it of on our policy the to we what when which who are do get or and this".split())
GLOSSARY = {
    "vendor": "supplier",
    "buying": "purchases",
    "urgent": "emergency",
    "settlement": "payment",
    "receiving": "receipt",
    "signs": "approval",
    "match": "matching",
}


@dataclass(frozen=True)
class Doc:
    key: str
    scope: str
    start: int
    end: int
    text: str

    def applies(self, scope, day):
        return self.scope == scope and self.start <= day < self.end


def corpus():
    docs = [Doc(key, "US", 9 if key == "matching" else 1, 99,
                (ROOT / "policies" / name).read_text(encoding="utf-8"))
            for key, name in FILES.items()]
    return docs + [
        Doc("eu_matching", "EU", 1, 99, "EU: Three-way matching needs signed receipt confirmation."),
        Doc("old_matching", "US", 1, 9, "Old policy: provisional receipt confirmation was allowed."),
    ]


def baseline(eligible, query):
    """Reproduce the Copilot substring score on the SAME eligible corpus."""
    terms = {s.lower() for s in query.replace("$", " ").replace(",", " ").split()
             if len(s) > 2}
    scores = [(d.key, sum(t in d.text.lower() for t in terms)) for d in eligible]
    scores.sort(key=lambda pair: -pair[1])
    return [key for key, s in scores if s or "policy" in query.lower()][:3]


def candidate(eligible, query, *, expand=True):
    """Token search using FTS5 BM25; no vectors, generated text or external API."""
    tokens = set(re.findall("[a-z0-9]+", query.lower())) - STOP
    if expand:
        tokens |= {GLOSSARY[t] for t in tokens if t in GLOSSARY}
    if not tokens or not eligible:
        return []
    # Only quoted, normalized tokens enter the FTS expression, never raw query syntax.
    expr = " OR ".join(f'"{t}"' for t in sorted(tokens))
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE VIRTUAL TABLE docs USING fts5(key UNINDEXED, body)")
        db.executemany("INSERT INTO docs VALUES (?, ?)", [(d.key, d.text) for d in eligible])
        rows = db.execute("SELECT key FROM docs WHERE docs MATCH ? ORDER BY rank, key LIMIT 3",
                          (expr,))
        return [r[0] for r in rows]
    finally:
        db.close()


def load_cases(path=ROOT / "cases.json"):
    rows = json.loads(path.read_text(encoding="utf-8"))
    seen = set()
    for cid, group, scope, day, query, want in rows:
        if not cid or cid in seen or not group or not scope or type(day) is not int:
            raise ValueError(f"Invalid or duplicate case {cid}")
        if not isinstance(query, str):
            raise ValueError(f"Expected text for {cid}")
        seen.add(cid)
    if not rows:
        raise ValueError("Need at least one case")
    return rows


def replay(rows, search, docs=None):
    docs = corpus() if docs is None else docs
    results = []
    for cid, group, scope, day, query, expected in rows:
        eligible = [doc for doc in docs if doc.applies(scope, day)]
        allowed = {doc.key for doc in eligible}
        if expected != "-" and expected not in allowed:
            raise ValueError(f"Invalid label for {cid}: {expected}")
        hits = search(eligible, query)
        if set(hits) - allowed:
            raise RuntimeError(f"Out-of-scope result in {cid}")
        results.append((cid, group, expected, hits))
    return results


def metrics(results):
    yes = [(want, hits) for _, _, want, hits in results if want != "-"]
    no = [hits for _, _, want, hits in results if want == "-"]
    return {
        "Top 1": (sum(hits[:1] == [want] for want, hits in yes), len(yes)),
        "Top 3": (sum(want in hits for want, hits in yes), len(yes)),
        "Correct empty": (sum(not hits for hits in no), len(no)),
    }


def report(cases):
    runs = {"Substring": replay(cases, baseline),
            "FTS": replay(cases, lambda docs, q: candidate(docs, q, expand=False)),
            "FTS + glossary": replay(cases, candidate)}
    lines = ["# Policy replay", "", f"{len(cases)} synthetic prompts. No live model or production data.",
             "Top 1 and Top 3 count answerable cases only. Correct empty counts no-answer cases only.",
             "All variants share prefiltering. No disallowed document IDs returned on these fixtures.",
             "", "| Method | Top 1 | Top 3 | Correct empty |",
             "|:--|--:|--:|--:|"]
    for name, run in runs.items():
        counts = " | ".join(f"{a}/{b}" if b else "n/a" for a, b in metrics(run).values())
        lines.append(f"| {name} | {counts} |")
    lines += ["", "## Case replay", "", "Cells show ranked IDs, left to right. A dash means no result.",
              "", "| ID | Group | Expected | Substring | FTS | FTS + glossary | Final |",
              "|:--|:--|:--|:--|:--|:--|:--|"]
    for pack in zip(*runs.values(), strict=True):
        cid, group, expected, hits = pack[-1]
        verdict = "pass" if (hits[0] if hits else "-") == expected else "review"
        lists = " | ".join(", ".join(row[3]) or "-" for row in pack)
        lines.append(f"| {cid} | {group} | {expected} | {lists} | {verdict} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true", help="Compare the report with the committed snapshot")
    args = cli.parse_args()
    result = report(load_cases())
    if args.check:
        if (ROOT / "REPORT.md").read_text(encoding="utf-8") != result:
            raise SystemExit("Report changed: inspect the per-case diff before updating REPORT.md.")
        print("Replay matches REPORT.md")
    else:
        print(result, end="")
