"""Offline quotation, rate and judgment review. Human decisions are opt-in."""

import argparse
import hashlib
import json
import re
from fractions import Fraction
from pathlib import Path

from review_contract import public_preview, validate

LABELS = ("supports", "contradicts", "insufficient")
COUNT = r"(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)"


def anchor(source):
    text, quote = source["text"], source["quote"]
    if not isinstance(text, str) or not isinstance(quote, str) or not quote.strip():
        raise ValueError("supply source text and a nonempty literal quote")
    revision = hashlib.sha256(text.encode()).hexdigest()
    positions = [m.start() for m in re.finditer("(?=" + re.escape(quote) + ")", text)]
    print(f'{source["source_id"]} | sha256 {revision} | {quote}')
    selected = source.get("occurrence", 1 if len(positions) == 1 else None)
    if selected is not None and (type(selected) is not int or not 1 <= selected <= len(positions)):
        raise ValueError("occurrence is outside the source")
    ref = {key: source[key] for key in ("source_id", "url", "quote")}
    ref.update(source_revision=revision, cleared=False)
    for i, start in enumerate(positions, 1):
        end = start + len(quote)
        print(f"  #{i} [{start},{end}) | {text[max(0, start-24):end+24]}")
    if selected is not None:
        if len(positions) > 1 and source.get("source_revision") != revision:
            raise ValueError("pin source_revision when selecting a repeated quotation")
        ref.update(occurrence=selected, offset=positions[selected - 1])
    if not positions or source.get("source_revision", revision) != revision:
        return "missing", ref
    return ("exact" if selected else "ambiguous"), ref


def calculate(case, quote):
    """Accept only two literal observations matching the declared comparison."""
    periods, metric, unit = case.get("periods"), case.get("metric"), case.get("unit")
    if (not isinstance(periods, list) or len(periods) != 2
            or not all(isinstance(x, str) and x.strip() for x in [*periods, metric, unit])
            or periods[0].strip().casefold() == periods[1].strip().casefold()):
        return "unknown", "need two distinct periods, a metric and a unit"
    claim = re.fullmatch(r"The " + re.escape(metric) + r" rate fell by ([0-9]+(?:\.[0-9]+)?)%\.",
                         case["claim_text"])
    if not claim:
        return "unknown", "claim does not specify this metric and a relative reduction"
    observations = []
    sentences = quote.split(". ")
    if len(sentences) != 2 or not quote.endswith("."):
        return "unknown", "expected two explicit fractions in consecutive sentences"
    for period, sentence in zip(periods, sentences):
        match = re.fullmatch(re.escape(period) + rf", ({COUNT}) of ({COUNT}) "
                             + re.escape(unit) + r" had (?:a |an )?" + re.escape(metric),
                             sentence.removesuffix("."))
        if not match:
            return "unknown", f"{period} needs an explicit numerator and denominator with matching unit and metric"
        n, d = (int(x.replace(",", "")) for x in match.groups())
        if not d or n > d:
            return "unknown", f"{period} has a zero denominator or impossible count"
        observations.append((n, d))
    (a, b), (c, d) = observations
    before, after = Fraction(a, b), Fraction(c, d)
    detail = (f"count {a} -> {c} ({c-a:+d}) | rates {a}/{b} = {100*before}% -> "
              f"{c}/{d} = {100*after}% | {100*(after-before)} percentage points")
    if not before:
        return "unknown", detail + " | zero baseline makes relative reduction undefined"
    reduction = 100 * (before - after) / before
    status = "consistent" if reduction == Fraction(claim[1]) else "inconsistent"
    return status, detail + f" | count change {Fraction(100*(c-a),a)}% | relative reduction {reduction}%"


