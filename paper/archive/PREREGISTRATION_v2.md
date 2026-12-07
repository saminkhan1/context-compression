# Pre-registration (DRAFT): "Thinking Through Data"

**Status: DRAFT, not frozen.** Placeholders marked `[U1]`, `[P1]`, `[P5]` are filled from the dev-only pilots
logged in `LAB_NOTEBOOK.md`. The draft becomes binding only when it is timestamped on OSF (or as a signed git tag)
**before the first confirmatory run.** No test-split table described here has been generated or shown to the model
before that timestamp.

## 1. Questions

- **Q1.** When a reasoning model reads a structured table in context, how do its reasoning tokens, latency and
  accuracy depend on the rows the question touches, the file's size in tokens, the operator, the selectivity and
  the format?
- **Q2.** Does a model fit on small tables predict those quantities on larger held-out tables and on real tables?
- **Q3.** When answering needs both structured filtering and reading comprehension of free text, how do reading,
  a code agent and a hybrid (code selects the slice, the model reads it) compare in accuracy and tokens?

## 2. Instrument

- **Model:** Inkling-2-Mini (thinkingmachines, 26B MoE, open weights), served by Splash 1.7.2 on one Mac with
  `--max-context 128K`, `--request-timeout 30m` and the family-default sampling (temperature 1.0).
- **Reasoning effort:** `minimal` (template level 0.1) unless stated. `high` (0.9) on the subsets named below.
  Reasoning cannot be disabled (`LAB_NOTEBOOK.md`, 2026-12-07).
- **Harness:** `harness2.py`, fingerprint recorded in every record. Its prompts are the frozen prompts of
  `bench/harness.py`; the new `slice-read` prompt is in `harness2.SLICE_PROMPT`.
- **Workers:** a fixed 2 concurrent requests.
- **Logging:** every call's input, output, reasoning tokens, `finish_reason` and latency, plus the full reasoning
  text.
- **Inputs:** pinned in `inputs.lock`. The generators `gen.py` and `semgen.py`, the note bank `semantic_bank.py`
  and the splits are hashed in §9.

## 3. Studies and design

### Study 1: price list (C1). Test split of `gen.py`.

**Tables.**
- Narrow tables (6 columns) at N ∈ {50, 100, 200, 400, 800, 1600, 2400, 3200}.
- Wide tables (10 columns, about 2x tokens per row) at N ∈ {50, …, 2400}.
- 6 independently seeded tables per (N, width) cell, rotating the three schema families.
- That is 90 tables and 900 questions: 10 per table.

**Questions.** Each table carries:
- 1 keyed lookup;
- 9 scans: count (about 5% selectivity), count-hi (about 40%), count2 (two predicates), sum, max, top3, argmax,
  and count-range and sum-range (a contiguous quarter of the id space).

**Arms and coverage.**

| Arm | Coverage |
| --- | --- |
| `read-csv`, minimal effort | all 900 questions (primary) |
| `agent`, frozen agent prompt with preview | all 900 |
| `read-csv`, high effort | 2 tables per cell, N ≤ 1,600 |
| `read-json-compact`, `read-toon` | 2 tables per cell, narrow N ≤ 1,600, wide N ≤ 800 (window limit) |
| `read-csv` repeats | `[U1]` repeats on 2 tables per cell, N ≤ 800 (noise estimate) |

**Fit set and held-out set.**
- The fit set is N ≤ 1,600.
- The held-out cells are narrow 2,400 and 3,200, and wide 2,400.

### Study 2: compute vs comprehend (C3). Test split of `semgen.py`; notes from the held-out paraphrase family B.

