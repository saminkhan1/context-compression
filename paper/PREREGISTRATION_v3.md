# Pre-registration v3 (proposed future confirmatory test, NOT RUN): "Thinking Through Data"

> **Status, 2026-12-07: proposed future confirmatory test, not run.** The study ended on its dev evidence
> (`FINDINGS.md`, exploratory). This document was never frozen (no `prereg.lock`, no tag), no test-split data was
> generated or downloaded, and no confirmatory run was made. It and its tooling (`runs/confirm.sh`,
> `analysis_h3a.py`, `analysis_tests.py`, `scripts/{smoke_check,ids,merge_sets,fetch_oolong_test,freeze}`) are kept
> as the starting point for a future study. A future study would re-check the tooling, finish the dry run (only the
> build stage and part of the smoke completed), then freeze before any test data.

**Original status: DRAFT, not frozen.** This replaces `archive/PREREGISTRATION_v2.md`, which is kept for the record. Why it changed
is set out in `FINDINGS.md` (dev results) and `LAB_NOTEBOOK.md`. v2's single-line cost law, its tokens-per-row
hypothesis (H1b) and its "code fails on meaning" framing were all falsified or withdrawn on dev data.

The draft becomes binding when it is frozen, **before the first confirmatory run**:
1. `scripts/freeze.sh` writes `prereg.lock` (the sha256 of every file in §9, plus the git HEAD);
2. the lock is committed;
3. the commit gets an annotated git tag `prereg-v3`.

The tag is independently timestamped once it is pushed to the public remote. Until then it is a local timestamp
only, and the write-up states which of the two applies.

No test-split table or OOLONG test window described here has been generated, downloaded or shown to the model
before the freeze. The one exception is the test split's file listing (names and sizes), read to size the
download. Placeholders `[REALDEV]` and `[LLMFIX]` were filled from the last two dev runs on 2026-12-07.

**Readiness changes of 2026-12-07** (before the freeze; see LAB_NOTEBOOK):
- **Every study is now runnable.** It is driven by `runs/confirm.sh`, and every stage was dry-run on dev items.
- **`extgen.py`** gained `--per-cell` and `--pattern`. The draft asked for 8 windows per cell, but the code took 1.
  With the defaults, dev builds are byte-identical.
- **H3a is implemented** (`analysis_h3a.py`) and was checked by simulation.
- **Compute was re-estimated** from dev wall times. Study A drops N=3,200, which dev never read with reasoning (only zero-reasoning probes) and which alone
  would have cost about 80 machine-hours. Studies A and C go from 3 repeats to 2.
- **The output-cap side arms are dropped.** The frozen agent prompt states the 3,000-character cap, so changing
  the cap without changing the prompt would mislead the model.
- **`probes/truncate.py`** now uses only repeat-0 traces, as §3 requires.

## 1. Questions

- **Q1 (mechanism).** When a reasoning model reads a table in context, what decides whether it answers from one
  pass (recall) or writes rows into its trace (enumeration)? Which operators need enumeration at all?
- **Q2 (price).** Is the reading cost a mixture, with a fixed cost plus an optional linear sweep whose probability
  depends on target salience, presence, operator and N? Does it follow rows and fields rather than input tokens?
  Does it predict cost on held-out sizes and on real tables?
- **Q3 (harness).** On an established semantic-aggregation benchmark, how do reading, a code agent with a
  forced-final rule, a code agent with per-item model calls, and a hybrid (code selects, model reads) compare, and
  at what cost?
- **Q4 (policy).** Does the model's own choice between reading and code follow its measured prices?

## 2. Instrument

- **Model:** Inkling-2-Mini (open weights), served by Splash on one Mac with `--max-context 128K` and family-default
  sampling (temperature 1.0).
