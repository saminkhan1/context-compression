# How a model reads a table

*What in-context reading costs, when the model double-checks, and when to hand data to code.*

*Wexpro Labs, December 2026. An exploratory study of one model, Inkling-2-Mini, run locally. It follows
[Read or query?](../bench/REPORT.md), our earlier study. The raw runs are in this repository, and every number
here can be recomputed without model calls (see [Reproduce](#7-reproduce)). The findings come from development
data and were not confirmed on held-out data. The limits are listed once, in [section 5](#5-limits).*

## TL;DR

When a model answers a question about a table in its context, it seems to do two different things. First it
**recalls** whatever stands out, in one pass and almost for free. Then it may **re-check row by row**, at about
7–10 reasoning tokens per row. The re-check is where the cost goes. Whether the model runs it depends on **how much
the target stands out**, not on what the answer needs. Counting needs work written out in the trace; looking up does
not. Given the choice, the model reaches for code even where reading is cheaper.

- **Reading has a price list per operation.** In reasoning tokens per row: about 7 for count and max, 10 for sum,
  13.5 for argmax. A keyed lookup costs 50–200 tokens in total and grows only slowly with table size. Without a
  re-check, reading costs 0.1–0.3 tokens per row. *Caveat: one model; the price list predicts real tables within
  ×2, a bound chosen after ×1.5 failed.*
- **Whether the model double-checks depends on how much the target stands out.** Re-checks ran on 36/48 questions
  whose target was an ordinary value, against 19/48 when the same target stood out. When the target was absent:
  9/12 against 0/12, at about 12× the cost. The direction holds in 16/18 tables and at every threshold we tried.
  *Caveat: the two arms ran in different sessions.*
- **Counting needs written-out work; looking up does not.** Forced to answer after a quarter of its reasoning
  (400 rows), the model still got lookups right 6/6, but counts 0/6 and sums 0/6. Where a planted error in the
  trace was corrected, the model had re-read that row in the table. *Caveat: 6 questions per cell, 12 traces.*
- **The model picks the wrong tool, and harness rules decide code-mode accuracy.** Reading is cheaper below about
  35–45 rows. On 16–24-row tables it was as accurate as code and cheaper on 24/24 questions, yet the model chose
  code 23/24 times. On OOLONG questions about meaning, code scored 4.44/12, but 9.00/12 once the harness forced a
  final answer (reading: 8.13). *Caveat: 12 questions.*
- **File format did not change reasoning cost detectably.** JSON at 2.85× the input tokens of CSV gave the same
  accuracy (23/24 each) and a per-row reasoning difference of −0.6 ± 0.9 tokens. *Caveat: low power; about ±2
  tokens per row cannot be excluded.*

## 1. Setup

**Model.** Inkling-2-Mini, a 26B mixture-of-experts model under Apache-2.0, served locally by Splash through an
OpenAI-compatible API. Reasoning effort is `minimal` everywhere, the lowest setting. **This model's reasoning
cannot be turned off,** so every arm reasons. That is unlike the thinking-off reading arms of the earlier study.

**What we measure.** R is the number of reasoning tokens the model emits before answering, as reported by the
server. N is the number of rows in the table, and R/N is the cost per row. A run counts as a **re-check (sweep)**
when R/N > 2.5. This threshold was read off the development data. Section 2.2 shows the main result at every
threshold from 1.0 to 3.5, and also with no threshold at all.

**Data.**

| Source | What | Size |
| --- | --- | --- |
| Generated tables (`gen.py`) | Synthetic employees, orders and events tables; rows, width, operation and number of matches varied independently; "needle" tables with a single-value predicate | 16–3,200 rows; 6 questions per cell, typically 3–12 tables per cell |
| DataBench real tables (`realgen.py`) | Six development tables, row-subsampled; templated questions with code-computed gold answers | 43 questions at 200 and 800 rows |
| OOLONG-synth, validation split (`extgen.py`) | Labelled text items (spam, TREC question type) in 8K–32K windows: structured, hybrid and meaning ("semantic") questions | 30 questions in 4 windows |
| TOON benchmark suite | The earlier study's datasets, read as TOON, seed 777 | small and large regimes |

**Arms.** All arms use the frozen prompts byte for byte (`harness2.py`).
- **read:** the table is in context as CSV, unless stated otherwise.
- **code:** the agent writes Python against the file. It gets up to 6 executions, and each execution prints at
  most 3,000 characters.
- **hybrid:** code selects a slice, and the model reads the slice.
- **code + per-item calls:** the code may call the model once per item.
- **choice:** the model decides between read and code.

Each question ran once.

## 2. Findings

Each finding gives the numbers and, next to them, the caveat that limits them. Counts are primary. The only
p-values are the table-level tests in section 2.2.

### 2.1 The price list

**Reading cost splits into a fixed part and a per-row part, and the per-row rate depends on the operation.**

| Operation | Reasoning tokens per row (synthetic, 400 rows) | Real DataBench tables (200 and 800 rows) |
| --- | --- | --- |
| count | 7.05 | 7.3 |
| max | 7.34 | 4.3 (4.9 counting re-checks only) |
| top-3 | 7.6 | — |
| count, two conditions | 8.35 | — |
| sum | 10.4 | 14.1 (real numbers are longer) |
| argmax | 13.5 | — |
| lookup | 51–193 tokens in total | 106 tokens at 200 rows, 185 at 800 |

- **Lookups are sublinear, not constant.** On synthetic tables the median goes from 59 tokens at 50 rows to 115 at
  400 rows (log-log slope 0.32). On real tables the slope is 0.40. On the TOON suite, field lookups had medians of
  33–175 tokens.
- **Without a re-check, reading is almost free.** It costs 0.06–1.62 tokens per row, against 3.19–15.2 with one.
  The per-row costs fall into two clusters, which is why a single average cost per row is misleading.
- **Transfer to real tables.** We fitted the price list on synthetic tables and applied it to the DataBench tables.
  It predicted the median reasoning cost within ×2 in all 8 cells (operation × size); the worst cell was at 1.99×.
  Within ×1.5 it held in 5/8 cells. The misses: max costs less than predicted (×0.50–0.67), and lookups at 800 rows
  cost more (×1.61). Accuracy on the real tables was 42/43. On flat 100-row TOON tables, aggregation and filtering
  cost 8.5–9.1 tokens per row, in line with the table.

> **Caveat.** One model. The ×2 criterion was chosen after ×1.5 failed, and both bounds are knife-edge (1.991 and
> 1.502). There are 5–6 questions per cell.

### 2.2 The double-check depends on salience

**Design.** We used the same 18 tables twice, with 48 paired questions at 200 and 800 rows, and 0, 1 or 5 matching
rows.
- In the **pop-out** version, the target value is outside the column's vocabulary and occurs nowhere else
  ("City99" among City00–City19).
- In the **in-vocabulary** version, the target is an ordinary value ("City09"), removed from all other rows.

| Re-check test | Ordinary target | Pop-out target | Target absent: ordinary / pop-out |
| --- | --- | --- | --- |
| R/N > 1.0 | 38/48 | 21/48 | 10/12 / 0/12 |
| R/N > 1.5 | 38/48 | 20/48 | 10/12 / 0/12 |
| R/N > 2.0 | 38/48 | 19/48 | 10/12 / 0/12 |
| **R/N > 2.5 (used throughout)** | **36/48** | **19/48** | **9/12 / 0/12** |
| R/N > 3.5 | 36/48 | 18/48 | 9/12 / 0/12 |

- **The table is the unit.** Questions share tables, so we test at the table level, with no multiplicity
  correction.
  - **Threshold-free test:** the mean log cost ratio (ordinary / pop-out) is positive in **16/18 tables**. Exact
    one-sided sign-flip p ≈ 4×10⁻⁵.
  - **At R/N > 2.5:** 12 tables positive, 5 zero, 1 negative; p = 0.0004 (0.0002–0.0005 across the thresholds
    above).
  - **Absent-target tables:** 6/6 positive, p = 0.016. That is the smallest p-value 6 tables can give.
- **Cost.** When the target was absent, the ordinary-target question cost a geometric mean of **11.7×** the
  pop-out one (median 10.1, range 2.2–48). The pop-out absent questions cost 39–174 reasoning tokens in total, so
  the model declared absence without scanning. With one match the ratio is 3.3× (geometric mean); with five it is
  1.6×.
- **Accuracy stays at ceiling** with reasoning: 48/48 ordinary, 47/48 pop-out. **Without reasoning, salience does
  change accuracy.** Listing the matching ids at 200 and 800 rows, the leading list was right in 10/18 pop-out
  samples and 3/18 ordinary ones. That is scored leniently, with the gold list first and trailing text allowed;
  strictly scored it is 4/18 vs 1/18.
- **It is a shift in probability, not a switch.** Ordinary-target "exists" questions at 800 rows mostly did not
  re-check: 2 of the 3 absent ones were clear no-sweeps.
- **The visual-search analogy.** In visual search, a target defined by a single distinctive feature "pops out": it
  is found about equally fast however many distractors there are. Searching for an ordinary target is slower, and
  target-absent trials are the slowest (Treisman & Gelade, 1980; Wolfe, 1994). The model's cost pattern has the
  same shape. This is an analogy for the behaviour, not a claim about mechanism.

> **Caveat.** The two arms ran in different sessions. The pop-out arm ran with 2 workers under an earlier harness
> build, and the ordinary arm with 3 workers. The prompts were identical. One model.

### 2.3 Counting needs written-out work

- **Truncating the reasoning.** We cut the model's own trace at a fraction f of its length and forced an answer
  (400 rows, 6 questions per cell):

  | Operation | f = 0 (no trace) | f = 0.25 | f = 1 (full trace) |
  | --- | --- | --- | --- |
  | lookup | 6/6 | 6/6 | 6/6 |
  | max | 6/6 | 4/6 | 6/6 |
  | count | 0/6 | 0/6 | 6/6 |
  | sum | 0/6 | 0/6 | 5/6 |

  The full-trace control recovers 58/60 across all operations and sizes, so the method itself does not break
  answers. At 50 rows, counting with no trace still scores 4/6, so small counts are partly answerable without
  enumeration.
- **Listing is not counting.** With no reasoning at 50 rows and 5 pop-out matches, the model listed the matching ids
  correctly 9/9 times but counted them correctly 3/9 times (sums 0/9). At 400 rows with no reasoning, lookups were
  right 24/24 and counts 2/23 (of the answers that finished).
- **Errors survive when the model checks its notes instead of the table.** We planted one wrong row in 12
  count traces (cut mid-enumeration) and let the model continue, twice per trace.
  - 19/24 continuations still answered correctly; 5 carried the error (+1), from 3 of the 12 traces. Two traces
    carried it in both runs. The uncorrupted control was 24/24.
  - In every recovery we read, the model re-read that specific row in the table before answering ("Actually now I
    see row21 is City14 not City02").
  - Errors survived when the final tally was assembled from the trace's own marks. One propagating trace ran an
    explicit verification pass against its own notes and still missed the error.

> **Caveat.** 6 questions per cell, one run each. The surgery unit is 12 traces, not 24 independent trials. The
> recovery mechanism was read from the saved text by hand.

### 2.4 The model picks the wrong tool

- **Break-even.** On the synthetic tables, code costs about the same at any size: about 1.6–1.7k total tokens and
  about 280 output tokens, at 50 and at 400 rows. Reading cost rises linearly.

  | Basis | Reading slope | Break-even (scan questions, pooled) |
  | --- | --- | --- |
  | output tokens | 8.1 per row | **≈ 35 rows** |
  | total tokens (input + output, uncached) | 34.3 per row | **≈ 45 rows** |

  - **Direct check:** reading was cheaper on 24/24 questions at 16–24 rows, about tied at 50 rows (31/60), and
    never cheaper at 400 rows (0/60).
  - Per operation, the total-token break-even spans 37–66 rows, and wide tables cross earlier than narrow ones.
  - Accuracy on these questions: code 120/120, reading 117/120.
- **The model's own choice.** On 16–24-row tables, reading was as accurate as code (24/24) and cheaper on 24/24
  questions (median 669 vs 1,827 total tokens). The model still chose code 23/24 times, and 20/24 when told the
  prices.
  - Its median regret was +1,095 total tokens per question, and its median wall time was 5.6 s against 3.0 s for
    reading.
  - On 50-row lookups it chose code 6/6.
- **Questions about meaning (OOLONG-synth, validation split, 12 questions in 4 windows, official metric):**

  | Arm | Score | Median total tokens |
  | --- | --- | --- |
  | read | 8.13/12 | 24.8k |
  | hybrid (code selects, model reads) | 8.99/12 | 22.1k |
  | code | 4.44/12 | 25.8k |
  | **code with a forced final answer** | **9.00/12** | 33.3k |
  | code with per-item model calls | 5.56/12 | 97.0k |

  - **Plain code mostly failed by not answering.** 6 of its 8 misses were non-answers: the execution budget ran
    out. Forced to answer, the agent printed raw rows (at most 3,000 characters per execution) and judged them
    itself. On the larger spam windows that meant estimating from a sample.
  - **Per-item model calls** were used on 11/12 questions, at about one call per item (≈ 390). They cost about 4×
    reading's tokens (3.9× by median) and scored lower.
  - **On structured questions code wins on cost:** 6/6 at about 2.2k tokens, against reading's 5/6 at 26k.
  - **On hybrid questions, slicing wins:** 12/12 at 2.0k tokens, against reading's 12/12 at 9.9k.

> **Caveat.** 12 meaning questions, one run each, validation split. The 3,000-character output cap was never
> varied, so its effect is untested. The break-even uses two table sizes per line and counts tokens uncached at
> equal prices. Prompt caching moves the total-token figure toward the output-token one.

### 2.5 File format does not change reasoning cost

- **Format.** On the same 24 questions at 400 rows, JSON-compact used 2.85× the input tokens of CSV (2.64–3.16×).
  - Accuracy was 23/24 in each format, missing different questions.
  - The paired per-row reasoning difference (JSON − CSV) was −0.6 ± 0.9 tokens (SE; 18 scan questions). Our
    earlier cost model predicted +2.3 to +6.
- **Width does matter.** Wider rows (10 columns instead of 6) cost 9.0–9.7 reasoning tokens per row, against
  6.6–7.0 for narrow ones. Width also doubles CSV tokens per row (about 16 → 32), so this contrast cannot separate
  fields from tokens.
- **What it means in practice.** Re-encoding a table saves input tokens. It does not save reasoning.

> **Caveat.** Low power. The 95% interval is about −2.5 to +1.3 tokens per row, so an effect of about ±2 tokens per
> row cannot be excluded. Six tables.

### 2.6 Smaller observations

- **Majority questions do not stop early.** Asked whether a value is in the majority, the model counts. Its cost grew
  ×2.6 from 200 to 800 rows, against ×3.1 for an explicit count. Accuracy was 24/24 in both.
  - With no reasoning it answered "yes" on 47/48 narrow-margin questions. It answered "no" correctly only at the
    widest margin: 6/6 at 200 rows and 4/6 at 800.
- **No degradation of reading was detected up to 2,400 rows** on our semantic bank: 6/6, 5/6 and 5/6 at 200, 800
  and 2,400 rows. Six questions per size cannot detect a moderate decline.

## 3. Rules for harness builders

These follow from the findings above for this model. Check them on yours: the per-row costs are cheap to measure.

1. **Read small tables and keyed lookups.** Below about 35–45 rows, reading was cheaper than code and just as
   accurate. Lookups cost 50–200 tokens almost regardless of size.
2. **Send structured scans beyond that to code.** Count, sum, max and argmax cost 7–14 reasoning tokens per row when
   read. Code costs about the same at any size.
3. **For questions about meaning, read, or slice and then read.** If you use code mode, **always force a final
   answer.** That one rule took code from 4.44/12 to 9.00/12.
4. **Don't let the model choose between reading and code. Route by rule.** Left to choose, it picked code on 23/24
   tiny tables where reading was cheaper.
5. **Treat format re-encoding as an input-token optimisation, not a reasoning one.**
6. **A cheap "no" is not a full scan.** The model certified absence of a pop-out value without scanning (0/12
   re-checks, 39–174 tokens). It was right here, but no row-by-row check backs that answer. For ordinary values it
   usually scanned (9/12).

## 4. What we got wrong

These predictions failed or were withdrawn during the study. They are stated as such here and in
[`FINDINGS.md` §5](FINDINGS.md#5-refuted-or-withdrawn-predictions-stated-as-such-in-any-write-up).

- **Reasoning cost does not track input tokens per row.** Our first cost model predicted that JSON would cost +2.3 to
  +6 more reasoning tokens per row. It measured −0.6 (section 2.5).
- **"Certifying absence costs a full scan" fails for salient targets.** Pop-out absent targets cost 39–174 tokens
  with no scan. The prediction holds for ordinary targets (9/12 re-checks).
- **Majority does not stop early.** We expected property-tester behaviour, where cost depends on the margin and not
  on N. Instead cost grew with N, like counting (section 2.6).
- **"Code mode fails on meaning" is withdrawn.** Most failures were non-answers. With a forced final answer, code
  matched reading (9.00 vs 8.13/12) at higher cost.
- **"Offered sub-calls go unused" was a harness bug.** The per-item call function failed to import. With working
  calls, the model used them on 11/12 questions. Those runs are quarantined in `runs/_invalid_llm_import_bug/`.
- **"Max needs no reasoning" was confounded.** In all 6 synthetic tables the filtered maximum was also among the
  table's global top 5. On needle tables, max without reasoning collapses at 200 rows and above.
- **Corrected before publication:**
  - Lookups were first described as constant on synthetic data. They are sublinear (slope 0.32).
  - "Hybrid reading was cheaper than reading" rested on medians alone: it was cheaper on only 4/12 paired
    questions, so the claim was dropped.
  - A price note was first said to change nothing. It moved the model's choice from 1/24 to 4/24 reads, which is
    within noise.

## 5. Limits

> - **One model,** Inkling-2-Mini (26B MoE), run locally at minimal effort. Its reasoning cannot be turned off.
>   Nothing here has been shown to transfer to other models or effort levels.
> - **Development data,** typically 3–12 tables per cell and **one run per question.** No held-out confirmation was
>   run. A confirmatory design exists ([`PREREGISTRATION_v3.md`](PREREGISTRATION_v3.md)) but was neither frozen nor
>   run.
> - **Post hoc thresholds:** the re-check threshold R/N > 2.5 and the ×2 transfer criterion were chosen on the same
>   data. Section 2.2 shows the salience result does not depend on the threshold.
> - **Sequential pilots:** later pilots were designed after seeing earlier results.
> - **No multiplicity correction** across the many comparisons explored. Counts are primary. The only p-values
>   printed are the table-level tests in section 2.2.
> - **The salience arms ran in different sessions,** with different harness builds and worker counts.
> - **Trace readings are qualitative.** Recall-first strategies, recovery by re-reading, and the code agent's
>   sampling were read from saved reasoning text, partly by hand.

## 6. Related work

- **Reading vs code on tables.**
  - The DataBench paper found code generated from column names far more accurate than the CSV in the prompt: 63.0%
    vs 32.7–33.4% for ChatGPT-3.5 on DataBench Lite (Osés Grijalba et al., LREC-COLING 2024).
  - Kate et al. (EACL 2026) found that, without a schema in the prompt, answering directly beat code on extractive
    questions for 10 of 15 models.
  - Our break-even and price list say where the line between the two falls for one model, in tokens.
- **Long-context aggregation.** OOLONG (Bertsch et al., arXiv 2511.02817) measures aggregation over long contexts.
  We used its synthetic validation split.
  - The Recursive Language Models paper (arXiv 2512.24601, v1/v2) reports GPT-5 on OOLONG rising from 44.0 to 56.5
    in its recursive setup.
  - The same authors observe, informally, that Qwen3-Coder without a warning "will try to perform a subcall on
    everything". Our small local model also used per-item calls on almost every question (11/12), and scored lower
    than reading.
- **Reasoning as computation.** Emmons et al. (arXiv 2507.05246) distinguish chain-of-thought as rationalization
  from chain-of-thought as computation.
  - Our truncation result fits that split: counting needs the trace, lookups do not.
  - Reasoning Theater (arXiv 2603.05488) finds the final answer decodable from activations well before a CoT
    monitor can tell, especially on easy recall questions. That fits our lookups surviving truncation.
- **Token complexity.** In the BAPO-CoT model (arXiv 2602.02909), Majority needs Ω(n) chain-of-thought tokens for
  any constant-bandwidth BAPO-CoT. That is a model of an LLM, not a real one. Our majority cost grew with table
  size, which is consistent with this but is not a test of it.
- **Practitioner guidance.**
  - Anthropic's post on programmatic tool calling lists it as "Less beneficial when: … Working on tasks where
    Claude should see and reason about all intermediate results".
  - OpenAI's post on the Responses API computer environment suggests storing structured data in SQLite and querying
    only the rows needed.
  - Our rules in section 3 are a measured, single-model version of the same advice.
- **Visual search.** The feature vs inefficient search distinction is from Treisman & Gelade (1980), "A
  feature-integration theory of attention", and Wolfe (1994), "Guided Search 2.0".
- **Our earlier study.** [Read or query?](../bench/REPORT.md) measured reading against code agents on claude-haiku-4-5,
  mostly with thinking off. Its corrections are in [`REVIEW.md`](REVIEW.md).

## 7. Reproduce

The raw runs are in `paper/runs/`: per-question answers, per-call token usage, and reasoning traces in
`traces/*.jsonl.gz`. Everything below runs from a clone without model calls.

```sh
python3 paper/scripts/report_numbers.py | diff - paper/scripts/report_numbers.txt   # every number in this report (stdlib only)
cd paper && .venv/bin/python analysis_v3.py                                         # scorer and sweep self-check
```

- `report_numbers.py` prints each number with its source, section by section, in the order of
  [`FINDINGS.md`](FINDINGS.md). FINDINGS has the full propositions, the falsifiers and the verification log.
- **Re-running the model** needs a local Splash server serving Inkling-2-Mini and `harness2.py`. The setup is in
  [`README.md`](README.md).
