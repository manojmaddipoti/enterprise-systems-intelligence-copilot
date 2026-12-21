import json
import tempfile
import unittest
from pathlib import Path

from replay import ROOT, baseline, candidate, corpus, load_cases, metrics, replay, report


class PolicyReplayTests(unittest.TestCase):
    def setUp(self):
        self.rows = load_cases()
        self.docs = corpus()

    def test_receipt_on_boundary_is_not_old_policy(self):
        before, after = replay([
            ("before", "date", "US", 8, "receipt", "old_matching"),
            ("after", "date", "US", 9, "receipt", "matching")], candidate)
        self.assertEqual(before[-1], ["old_matching"])
        self.assertEqual(after[-1], ["matching"])

    def test_ranker_never_receives_foreign_or_expired_text(self):
        observed = []

        def spy(docs, query):
            observed.extend(d.key for d in docs)
            return []

        replay([("x", "scope", "US", 10, "receipt", "matching")], spy)
        self.assertEqual(set(observed), {"matching", "terms", "onboarding", "procurement", "matrix"})

    def test_wrong_id_outside_first_place_also_stops_run(self):
        with self.assertRaisesRegex(RuntimeError, "Out-of-scope"):
            replay(self.rows, lambda docs, query: ["matching", "eu_matching"])

    def test_empty_input_or_no_scope(self):
        self.assertEqual(candidate(self.docs, "???"), [])
        self.assertEqual(candidate([], "purchase"), [])
        self.assertEqual(candidate(self.docs, "policy"), [])

    def test_synonym_recovery(self):
        self.assertEqual(candidate(self.docs, "urgent buying", expand=False), [])
        self.assertEqual(candidate(self.docs, "urgent buying")[0], "procurement")

    def test_unknown_expected_document_fails_before_scoring(self):
        with self.assertRaises(ValueError):
            replay([("bad", "scope", "US", 10, "receipt", "eu_matching")], candidate)

    def test_duplicate_labels_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cases.json"
            path.write_text(json.dumps([self.rows[0], self.rows[0]]))
            with self.assertRaises(ValueError):
                load_cases(path)

    def test_denominators_and_rank(self):
        run = [("a", "text", "right", ["wrong", "right"]), ("b", "other", "-", [])]
        self.assertEqual(metrics(run), {"Top 1": (0, 1), "Top 3": (1, 1), "Correct empty": (1, 1)})

    def test_baseline_broad_fallback(self):
        self.assertTrue(baseline(self.docs, "vacation policy"))
        self.assertFalse(candidate(self.docs, "vacation policy"))

    def test_replay_snapshot(self):
        self.assertEqual(report(self.rows), (ROOT / "REPORT.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