- **Reasoning effort:** `minimal` (template level 0.1) throughout. Reasoning cannot be disabled.
- **Harness:** `harness2.py`, fingerprint recorded in every record. It contains:
  - the frozen `bench/harness.py` prompts (checked by `scripts/check_prompts.py`);
  - `slice-read`;
  - `agent-final` (`BUDGET_NOTE`);
  - the `agent-llm` helper (`llm.py`, importable since the 2026-12-07 fix);
  - `agent-llm-final` (per-item calls plus the same forced-final rule). Its prompts are identical to `agent-llm`
    (checked offline).
  - The forced-final arms (`agent-final`, `agent-llm-final`) parse code fences with `tolerant_python_block`, which
    accepts an info string after the fence (dev saw "```python code block"). The plain `agent` keeps the frozen
    parser.
  - Outcome definitions live in `analysis_v3.py` (official metric, non-answer detector, sweep indicator). Its
    self-check reproduces the dev numbers.
- **Session rule:** paired arms run in the same session and queue. On dev they ran in different sessions.
  - Study A, pop-out vs in-vocab: interleaved by base table. `scripts/merge_sets.py` merges the two builds so that
    pop-out table t and in-vocab table t are adjacent, and one harness call with 2 workers runs them side by side.
  - Study C, csv vs json-compact: run in per-N blocks, the csv block immediately followed by the json-compact block.
- **Probes:** raw completions (`probes/raw.py`, template verified token for token); `zerothink.py`, `truncate.py`
  and `surgery.py`.
- **Workers:** a fixed 2 concurrent requests, except the sub-call arms (`agent-llm`, `agent-llm-final`), which run
  at 1. Their fan-out of 4 threads over up to 539 items risks the 1,500 s execution timeout at higher concurrency;
  the dev LLMFIX ran at 1 with 0 timeouts. Latency is measured separately at concurrency 1.
- **Logging:** every call's tokens, `finish_reason`, latency and full reasoning text.
- **Positive controls (new).** Dev smoke passed for `agent-final` (tolerant parser) and `agent-llm-final` on
  2026-12-07 (`runs/smoke-v3`). This rule comes from the `llm()` bug.
  - Before any confirmatory run, the `smoke` stage of `runs/confirm.sh` runs every arm on 2 **dev** items, so no
    test item is spent. `scripts/smoke_check.py` then gates it.
  - An arm fails on any harness-side failure: an infrastructure error, ModuleNotFoundError, or an execution timeout.
  - Otherwise it passes if at least one record shows its tool executing: a code execution, a sub-call, a slice, or
    a tool choice.
  - A failure blocks every stage.
  - Validation: the gate fails the archived import-bug `agent-llm` run and passes every valid dev run.

## 3. Studies

Here r is repeats per (question, arm), and the table is the cluster.

| Study | Data | Design | r |
| --- | --- | --- | --- |
| **A: salience × presence (H1, H3, H8)** | `gen.py needle --split test --base-k 5` (one base table per (N, t), shared across k and salience) | Paired pop-out vs in-vocab on the same base tables. k ∈ {0, 1, 5}; N ∈ {50, 200, 800, 1,600}; 8 tables per (k, N); ops: exists and count (k ≤ 1); count, sum, max and ids (k=5); arm `read-csv` | 2 |
| **B: one pass vs enumeration (H2, H7)** | Study C tables at N ∈ {50, 400}; Study A k=5 tables at N=50 | Zero-reasoning answers (S=5 samples; all ops). H2 is tested on the **pop-out** k=5 tables; in-vocab is descriptive. Truncation f ∈ {0, .25, .5, .75, 1} on the **repeat-0** traces of Study C at N=400, ops lookup, count and sum | 5 / 1 |
| **C: scan price and format (H3, H4)** | `gen.py build --split test`, P3 layout | N ∈ {50, 200, 400, 800, 1,600}; narrow at every N, wide at N ≤ 800; 6 tables per cell; 9 scan ops plus lookup; `read-csv` (all), `read-json-compact` (narrow N ≤ 800, paired) | 2 |
| **D: policy (H5)** | `gen.py needle --k 3` tiny tables (N ∈ {16, 24}; 12 tables per N), plus the Study C N=50 tables | Arms `read-csv`, `agent`, `choice` on the same questions | 3 |
| **E: established semantic benchmark (H6)** | **OOLONG-synth test split**, downloaded only after the freeze by `scripts/fetch_oolong_test.py`. It keeps only the shards holding Study E rows and pins every scanned shard's sha256 | See the E design below | 1 (r=2 on the 25% subsample) |
| **F: real tables (H3 out of sample)** | DataBench via `realgen.py`, 10 test tables (sha256-ordered selection rule in `realgen.py`), N ∈ {200, 800, 1,600} | ops lookup, count, sum, max; `read-csv` | 2 |

