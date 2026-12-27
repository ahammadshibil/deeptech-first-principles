"""Validate the offline ac.review.v1 exchange and project cleared public fields."""

import re
from datetime import datetime
from urllib.parse import urlsplit


CHOICES = {
    "schema_version": ("ac.review.v1",),
    "quote_status": ("exact", "ambiguous", "missing"),
    "calculation_status": ("consistent", "inconsistent", "unknown", "not_applicable"),
    "support": ("supports", "contradicts", "insufficient", "unreviewed"),
    "review_state": ("draft", "approved", "withdrawn"),
    "visibility": ("private", "public"),
}
FIELDS = ("review_id", "claim_id", "claim_text", "revision", "supersedes", "reviewed_at", *CHOICES)
SOURCE_FIELDS = ("source_id", "url", "quote", "source_revision", "occurrence", "cleared")


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _source(source):
    if not isinstance(source, dict) or not all(_text(source.get(k)) for k in ("source_id", "url", "quote")):
        raise ValueError("each source needs source_id, url and quote")
    url = urlsplit(source["url"])
    if (url.scheme not in ("http", "https") or not url.hostname or url.username is not None
            or url.port == 0 or re.search(r"[\s\\\x00-\x1f]", source["url"])):
        raise ValueError("expected a source HTTP(S) URL without credentials")
    if "source_revision" in source and not (
        _text(source["source_revision"]) and re.fullmatch(r"[0-9a-fA-F]{64}", source["source_revision"])
    ):
        raise ValueError("expected a SHA-256 source_revision")
    if "occurrence" in source and (type(source["occurrence"]) is not int or source["occurrence"] < 1):
        raise ValueError("expected a positive integer occurrence")
    if "cleared" in source and type(source["cleared"]) is not bool:
        raise ValueError("cleared must be true or false")


def validate(review):
    """Return the original review, including private fields, or raise ValueError."""
    if not isinstance(review, dict) or not all(k in review for k in (*FIELDS, "sources")):
        raise ValueError("incomplete ac.review.v1 object")
    for key, choices in CHOICES.items():
        if review[key] not in choices:
            raise ValueError(f"invalid {key}")
    if not all(_text(review[k]) for k in ("review_id", "claim_id", "claim_text")):
        raise ValueError("supply nonempty review_id, claim_id and claim_text")
    revision, prior = review["revision"], review["supersedes"]
    if type(revision) is not int or revision < 1:
        raise ValueError("revision must be a positive integer")
    if revision == 1 and prior is not None or revision > 1 and (not _text(prior) or prior == review["review_id"]):
        raise ValueError("supersedes must be null for revision 1 and a prior ID thereafter")
    stamp = review["reviewed_at"]
    if stamp is not None:
        if not _text(stamp) or not re.fullmatch(
            r"\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d(?:\.\d+)?)?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)?", stamp
        ):
            raise ValueError("reviewed_at must be an ISO timestamp or null")
        datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    if not isinstance(review["sources"], list) or not review["sources"]:
        raise ValueError("expected a nonempty sources array")
    for source in review["sources"]:
        _source(source)
    return review


def public_preview(review):
    """Construct a fresh projection so private extensions and raw attempts stay local."""
    validate(review)
    if (review["review_state"] != "approved" or review["visibility"] != "public"
            or review["reviewed_at"] is None or review["support"] == "unreviewed"
            or review["quote_status"] != "exact" or not all(s.get("cleared") is True for s in review["sources"])):
        raise ValueError("preview requires a dated public approval, a decision and cleared exact quotes")
    preview = {key: review[key] for key in FIELDS}
    preview["sources"] = [{k: source[k] for k in SOURCE_FIELDS if k in source} for source in review["sources"]]
    return preview