**Tables.**
- Orders tables with a free-text note, at N ∈ {200, 800, 2400}.
- Semantic levels: S0 (structured `issue` column), S1 (literal keyword), S2 (keyword-free paraphrase).
- Tables per level: `[P5]`. Planned: S2 has 8 per N (24 at the primary contrast's level), S0 and S1 have 4 per N.

**Questions.** K1 (one row), Ks (a structured slice of about 25 rows) and Kw (the whole table).

**Arms.** `read-csv`, `agent`, `slice-read`, with 2 repeats.

**Harness overhead.** The overhead c is applied analytically: +3,896 input tokens per model turn, the measured
Claude Code Bash-tool overhead from REPORT §2. This assumes the overhead does not change behaviour.

### Study 3: real tables (H2b)

- 20 DataBench tables, 10 of them dev tables, are row-subsampled to {200, 800, 1,600} rows.
- Templated count, sum, max and lookup questions run on real columns, with gold computed by code (`realgen.py`).
- Arms: `read-csv` (minimal) and `agent`.
- The 70 DataBench tables used in the exploratory pilot are listed in §8 as prior exposure.

## 4. Outcomes

- **R:** reasoning tokens of the reading call (`completion_tokens_details.reasoning_tokens`).
- **Latency:** wall-clock of the reading call, measured on a cold-cache, concurrency-1 subset of 40 calls.
- **Accuracy:** graded by each source's grader (`gen.grade`, the official DataBench comparator). Truncated
  answers count as incorrect in the primary analysis.
- **Tokens:** input + output over all calls of a record, including the hybrid's selection call.

## 5. Hypotheses and decision rules

Clusters are tables. Equivalence claims use 90% cluster-bootstrap CIs (TOST at α = 0.05). Directional tests are
one-sided cluster sign-flip tests. Decisions are made exactly as written here.

- **H1a, per-row cost.** Pooled over the 9 scan operators, fit
  log R = α_op + β·log T + γ·log F + δ·log(M+1), where T is rows touched, F is file tokens and M is matched rows, on
  the fit set by OLS with table-clustered bootstrap.
  - **Supported** if the 90% CI of β lies inside [0.7, 1.3].
- **H1b, rows not tokens.** In the same model, the 90% CI of γ lies inside [−0.25, 0.25]. This is identified by
  width: wide tables double F at a fixed T.
  - If γ is outside, report "reasoning scales with file tokens", either way.
- **H1c, lookups.** For lookup, the 90% CI upper bound of the slope of log R on log N is below 0.2.
- **H2a, held-out sizes.** The H1a model, fit on N ≤ 1,600, predicts the median R of each held-out
  (N, width, operator) cell within a factor of 1.5, in at least 80% of the 27 held-out scan cells.
- **H2b, real tables.** The same model, with no refit, predicts the median R of each (table size, operator) cell of
  Study 3 within a factor of 1.5 in at least 70% of cells.
- **H3, error hazard. `[P1]`**
  - **If** P1 finds 3 or more non-truncation errors in 30 dev questions at 1,600–3,200 rows: a logistic model of
    correctness on log T, per operator family, fit on N ≤ 1,600, has a lower held-out Brier score than a
    constant-per-operator baseline. The one-sided paired bootstrap over tables must have a lower bound above 0.
  - **Otherwise** H3 is dropped and accuracy versus size is descriptive.
- **H4, hybrid. `[P5]`** In the mixed quadrant (S2, Ks slice, N = 2,400):
  - **(a)** `slice-read` accuracy exceeds `agent` accuracy. One-sided sign-flip over 24 tables, plus a
    pre-specified minimum effect of 10 pp at the point estimate.
  - **(b)** `slice-read` tokens are at most 0.5 times `read-csv` tokens: the 95% upper bound of the ratio is below
    0.5.
  - **(c)** `slice-read` is non-inferior to `read-csv` in accuracy at a 5 pp margin.
- **Holm family:** {H3, H4a, H4c} at α = 0.05. H1 and H2 are decided by their CI and prediction rules.
- **Confirmatory replications (not headline):**
  - agent tokens are flat in N: 90% CI of the slope of log(agent tokens) on log N inside [−0.1, 0.1];
  - the preview reduces agent turns: Inkling's Study 1 `agent` vs `agent-nopreview` on 2 tables per cell. If
    budget allows, this is exploratory.

## 6. Analysis details

- **Censoring.** A reading call that hits `max_tokens` (32,000; 48,000 in Study 2 at N = 2,400) is right-censored
  for R.
  - **Primary:** Tobit (censored-normal) on log R.
  - **Sensitivity:** OLS with censored calls set to the cap, and OLS excluding them. The decision uses the primary
    analysis.
- **Infrastructure errors** are retried up to 4 times. Records still errored are reported and excluded from R,
  and count as incorrect for accuracy.
- **Repeats** are averaged within (question, arm) before cluster resampling.
- **Trace anatomy (C2, descriptive)** uses `trace_align.py`: coverage, qualifying recall, strategy class, and the
  missed rows for wrong answers. Gate P4 (precision ≥ 90% on 30 hand-checked traces) decides whether C2's
  mechanism claims are made.

## 7. Kill criteria (stated before data)

- Within-cell spread of R (ratio of the 90th to the 10th percentile) above 3 after covariates, in more than half of
  the cells: no price-list claim; the paper is a descriptive measurement study.
- H2a fails: report miss rates; no predictive claim.
- P4 fails: C2 is limited to strategy counts.
- Compute hard stop: 300 machine-hours.

## 8. Prior exposure (exploratory, excluded from confirmatory claims)

- TOON seeds 777 and 9001: pilots and U1.
- Dev splits of `gen.py` and `semgen.py`: P1–P5.
- Paraphrase family A.
- DataBench pilot tables, 140 questions over 70 test tables: `pilots/ids-db.json`.
- The Haiku study (`bench/`) is frozen and re-analysed only.

## 9. Frozen files (sha256 recorded at freeze)

`harness2.py`, `gen.py`, `semgen.py`, `semantic_bank.py`, `realgen.py`, `stats2.py`, `trace_align.py`,
`grade2.py` and `inputs.lock`. Hashes go in `prereg.lock` and are generated by `scripts/freeze.sh` at the
timestamp.