**E design.**
- **Cells:** datasets spam and trec_coarse at context lengths 8K, 16K and 32K. In each (dataset, length) cell,
  **the first 8 windows by `context_window_id`** (`extgen.py --per-cell 8`), or all of them if fewer: up to 48 windows.
- **Questions:** `extgen.py`'s frozen rule. Per window, up to 3 semantic and 3 hybrid questions, by task-type
  priority then id. Unsupported answer types (dates) are skipped, and structured questions are excluded
  (`--structured 0`).
- **Arms by regime:**
  - `read-csv`: semantic and hybrid;
  - `slice-read`: hybrid (H6c);
  - `agent` (no forced final; needed for H6a): semantic;
  - `agent-final`: semantic;
  - `agent-llm-final`: semantic, run first on the first 4 windows per cell, then the rest.
- **Metric:** the official OOLONG metric.
- **Noise subsample:** the first 2 of the 8 windows per cell (25%) get a second repeat in every arm.
- **Contingency:** if the test split has fewer than 48 windows in total, every available window is used.
  - If fewer than 100 semantic questions result, H6b and H6d are reported as underpowered: the CI and test are
    still given, and a pass of H6b is not claimed as non-inferiority.
  - This rule is fixed before the download. On dev, the 4 local validation shards held 2 windows per cell, which
    says nothing about the test split.
- **Side arms:** none. The output-cap arms are dropped (see the readiness changes above), and `agent-llm` without
  the forced final was characterised on dev.

**Prior exposure, excluded from confirmatory claims:** everything in v2 §8, plus every dev run in `runs/`
(queue2–queue9). That includes OOLONG validation shards 0–3 and the DataBench dev tables in `data/real/dev`.

## 4. Outcomes

- **R:** reasoning tokens of the reading call.
- **Sweep indicator** s = 1[R/N > 2.5], **defined only for N ≥ 200**.
  - The threshold was chosen from the dev distribution, which is bimodal (most runs below 1.62 or above 3.19).
  - The region between is **not empty**: 7 dev runs at N ≥ 200 fall inside it (2.12–2.79), so the threshold
    misclassifies some runs.
  - The 1.5 and 3.5 sensitivity analyses are therefore required, and H8 must hold at all three thresholds.
    (Dev: the pooled cluster test held at 1.0, 2.5 and 3.5.)
  - At N=50 a no-sweep answer of about 130 tokens already exceeds 2.5 per row, so N=50 cells enter H3 through R
    alone and are excluded from H8.

- **Accuracy:** graded by each source's comparator: `gen.grade`, the official DataBench comparator, and the official
  OOLONG metric (exact match for labels; 0.75^|err| for numbers). Non-answers (code taken as FINAL, empty, or
  unparsable) count as 0 and are **reported separately**. Truncated calls count as 0.
- **Zero-reasoning and truncation probes:** a forced answer that ends at the length limit (the model starts
  reasoning in the answer channel) is scored **incorrect** in the primary analysis. The clean-finish rate is
  reported per cell, and accuracy among clean finishes is secondary.
- **Tokens:** input + output over all calls, including sub-calls and the hybrid's selection call. Cached and
  uncached input are reported separately.

## 5. Hypotheses and decision rules

Directional tests are one-sided exact or Monte Carlo sign-flip tests over tables (table means of repeat-averaged
outcomes). Equivalence uses 90% cluster-bootstrap CIs (TOST at α = 0.05).

