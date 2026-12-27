# Offline evidence review

From this checkout, with Python 3.11 or newer, run

```sh
python review.py --evidence examples/tray.json
```

The fixture adapters load sibling `passages.json` and `attempts.json`. The terminal is
private. Read the log and both proposed judgments before deciding. Two of three
attempts succeeded and one timed out. The successful labels changed even with seed 7.
Ten errors in 1,000 orders and six in 600 both give 1%. The count fell by 40%.
The rate changed by zero percentage points, a relative reduction of 0%.
The exact quotation contradicts the rate claim. The command leaves a private,
unreviewed draft regardless of the votes. Use `--out new-file.json` to save it.

## Reproduce the three-checkout handoff

Use sibling checkouts of Assay (with its normal httpx dependency) and Triplicate.
The commands below run their actual local exporters on fictional data. The worker
replays a scripted timeout. No search, model or delivery service runs.

```powershell
# Start in second-read
New-Item -ItemType Directory -Force local | Out-Null
Push-Location ../assay
python -m assay.passages --demo --out ../second-read/local/passages.json
Pop-Location
Push-Location ../triplicate/src
python -m triplicate.review --out ../../second-read/local/attempts.json
Pop-Location
python review.py --evidence examples/tray.json --passages local/passages.json --attempts local/attempts.json --decide --out local/decision.json --preview local/tray-v1.json
Get-Content local/tray-v1.json
```

For the **synthetic approval only**, respond in order with

```text
contradicts
The count fell 40% but both per-order rates equal 1%.
2027-01-15T06:30:00Z
CLEAR
```

Omit both input flags for the standalone fixtures. Omit `--preview` to keep the
decision private. The preview is a new local JSON file. Approval requires an
explicit judgment, nonempty reason and timestamp. Clearance covers every excerpt.
Raw attempts, source documents, private reasons and notes never enter the preview.
Use fresh output names on repeat runs. Keep the ignored `local/` directory private.

## Scope and validation

The case declares an ordered pair of distinct periods, metric and unit. Each
source contains the document in `text` plus its ID, URL and literal quote.
Offsets are zero-based Unicode character positions with exclusive ends.
To resolve a repeated match, copy its displayed SHA-256 hex digest into
`source_revision` and its one-based index into `occurrence`. Changing the
document invalidates the pin. Inspect the original text before re-anchoring.

The checker accepts “The METRIC rate fell by P%.” and two consecutive sentences
like “PERIOD, N of D UNIT had a METRIC.” Counts are integers. It compares
the quoted observations with the declared labels, uses exact rational arithmetic
and records a reason in `calculation_detail` when it cannot conclude. Relative
reduction is 100 × (before rate − after rate) / before rate. Unsupported wording,
missing denominators, a zero baseline or ambiguous evidence remain unknown.

Both companion files bind `claim_id` and `claim_text`. See the sibling examples
for minimal shapes. `ac.passages.v1` carries available, empty or unavailable
retrieval separately from proposed candidate stances. `ac.attempts.v1` carries
private shared config, unique attempts including failures, and totals.
The checker recomputes changes across consecutive successful labels.

The validator in `skills/second-read/scripts/review_contract.py` accepts these
required fields for `ac.review.v1`.

| Field | Values |
| --- | --- |
| schema_version | ac.review.v1 |
| review_id, claim_id, claim_text | Nonempty strings |
| sources | Nonempty array with source_id, HTTP(S) url and quote per entry |
| quote_status | exact / ambiguous / missing |
| calculation_status | consistent / inconsistent / unknown / not_applicable |
| support | supports / contradicts / insufficient / unreviewed |
| review_state | draft / approved / withdrawn |
| visibility | private / public |
| revision, supersedes | Positive integer and prior review ID, null for revision 1 |
| reviewed_at | ISO timestamp or null |

Source extensions carry `source_revision`, `occurrence` and boolean `cleared`.
Only exact, dated, approved public decisions with `cleared: true` on every
excerpt qualify for a preview. A contradiction can explain a correction.
The consumer checks predecessor history. No files are uploaded.

## Regression checks

```sh
python -B -m unittest -q
python -I review.py examples/case.json examples/a.json examples/b.json examples/c.json
```

The old case ID remains `b44af4fe3ad41ccb`. The legacy checker accepts all
three files and reports the original numeric range of 40.