def judgments(case, passages, runs):
    for data, version in ((passages, "ac.passages.v1"), (runs, "ac.attempts.v1")):
        if data.get("schema_version") != version or any(
                data.get(k) != case[k] for k in ("claim_id", "claim_text")):
            raise ValueError(f"expected {version} for this exact claim")
    status, rows = passages["retrieval_status"], passages["candidates"]
    if (status not in ("available", "unavailable", "empty") or not isinstance(rows, list)
            or (status != "available" and rows)):
        raise ValueError("invalid retrieval result")
    print("Assay search |", status)
    if status == "available" and not rows:
        print("  No citable passages in the returned works")
    labels = set()
    for row in rows:
        if row["stance"] not in (*LABELS, "unreviewed") or not all(
                isinstance(row[k], str) and row[k].strip() for k in ("source_id", "quote", "url")):
            raise ValueError("invalid candidate passage")
        print(f'  proposed {row["stance"]} | {row["source_id"]} | {row["url"]} | {row["quote"]}')
        if row["stance"] in LABELS:
            labels.add(row["stance"])
    attempts = runs["attempts"]
    if (not isinstance(attempts, list) or not attempts or not isinstance(runs["config"], dict)
            or runs["config"].get("seed_mode") not in ("fixed", "varying")
            or runs.get("visibility") != "private" or runs["totals"]["requested"] != len(attempts)):
        raise ValueError("expected all private attempts, including failures, and shared config")
    print("Triplicate |", json.dumps(runs["config"], sort_keys=True))
    seen, previous, changes, good = set(), None, 0, 0
    for row in attempts:
        key, status, label = row["attempt_id"], row["status"], row["label"]
        if (not isinstance(key, str) or not key.strip() or key in seen
                or type(row["seed"]) is not int or status not in ("ok", "timeout", "error")
                or (runs["config"]["seed_mode"] == "fixed" and row["seed"] != attempts[0]["seed"])
                or (label not in LABELS if status == "ok" else label is not None)):
            raise ValueError("invalid or repeated attempt")
        seen.add(key)
        print(f'  {key} | seed {row["seed"]} | {status} | {label or "-"}')
        if status == "ok":
            good += 1
            changes += previous is not None and previous != label
            previous = label
            labels.add(label)
    if runs["totals"]["succeeded"] != good or runs["totals"]["failed"] != len(attempts) - good:
        raise ValueError("attempt totals do not match the recorded outcomes")
    print(f"Completed {good}/{len(attempts)} | label changes {changes} | "
          f"disagreement {'yes' if len(labels) > 1 else 'no'} | {', '.join(sorted(labels)) or 'no labels'}")


def save(path, data):
    with path.open("x", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def run(argv, read):
    parser = argparse.ArgumentParser(prog="review.py --evidence", description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--passages", type=Path)
    parser.add_argument("--attempts", type=Path)
    parser.add_argument("--out", type=Path, help="new private JSON file")
    parser.add_argument("--decide", action="store_true", help="prompt for an explicit approval")
    parser.add_argument("--preview", type=Path, help="new cleared public preview file")
    args = parser.parse_args(argv)
    if bool(args.passages) != bool(args.attempts):
        parser.error("supply both result files or use the sibling fixtures")
    if args.preview and not args.decide:
        parser.error("a preview requires --decide")
    try:
        case = read(args.case)
        print(case["claim_id"], "|", case["claim_text"])
        if not isinstance(case["sources"], list) or not case["sources"]:
            raise ValueError("supply at least one quoted source")
        refs = [anchor(s) for s in case["sources"]]
        quote_status = max((s for s, _ in refs), key=("exact", "ambiguous", "missing").index)
        if quote_status == "exact":
            status, detail = calculate(case, " ".join(ref["quote"] for _, ref in refs))
        else:
            status, detail = "unknown", "resolve the quote and source revision first"
        review = {k: case[k] for k in ("review_id", "claim_id", "claim_text", "revision", "supersedes")}
        review.update(schema_version="ac.review.v1", sources=[ref for _, ref in refs],
                      quote_status=quote_status, calculation_status=status, calculation_detail=detail,
                      support="unreviewed", review_state="draft", reviewed_at=None, visibility="private")
        validate(review)
        print(f"Quotation {quote_status} | calculation {status} | {detail}")
        print("Inputs |", "result files" if args.passages else "offline fixtures")
        judgments(case, read(args.passages or args.case.with_name("passages.json")),
                  read(args.attempts or args.case.with_name("attempts.json")))
        if args.decide:
            decision = input("Approve which judgment (supports/contradicts/insufficient)? ").strip()
            reason = input("Reviewer reason? ").strip()
            date = input("Review timestamp (ISO)? ").strip()
            if decision not in LABELS or not reason or not date:
                raise ValueError("approval requires a judgment, reason and timestamp")
            if decision == "supports" and status == "inconsistent":
                raise ValueError("inconsistent arithmetic cannot substantiate this claim")
            review.update(review_state="approved", reviewed_at=date, support=decision, reason=reason)
            if args.preview:
                if input("Type CLEAR to release every displayed source excerpt in the preview: ") != "CLEAR":
                    raise ValueError("no excerpt clearance")
                for ref in review["sources"]:
                    ref["cleared"] = True
                preview = public_preview(dict(review, visibility="public"))
                save(args.preview, preview)
        validate(review)
        if args.out:
            save(args.out, review)
        print(f'Decision | {review["review_state"]} | {review["support"]} | '
              f'{review.get("reason", "awaiting human review")}')
        return 0
    except (OSError, EOFError, KeyError, TypeError, ValueError) as error:
        parser.error(f"invalid or unavailable input/output: {error}")