- **H1, near-flat retrieval.** For lookup (Study C, N = 50–1,600) and for exists on pop-out targets (Study A,
  N = 50–1,600), the 90% CI upper bound of the slope of log R on log N is < 0.5, i.e. clearly sublinear against the sweep elasticity of about 1 (H3b).
  - Changed from v2's < 0.2: on dev real-table lookups the slope was about 0.40 (106 → 185 tokens from N = 200 to
    800). Synthetic and TOON lookups were flatter.
  - The slope point estimate is reported, and < 0.2 is a secondary descriptive check.
- **H2, retrieval/aggregation dissociation.** At zero reasoning on pop-out needle k=5 with N=50, P(ids correct) −
  P(count correct) > 0. Sign-flip over tables, with a minimum effect of 0.3 at the point estimate.
- **H3, mixture cost law.**
  - **(a)** Across Study A and C questions at N ≥ 200, a **latent** two-component mixture:
    - the model is R ~ (1−π(x))·LogNormal(μ₀(op), σ₀) + π(x)·LogNormal(log ρ(op, w) + β·log N, σ₁), where
      π(x) = logistic(op, k, log N, salience, presence);
    - it is fit by maximum likelihood (EM) **without using the sweep label s**;
    - it must achieve a higher held-out log-likelihood than a single log-normal regression
      log R = α(op, w) + β·log N + γ·log(k+1) + δ·salience with the same covariates;
    - evaluation is leave-one-N-out over N ∈ {200, 400, 800, 1,600}: fit on the other sizes, then score the
      held-out size's R without its label;
    - **supported if** the summed held-out log-likelihood favours the mixture **and** the mixture wins in at least
      3 of the 4 folds;
    - the exact model, EM settings, starting points, ridge penalties and censoring treatment are in
      `analysis_h3a.py` (frozen). A fold in which a held-out op or (op, width) level is unseen in training counts as
      a loss for the mixture; the design rules this out.
    - Check before the freeze, by simulation of the confirmatory design (10 replicates each):
      - on data generated from the single line, the mixture was supported 0/10 times;
      - on data generated from a mixture with dev-like parameters, it was supported 10/10 times (4/4 folds each);
      - all folds were valid.
      On dev data the mixture won its two well-populated valid folds by about 90 nats each. The dev design lacks the
      full op × N grid, so its N=400 fold was invalid.
    - The label s is used only for H8 and for description. (Fixed after review: an earlier draft conditioned the
      component on s, which is computed from R and so could not fail.)
  - **(b)** In the sweep component, the 90% CI of the elasticity of R on N lies inside [0.7, 1.3].
  - **(c) Out of sample:** the per-operator price list from Study C (median R/N per op at N=400; a constant median
    for lookup), with no refit, predicts the median R of each Study F (N, op) cell **within a factor of 2, in ≥ 70%
    of cells** (primary). Within 1.5 is reported as secondary.
    - Set from REALDEV, and corrected after the independent re-analysis: the dev version was 8/8 within 2 (one cell
      at 1.99×) and **5/8 (62.5%) within 1.5** (one cell at 1.502×).
    - So the v2-style 1.5/70% rule failed on dev. The factor-2 rule is the one dev supports, knife-edge at n = 5–6
      per cell. Study F uses r = 2, which reduces the noise in the cell medians.
    - The prediction does **not** use the observed sweep rate. A second, sweep-conditioned prediction is reported as
      secondary.
- **H4, format invariance.** The paired json-compact − csv difference in reasoning tokens per row (sweep runs only,
  table as cluster) has a 90% CI inside [−1, 1] → supported. A CI excluding 0 by more than 1 → refuted.
  - Otherwise → **inconclusive**, reported as such. It is not counted as support.
  - Expected half-width from dev variance (per-run sd 3.9 tokens per row; 24 tables × 9 ops × r=3) is 0.25 if the
    noise is within-question, and up to 1.3 if it is between-question. So inconclusive is a live outcome, and it is
    stated in advance.
- **H5, policy regret.** On tiny tables, the `choice` arm's total-token regret against the cheaper equally-accurate
  arm (from the paired `read-csv` and `agent` runs) is > 0. Sign-flip over tables.
