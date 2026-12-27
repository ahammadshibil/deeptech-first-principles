"""Opt-in review must neither change old case IDs nor turn votes into approvals."""

import hashlib
import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "skills" / "second-read" / "scripts"))
from evidence import anchor, calculate, judgments
from review import read

EX = ROOT / "examples"


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.case = read(EX / "tray.json")
        self.source = self.case["sources"][0]
        self.passages = read(EX / "passages.json")
        self.attempts = read(EX / "attempts.json")

    def test_legacy_cli(self):
        output = subprocess.check_output([sys.executable, "-I", ROOT / "review.py",
                                          EX / "case.json", EX / "a.json"], text=True)
        self.assertIn("a.json | contradicted", output)
        self.assertEqual(read(EX / "a.json")["case_id"], "b44af4fe3ad41ccb")

    def test_explicit_ratios(self):
        quote = self.source["quote"]
        status, why = calculate(self.case, quote)
        self.assertEqual(status, "inconsistent")
        for part in ("count change -40%", "10/1000 = 1%", "6/600 = 1%",
                     "0 percentage points", "relative reduction 0%"):
            self.assertIn(part, why)
        self.assertEqual(calculate(self.case, quote.replace("6 of 600", "6 of 1,000"))[0], "consistent")
        for other in ("6", "6 of 0", "6 of 700 crates", "6 of 6.00", "6 of 60,0"):
            status, why = calculate(self.case, quote.replace("6 of 600", other))
            self.assertEqual(status, "unknown")
            self.assertIn("denominator", why)
        for other in ("Before the pilot", "During the trial"):
            self.assertEqual(calculate(self.case, quote.replace("During the pilot", other))[0], "unknown")
        self.assertEqual(calculate(self.case, quote.replace("10 of", "0 of"))[0], "unknown")
        self.assertEqual(calculate(self.case, quote.replace("error", "issue", 1))[0], "unknown")

    def test_occurrence_and_source_revision(self):
        source = dict(self.source, text=self.source["text"] * 2)
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(anchor(source)[0], "ambiguous")
            self.assertEqual(anchor(dict(source, text="removed"))[0], "missing")
            with self.assertRaises(ValueError):
                anchor(dict(source, occurrence=2))
            revision = hashlib.sha256(source["text"].encode()).hexdigest()
            status, ref = anchor(dict(source, occurrence=2, source_revision=revision))
            self.assertEqual(status, "exact")
            self.assertEqual(ref["offset"], source["text"].rindex(source["quote"]))
            self.assertEqual(anchor(dict(self.source, source_revision=revision))[0], "missing")
        self.assertIn("#2", out.getvalue())

    def test_search_failure_and_invalid_exchanges(self):
        with redirect_stdout(io.StringIO()) as out:
            for status in ("unavailable", "empty"):
                judgments(self.case, dict(self.passages, candidates=[], retrieval_status=status), self.attempts)
            with self.assertRaises(ValueError):
                judgments(self.case, dict(self.passages, claim_id="different"), self.attempts)
            self.attempts["attempts"][1]["attempt_id"] = "fixture-1"
            with self.assertRaises(ValueError):
                judgments(self.case, self.passages, self.attempts)
        self.assertIn("search | unavailable", out.getvalue())
        self.assertIn("search | empty", out.getvalue())

    def test_decision_and_redaction(self):
        with TemporaryDirectory() as tmp:
            draft, preview = Path(tmp) / "draft.json", Path(tmp) / "preview.json"
            cmd = [sys.executable, "-I", ROOT / "review.py", "--evidence", EX / "tray.json"]
            out = subprocess.check_output([*cmd, "--out", draft], text=True)
            self.assertIn("Completed 2/3 | label changes 1 | disagreement yes", out)
            self.assertEqual(read(draft)["support"], "unreviewed")
            self.assertEqual(read(draft)["visibility"], "private")
            self.assertEqual(read(draft)["review_state"], "draft")
            cmd += ["--decide", "--preview", preview]
            approval = "contradicts\nPrivate note about denominator\n2027-01-15T06:30:00Z\nCLEAR\n"
            for bad in (approval.replace("CLEAR", "no"), approval.replace("Private note about denominator", "")):
                result = subprocess.run(cmd, input=bad, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(preview.exists())
            output = subprocess.check_output(cmd, input=approval, text=True)
            self.assertLess(output.index("disagreement"), output.index("Approve which"))
            actual = read(preview)
            self.assertEqual(actual["support"], "contradicts")
            self.assertEqual(actual["review_state"], "approved")
            self.assertEqual(actual["visibility"], "public")
            self.assertNotIn("fixture-", json.dumps(actual))
            self.assertNotIn("Private note", json.dumps(actual))
