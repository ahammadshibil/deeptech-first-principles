"""Contract and public projection tests using synthetic evidence."""

import json
import unittest
from importlib import import_module

contract = import_module("skills.second-read.scripts.review_contract")


class ReviewContractTests(unittest.TestCase):
    def setUp(self):
        self.source = dict(source_id="log", url="https://example.org/orders", cleared=True,
                           quote="Before the pilot, 10 of 1,000 orders had a picking error. "
                                 "During the pilot, 6 of 600 orders had a picking error.")
        self.review = dict(schema_version="ac.review.v1", review_id="tray-v1", claim_id="tray-errors",
                           claim_text="The picking error rate fell by 40%.", sources=[self.source],
                           quote_status="exact", calculation_status="inconsistent", support="contradicts",
                           review_state="approved", visibility="public", revision=1, supersedes=None,
                           reviewed_at="2027-01-15T06:30:00Z")

    def test_required_keys_and_values(self):
        for field in self.review:
            with self.subTest(missing=field), self.assertRaises(ValueError):
                contract.validate({k: v for k, v in self.review.items() if k != field})
        for field in contract.CHOICES:
            with self.subTest(invalid=field), self.assertRaises(ValueError):
                contract.validate(self.review | {field: "other"})
        for change in [dict(claim_text=" "), dict(review_id=2), dict(claim_id=None), dict(sources=[]),
                       dict(revision=True), dict(revision=0), dict(revision=1.5), dict(supersedes="old"),
                       dict(revision=2), dict(revision=2, supersedes="tray-v1"), dict(reviewed_at=False),
                       dict(reviewed_at="2027-01-15"), dict(reviewed_at="2027-02-30T06:30:00Z")]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                contract.validate(self.review | change)
        contract.validate(self.review | dict(review_id="tray-v2", revision=2, supersedes="tray-v1",
                                             review_state="withdrawn", reviewed_at="2027-01-16T12:00:00+05:30"))

    def test_source_validation(self):
        for change in [dict(quote=""), dict(source_id=None), dict(url="file:///private"), dict(url="https://"),
                       dict(url="https://user:pass@example.org"), dict(cleared=1), dict(occurrence=False),
                       dict(occurrence=0), dict(source_revision="latest")]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                contract.validate(self.review | dict(sources=[self.source | change]))

    def test_preview_fails_closed(self):
        uncleared = {k: v for k, v in self.source.items() if k != "cleared"}
        for change in [dict(review_state="draft"), dict(review_state="withdrawn"), dict(visibility="private"),
                       dict(reviewed_at=None), dict(support="unreviewed"), dict(quote_status="ambiguous"),
                       dict(quote_status="missing"), dict(sources=[self.source, uncleared]),
                       dict(sources=[self.source | dict(cleared=False)])]:
            with self.subTest(change=change):
                contract.validate(self.review | change)
                with self.assertRaises(ValueError):
                    contract.public_preview(self.review | change)

    def test_preview_drops_private_fields_and_keeps_anchors(self):
        self.source.update(occurrence=1, source_revision="ab" * 32)
        review = self.review | dict(sources=[self.source | dict(notes="private")],
                                    attempts=[dict(raw="private")], reason="private")
        preview = contract.public_preview(review)
        self.assertEqual(preview, self.review)
        self.assertNotIn("private", json.dumps(preview))
        self.assertIn("notes", review["sources"][0])