- **H6, harness on an established benchmark** (OOLONG test, semantic regime):
  - **(a)** `agent` without the forced-final rule has a non-answer rate > 0.2 (exact binomial lower bound).
  - **(b)** `agent-final` is non-inferior to `read-csv` on the official metric at a **0.15 margin**: the 90% cluster
    bootstrap CI (window as cluster) of the per-question difference has its lower bound above −0.15.
    - Sized from dev: per-question difference sd 0.56. With 48 windows × about 3 semantic questions, the expected
      90% half-width is about 0.08. With v3's earlier 24 windows it would have been 0.11, wider than the old 0.10
      margin, so the test could not have been passed.
  - **(c)** `slice-read` uses ≤ 0.5 × `read-csv` tokens on hybrid-regime questions (95% upper bound of the ratio),
    and is non-inferior in accuracy at a 0.05 margin.
  - **(d)** `agent-llm-final` (per-item model calls from code, with the forced-final rule, so that termination is
    not confounded with label quality) vs `read-csv` on the official metric: two-sided sign-flip over windows at
    α = 0.05.
    - Set from LLMFIX: sub-calls executed in 100% of the 21 attempts on dev.
    - Dev without the forced final: 5.56 vs 8.13/12, and 5.56 vs 6.56 on the 9 answered questions, at 4× the tokens.
    - Secondary (descriptive): per-window label error of the per-item tallies against gold class counts. On dev
      this was 0.4–10% on spam (variable across runs) and 13–20% on trec (systematic: abbreviation under-assigned,
      entity over-assigned).
- **H7, load-bearing by operator.** The area under P(correct | f) over f ∈ [0, 1] is higher for lookup than for
  count and for sum (paired over tables), at N=400.
- **H8, salience controls the sweep.** P(s=1) for in-vocab exceeds pop-out on paired base tables (Study A,
  N ∈ {200, 800, 1,600}; the cluster is the base table (N, t), with the outcome averaged over k, ops and repeats
  for H8a, and over ops and repeats at k=0 for H8b):
  - **(a)** pooled over k and N;
  - **(b)** for absent targets (k=0).
- **Holm family:** {H2, H5, H6a, H6b, H6c, H7, H8a, H8b} at α = 0.05. H1, H3 and H4 are decided by their CI and
  prediction rules.
- **Exploratory (not tested):**
  - H9: sweep as error correction (surgery with and without verification passes);
  - zero-reasoning majority threshold;
  - reading degradation with OOLONG window size.

## 6. Analysis details

- **Censoring.** A call at `max_tokens` (32,000) is right-censored for R. For H3, censored calls are assigned to
  the sweep component and handled by a censored likelihood.
- **Infrastructure errors** are retried up to 4 times. Records still errored are reported, excluded from R, and
  count as 0 for accuracy.
- **Repeats** are averaged within (question, arm) before cluster resampling. π is estimated from repeats per cell.
- **Analysis code.**
  - H3a is frozen in `analysis_h3a.py`.
  - The other tests (H1, H2, H3b, H3c, H4–H8, the Holm step and the §7 spread criterion) are in
    `analysis_tests.py`, **frozen with this file**. Where §5 leaves an operational detail open, the choice is fixed
    there and marked "op:":
    - 5,000-draw percentile cluster bootstrap with seed 3;
    - for H3b, 300 refits;
    - H4's "refuted" means the whole CI lies beyond ±1;
    - for H5, the reference is the cheaper arm among those with the best accuracy;
    - H6c's p-value is the larger of its token and accuracy sign-flip p-values;
    - H7 is an intersection-union test over count and sum.
  - It was validated on dev analogues on 2026-12-07 (`--dev`). It reproduces the FINDINGS dev numbers where they
    exist: H3c 8/8 within ×2 and 5/8 within ×1.5; H5 median regret 1,094 tokens vs 1,095 in FINDINGS.
  - Any analysis beyond these files is exploratory and labelled as such.
  - Monitoring during the runs is limited to `confirm.log`: run counts, stage times and errors.
