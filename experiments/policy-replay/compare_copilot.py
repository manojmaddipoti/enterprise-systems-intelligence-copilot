"""Optional parity check. Use only with a trusted local checkout and its Python environment."""
import argparse
import sys
from pathlib import Path

from replay import FILES, ROOT, baseline, corpus, load_cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    repo = parser.parse_args().checkout.resolve()
    path = repo / "data" / "policies"
    if {p.name for p in path.glob("*.md")} != set(FILES.values()):
        raise SystemExit("Source corpus changed. Review fixtures before comparing.")
    for name in FILES.values():
        if (path / name).read_bytes() != (ROOT / "policies" / name).read_bytes():
            raise SystemExit(f"Source changed: {name}. Review fixture drift.")
    sys.path.insert(0, str(repo))
    from agents import tools

    if Path(tools.__file__).resolve() != repo / "agents" / "tools.py":
        raise SystemExit("Unexpected module path")
    tools.POLICY_DIR = path
    app = tools.EnterpriseTools(repo=object())  # No database needed for this read.
    cases = load_cases()
    fixed = [d for d in corpus() if d.applies("US", 10)]
    for cid, _, _, _, text, _ in cases:
        expected = [hit["source"] for hit in app.search_policy_documents(text)]
        got = [FILES[key] for key in baseline(fixed, text)]
        if got != expected:
            raise SystemExit(f"Baseline differs at {cid}: {got} vs {expected}")
    print(f"Parity: {len(cases)} queries, five fixed documents. No scope simulation in this check.")


if __name__ == "__main__":
    main()
