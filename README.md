# Deeptech First Principles

**If the science works, what changes? Why these founders? What should this round prove?**

I wrote [Deeptech in First Principles](https://ahammadshibil.com/book/) to put the questions I ask about deeptech in one place. I use this skill when I’m reading a paper, thinking about a company or deciding whether to spend more time with a founder.

At pre-seed I might be willing to pay for the first repeatable result. At seed I might be willing to pay for the first demonstration in the setting that matters. In both cases I want to know **what I need to believe today and what I’m paying to find out**.

[One skill](skills/deeptech-first-principles/SKILL.md) does the whole review. The checks I built for Second Read now run inside it. I want the reviewer to trace an important claim back to the original work, redo the calculation and make the strongest case against its own conclusion before giving me one answer.

## Try it on a pitch

In a web chat, attach the [complete chat guide](SECOND-READ.txt) and your material. In a coding assistant, [install the skill](#install-in-a-coding-project). You can also use the [short version](skills/deeptech-first-principles/SKILL.md) on its own.

```text
Use $deeptech-first-principles on this pre-seed pitch.
Would you back the founders today? What did they see that others missed?
Tell me which risk matters most, what the cheque could establish
and the one question that would change your mind.
```

For a first call, ask whether to meet. For a paper, ask which constraint changed and who could build a company around it. To check one claim, give the source material and ask what it actually supports.

### A fictional example

A team tells me its new kiln lining cuts heat loss through the shell by **45%**. I ask the plant how much gas goes towards that loss. About **30%**. They need to save **16% per accepted batch** to justify shutting down for a retrofit, at the same quality and throughput.

Even if the lab result carries over completely, that gives me **0.45 × 0.30 = 13.5%**. I’d take the call. I’d pass on the round today.

The founders think the kiln could also warm up faster on short runs. I’d ask for the plant’s operating records. Can they account for another 2.5 percentage points without counting the same saving twice?

If they can, I’d consider funding a demonstration at the plant. That’s a different risk from hoping the arithmetic will work out.

Read the [pitch](examples/round.json) and the [worked answer](examples/round-answer.json). The answer is hand-written. The offline checker verifies source excerpts and required fields. A person still needs to assess the calculation and judgement.

## How the review works

| Question | Where to look |
| --- | --- |
| What changes for the user and what remains difficult? | [First principles](skills/deeptech-first-principles/SKILL.md) |
| Would I back this team, given the stage and evidence? | [Round guide](skills/deeptech-first-principles/references/round.md) |
| What does this result establish? | [Technical comparison](skills/deeptech-first-principles/references/deep-tech.md) · [Sector examples](skills/deeptech-first-principles/references/sectors.md) |
| What might I be taking for granted? | [Check a claim](skills/deeptech-first-principles/references/check-claim.md) · [Trace its origin](skills/deeptech-first-principles/references/trace-provenance.md) · [Challenge the decision](skills/deeptech-first-principles/references/risk-inversion.md) |
| How do I rate a thesis if I want scores? | [Optional scorecard](skills/deeptech-first-principles/references/pre-seed.md) |

The framework draws on the book’s [two frontiers](https://ahammadshibil.com/book/chapter-2/), [company design](https://ahammadshibil.com/book/chapter-6/), [death variable](https://ahammadshibil.com/book/chapter-8/), [capital allocation](https://ahammadshibil.com/book/chapter-10/) and [founder judgement](https://ahammadshibil.com/book/chapter-13/).

## Install in a coding project

From the root of this repository, choose the destination your assistant uses. The installer needs Python 3.10+ and runs four examples offline.

```sh
python install.py .agents/skills
```

For Claude Code, use `python install.py .claude/skills`. For a personal Codex install use `python install.py ~/.codex/skills`. Start a new session if the skill list is cached. Invoke `$deeptech-first-principles` in Codex or `/deeptech-first-principles` in Claude Code. The [installer](install.py) skips identical files and stops before writing if it finds a conflict. Without Python, copy the [skill directory](skills/deeptech-first-principles/) as a unit. The prompt works without running the checker.

**Upgrading from Second Read.** Move the old `second-read` directory and any prior `deeptech-first-principles` installation outside your assistant’s skills directory first. Keep your edits. The old `check-claim`, `trace-provenance` and `risk-inversion` directories from this repo can also be archived. All three guides are bundled now. Replace `$second-read` in saved prompts with `$deeptech-first-principles`. The original chat download and repo-root CLI still work.

## Check a saved decision

```sh
python review.py examples/round.json
python review.py examples/round.json examples/round-answer.json
```

The first command prints the review prompt for your own assistant. The second checks a saved reply. From an installed skill directory use `python scripts/review.py` with the same arguments. No model or network connection is built into Python.

For your own case, copy the example into the ignored `local/` directory and replace the company, stage and source excerpts. Keep dated evidence separate from your decision if you’re testing a past deal. Use an assistant approved for your material.

In round mode, `decision.must_hold` explains the premise and the evidence for it today. `decision.fundable` explains what the team can learn with this cheque, or why you would wait. `decision.opening` explains which consideration decides the vote. There is one founder vote in `decision.bet`. Meeting the founders, liking the underlying idea and committing at a particular price are separate questions.

Older round and deep-tech claim answers belong with their original prompts. The prompt ID has changed, so generate fresh answers when switching versions. Keep historical replays intact.

## Would your AI give the same answer twice?

Run this example from the repo root with Python 3.10+.

```sh
python review.py examples/case.json examples/a.json examples/b.json examples/c.json
```

```text
a.json | contradicted | sources log
b.json | contradicted | sources log, update
c.json | supported | sources digest
3/3 files passed the format and quote checks.
Verdicts | contradicted 2, supported 1
Sources cited in some answers only | digest, log, update
Numeric answers | 3/3 valid files
Min 0 | Max 40 | Range 40
```

All three answers are hand-written examples. [Answer C](examples/c.json) is deliberately wrong. Its quote is real, but the digest says nothing about the denominator. **An exact quote can still support a bad inference.** Use disagreement to find what to reread.

### Compare your own runs

1. Copy [the case](examples/case.json) into a new `local/` folder as `case.json`. Give it one claim and a map of source IDs to text. Keep `metric` only if you want a number. Define its unit and direction.
2. Run `python review.py local/case.json`. Paste the printed prompt into three fresh chats. For a repeatability check, keep the model, settings, and tools fixed. Record them alongside your answers.
3. Save each raw JSON reply in `local/` as `a.json`, `b.json`, or `c.json`. Leave a failed run’s file missing and include its path in the command.

```sh
python review.py local/case.json local/a.json local/b.json local/c.json
```

One answer works too. The script makes no network requests. It checks the prompt ID, verdict, source IDs, and exact quote text. It shows missing or invalid files and exits nonzero if any fail. It calculates a range only with at least two numeric values. A missing value never becomes zero.

For investment diligence, add `"mode": "deep-tech"` to a single-claim case. The prompt includes the investment guide. The checker also requires three nonempty text fields, `comparison`, `limit` and `next_check`. The assistant judges the science and the investment implications. The script checks the response format and exact quotes. To try the fictional example, run the first command to read the prompt and the second to check the saved answer.

```sh
python review.py examples/deep-tech.json
python review.py examples/deep-tech.json examples/deep-tech-answer.json
```

The ID changes with the case or prompt. It cannot authenticate a run or detect copied responses in different files. Check the reasoning, units, independence, and original documents yourself. Run the offline tests with `python -m unittest -v`.

### Replay investment votes offline

Record a dated decision per opportunity before opening later files. To compare with a committee's actual votes, use event IDs tied to the specific company, round and date. For example, save `{"A":"invest","B":"pass","C":"unpriced"}` and compare with `{"A":"invest","B":"invest","C":null}`. Use null for an unknown historical vote. Keep unpriced cases visible. A record of funded deals alone leaves false positives untested.

```sh
python review.py --backtest votes.json committee.json
```

For a historical review, use the detailed format for every row of `votes.json`. Keep the committee file unchanged. Run separate files for dated pre-seed offers, reconstructions and any other stages.

```json
{
  "A": {"idea":"yes", "bet":"yes", "call":"invest", "offer":"priced"},
  "B": {"idea":"yes", "bet":"yes", "call":"pass", "offer":"closed"},
  "C": {"idea":"unclear", "bet":"no", "call":"pass", "offer":"missing"}
}
```

Copy `idea.verdict`, `decision.bet` and `decision.call` from each saved review. Use `priced` for an offer this investor could evaluate, `closed` for a documented access barrier and `missing` for unknown terms. Only priced rows with a known committee decision enter the agreement calculation. The investment count includes every priced offer even when the original vote is unknown. The short format assumes comparable terms on every invest or pass.

“Reviewer only” counts offers the reviewer would take and the committee would decline. “Committee only” counts the reverse. Agreement cannot establish which investment performed better. Preserve the dated terms and thesis alongside the votes. Evaluate returns against cash flows separately.

### Compare deadline forecasts only when requested

Save both sets of forecasts before gathering the outcomes. Use the same event IDs in all three JSON objects. Keep the original wording, cutoff and supporting records next to the files. For example, compare `{"A": 50, "B": 60}` with `{"A": 80, "B": 40}` against `{"A": 1, "B": null}`. Use whole percentages and outcomes of 1 for yes, 0 for no and null for unknown.

```sh
python review.py --forecast before.json after.json outcomes.json
```

The example improves from 0.25 to 0.04 on A. B could reverse the result. The command reports the range across every possible resolution of missing events. It checks arithmetic and paired IDs. The reviewer must verify dates, comparable definitions and outcome evidence.

### Review a pre-seed or seed round offline

Both company modes start with a cited `idea` object. It asks whether the idea is worth pursuing (`yes`, `no` or `unclear`), with the insight, change, value, ceiling and confidence. When scoring, put the five ambition marks in `idea.points`. The other three scores follow separately.

Use `"mode": "round"` for a qualitative decision. By default the reviewer gives an idea verdict, a founding vote (`yes` or `no`), the reasons and what would change the vote. Omit `decision.call` and `decision.price`.

Opt in separately with `"scores": true` for thesis marks or `"pricing": true` for a deal review. Pricing requires `decision.call` (`invest`, `pass` or `unpriced`) and a `decision.price` explanation. A negative founding vote requires a pass. Leave missing terms open unless asked to propose them. The dedicated `pre-seed` scorecard mode still produces scores.

In `decision.team`, replace the old `signal` rating with an account of a choice (`judgment`) and change over time (`growth`). Use `null` for either when the record is insufficient. Include `coaching`, `revisit` and an `evidence` array of exact source and quote pairs. Only two null observations permit an empty array.

Put the passage both perspectives interpret first in `decision.evidence`. Write the outlier case in `miss` and the skeptical case in `countercase`. Name the assumption that decides your vote in `opening` and what could change it in `reversal`. The checker verifies fields and quotes and rejects duplicate arguments. You judge whether each interpretation fits the passage.

When scoring, both company modes ask for two top-level text fields before the marks. Use `comparison` for the product, buyer, alternative and unit of value. Use `limit` for what the evidence supports and where it could fail to transfer. The guide is included in the prompt. No network access is needed.

Use the company example below. For a stage-specific decision, set `"mode": "round"` and add `"stage": "pre-seed"` or `"stage": "seed"`. Include the founders' prior work, access and progress in the source excerpts when available. The checker verifies the fields and citations. Exercise judgment about the decision itself.

For multiple bets, add a `"thesis"` string and run one case per thesis with the same sources. For example, compare `"A cheaper replacement panel"` with `"Lower annual heating costs for the factory"`. A cheaper part could leak more heat. Each answer is tied to its own prompt. Regenerate older round answers with the new questions.

### Run a pre-seed scorecard offline

Copy [the company example](examples/pre-seed.json) into `local/`. Keep `"mode": "pre-seed"` and replace the company and source excerpts. Give the first command's prompt to your assistant and save its JSON reply. Run the second command with your own paths to check it. The example below uses the included fictional company and hand-written response.

```sh
python review.py examples/pre-seed.json
python review.py examples/pre-seed.json examples/pre-seed-answer.json
```

The assistant chooses the marks and explains the evidence. Python checks all four sets of five marks, required explanations and exact quotes, then totals each axis separately. A `null` mark widens the interval by two. Each reply gets its own breakdown. Read the rationale and proof in the reply before acting on a score.

## Where the ideas came from

[Biotech Investment Workbench](https://github.com/BowenZZZZZZZ/biotech-investment-workbench) separates evidence, interpretation and unanswered questions for individual assets. [DD-Copilot](https://github.com/jjpp01x/dd-copilot) checks quantitative claims against source text. The sector guide links to technical references for specific comparisons. Deeptech First Principles runs in your existing assistant without installing or sending data to those projects.

[Assay](https://github.com/ahammadshibil/assay) inspired the distinction between finding a source and establishing a claim. [Triplicate](https://github.com/ahammadshibil/triplicate) inspired fixing the input, reporting failures, and showing the spread. [AutoNext](https://github.com/ahammadshibil/autonext) contributed the idea of judging decisions with evidence available at the time.

We also drew on [FActScore](https://github.com/shmsw25/FActScore) for breaking prose into checkable claims, [SciFact](https://github.com/allenai/scifact) for linking verdicts to passages, and [ALCE](https://github.com/princeton-nlp/ALCE) for checking the contribution of each citation. This repo contains original instructions, code, and synthetic examples. It runs none of those projects or their benchmarks.

[MIT license](LICENSE)