- **Trace strategy (descriptive):** recall-first vs scan-as-discovery, by the positional classifier, validated on
  30 hand-labelled traces before use.

## 7. Kill criteria (stated before data)

- **H8a fails** (no salience effect on the test split): the mechanism story of F3 is dev-only and is not claimed.
- **H3a fails** (the mixture does not beat a line): report the price list descriptively, with no mixture claim.
- **Within-component spread** (replaces v2's spread criterion, which the bimodality would have triggered by
  construction): if, in the sweep component, the 90th/10th percentile ratio of R/N exceeds 3 in more than half of
  the (op, N ≥ 200) cells, no per-operator ρ is claimed. On dev the max/min ratio, which is stricter than
  p90/p10 at n ≈ 6, was ≤ 3 in 18 of 23 cells. The cells are (op, N ≥ 200) with ≥ 3 sweep runs in P3, REALDEV, P6
  and IV k=5; the failing cells are P3 count-hi, count-range and count2, and REALDEV max@200 and sum@200. The criterion is not expected to
  fire, but it could.
- **Positive-control failure** in any arm: that arm is dropped from confirmatory claims.
- **Compute hard stop:** 300 machine-hours. If it is reached, the cuts are made in this order:
  1. Study E's `agent-llm-final` beyond the first 4 windows per cell;
  2. Study E's noise subsample;
  3. Study C at N=1,600.

## 8. Compute estimate

Dev throughput, in output tokens per second:
- 3 workers: about 136–139 aggregate, 47–49 per stream (IV, REALDEV);
- 2 workers: about 157 aggregate, 86 per stream (P6; minute-resolution timestamps);
- the sub-call arm at 1 worker with 4 threads: about 162.

3 workers showed no aggregate gain over 2, and per-stream decode fell by about 40%, so v3 fixes 2. The planned
2-vs-3 A/B was never run cleanly.

Re-estimated on 2026-12-07 from the dev mean wall time per call, by arm and N (2–3 concurrent workers;
machine time ≈ Σ wall / 2). Dev read-csv means: about 7 s at N=50, 18 s at 200, 67 s at 400 (narrow) and 87 s at
400 (wide), and 300 s at 1,600. Sizes dev never ran (wide at 800; agent-llm-final over a full test window) were
extrapolated.

| Study | Calls | Estimate |
| --- | --- | --- |
| A | 8 tables × 8 ops × 2 saliences × 4 N × 2 repeats = 1,024 | about 13–15 h (N=1,600 dominates) |
| B | about 1,200 short zero-reasoning calls plus 180 truncation calls | about 4–5 h |
| C | csv 1,080 (narrow 600, wide 480) + json 480 | about 18–22 h |
| D | about 1,700 short calls | about 2–3 h |
| E | about 144 semantic and 144 hybrid questions per arm, plus a 25% second repeat | about 30–40 h (`agent-llm-final` at 1 worker: about 12–15 h) |
| F | 240 | about 4–5 h |
| **Total** | | **about 70–90 machine-hours** |

The earlier 75–120 h figure assumed N=3,200 in Study A at about 25 h; the dev wall times put it at about 80 h.

## 9. Frozen files (sha256 recorded at freeze in `prereg.lock` by `scripts/freeze.sh`)

`harness2.py`, `gen.py`, `extgen.py`, `realgen.py`, `probes/raw.py`, `probes/zerothink.py`, `probes/truncate.py`,
`probes/surgery.py`, `grade2.py`, `stats2.py`, `trace_align.py`, `analysis_v3.py`, `analysis_h3a.py`, `analysis_tests.py`,
`runs/confirm.sh`, `scripts/merge_sets.py`, `scripts/ids.py`, `scripts/smoke_check.py`,
`scripts/fetch_oolong_test.py`, `inputs.lock` and this file.

`inputs.lock` changes once, by design. After the download, the OOLONG test shards' sha256 values (from
`fetch_log.json`) are appended, and the new hash is recorded in `prereg.lock` as a second, dated line.
