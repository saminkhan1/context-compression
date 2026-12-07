# Pre-registration v3 (DRAFT): "Thinking Through Data"

**Status: DRAFT, not frozen.** This replaces `archive/PREREGISTRATION_v2.md`, which is kept for the record. Why it changed
is set out in `FINDINGS.md` (dev results) and `LAB_NOTEBOOK.md`. v2's single-line cost law, its tokens-per-row
hypothesis (H1b) and its "code fails on meaning" framing were all falsified or withdrawn on dev data.

The draft becomes binding only when the user timestamps it, on OSF or as a signed git tag, **before the first
confirmatory run**. No test-split table or OOLONG test window described here has been generated, downloaded or
shown to the model before that timestamp. Placeholders `[REALDEV]` and `[LLMFIX]` were filled from the last two dev runs on 2026-12-07.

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
- **Session rule:** paired arms (Study A pop-out vs in-vocab; Study C csv vs json) run in the same session and
  queue, interleaved by table. On dev they ran in different sessions.
- **Probes:** raw completions (`probes/raw.py`, template verified token for token); `zerothink.py`, `truncate.py`
  and `surgery.py`.
- **Workers:** a fixed 2 concurrent requests, except the sub-call arms (`agent-llm`, `agent-llm-final`), which run
  at 1. Their fan-out of 4 threads over up to 539 items risks the 1,500 s execution timeout at higher concurrency;
  the dev LLMFIX ran at 1 with 0 timeouts. Latency is measured separately at concurrency 1.
- **Logging:** every call's tokens, `finish_reason`, latency and full reasoning text.
- **Positive controls (new).** Dev smoke passed for `agent-final` (tolerant parser) and `agent-llm-final` on 2026-12-07 (`runs/smoke-v3`). Before any confirmatory run, every arm with a tool gets a scripted smoke call proving
  the tool executes (the `llm()` bug lesson). A failure blocks the run.

## 3. Studies

Here r is repeats per (question, arm), and the table is the cluster.

| Study | Data | Design | r |
| --- | --- | --- | --- |
| **A: salience × presence (H1, H3, H8)** | `gen.py needle` test split | Paired pop-out vs in-vocab on the same base tables. k ∈ {0, 1, 5}; N ∈ {50, 200, 800, 3,200}; 12 tables per (k, N); ops: exists and count (k ≤ 1); count, sum, max and ids (k=5); arm `read-csv` | 3 |
| **B: one pass vs enumeration (H2, H7)** | `gen.py` test split: Study C tables at N ∈ {50, 400}, plus Study A needle k=5 at N=50 | Zero-reasoning answers (S=5 samples). Truncation f ∈ {0, .25, .5, .75, 1} on the repeat-0 traces of Study C at N=400 | 5 / 1 |
| **C: scan price and format (H3, H4)** | `gen.py` test split, P3 layout | N ∈ {50, 200, 400, 800, 1,600}; narrow and wide; 6 tables per cell; 9 scan ops plus lookup; `read-csv` (all), `read-json-compact` (narrow N ≤ 800, paired) | 3 |
| **D: policy (H5)** | `gen.py needle` tiny tables (N ∈ {16, 24}) plus P3 at N=50 | Arms `read-csv`, `agent`, `choice` on the same questions; 12 tables per N | 3 |
| **E: established semantic benchmark (H6)** | **OOLONG-synth test split** (downloaded only after the timestamp). Datasets spam and trec_coarse; context lengths 8K, 16K, 32K. **The first 8 windows by `context_window_id` per (dataset, length) cell** (all, if fewer): 48 windows, sized for
H6b, all native questions, regime tags fixed by `extgen.py` | Arms `read-csv`, `slice-read`, `agent` (no forced final; needed for H6a), `agent-final`, `agent-llm-final`. Official OOLONG metric. Exploratory side arms: `agent-final` at output caps of 3k, 10k and 30k characters; `agent-llm` without the forced final | 1 (r=2 on a 25% subsample of windows, to estimate noise) |
| **F: real tables (H3 out of sample)** | DataBench via `realgen.py`, 10 test tables (sha256-ordered selection rule in `realgen.py`), N ∈ {200, 800, 1,600} | ops lookup, count, sum, max; `read-csv` | 2 |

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
  N = 50–3,200), the 90% CI upper bound of the slope of log R on log N is < 0.5, i.e. clearly sublinear against the sweep elasticity of about 1 (H3b).
  - Changed from v2's < 0.2: on dev real-table lookups the slope was about 0.40 (106 → 185 tokens from N = 200 to
    800). Synthetic and TOON lookups were flatter.
  - The slope point estimate is reported, and < 0.2 is a secondary descriptive check.
- **H2, retrieval/aggregation dissociation.** At zero reasoning on needle k=5 with N=50, P(ids correct) −
  P(count correct) > 0. Sign-flip over tables, with a minimum effect of 0.3 at the point estimate.
- **H3, mixture cost law.**
  - **(a)** Across Study A and C questions at N ≥ 200, a **latent** two-component mixture:
    - the model is R ~ (1−π(x))·LogNormal(μ₀(op), σ₀) + π(x)·LogNormal(log ρ(op, w) + β·log N, σ₁), where
      π(x) = logistic(op, k, log N, salience, presence);
    - it is fit by maximum likelihood (EM) **without using the sweep label s**;
    - it must achieve a higher held-out log-likelihood than a single log-normal regression
      log R = α(op, w) + β·log N + γ·log(k+1) + δ·salience with the same covariates;
    - evaluation is leave-one-N-out over N ∈ {200, 400, 800, 1,600, 3,200}: fit on the other sizes, then score the
      held-out size's R without its label;
    - **supported if** the summed held-out log-likelihood favours the mixture **and** the mixture wins in at least
      3 of the 5 folds.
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
- **H8, salience controls the sweep.** P(s=1) for in-vocab exceeds pop-out on paired base tables:
  - **(a)** pooled over k and N;
  - **(b)** for absent targets (k=0).
- **Holm family:** {H2, H5, H6a, H6b, H6c, H7, H8a, H8b} at α = 0.05. H1, H3 and H4 are decided by their CI and
  prediction rules.
- **Exploratory (not tested):**
  - H9: sweep as error correction (surgery with and without verification passes);
  - the F7 output-cap sweep;
  - zero-reasoning majority threshold;
  - reading degradation with OOLONG window size.

## 6. Analysis details

- **Censoring.** A call at `max_tokens` (32,000) is right-censored for R. For H3, censored calls are assigned to
  the sweep component and handled by a censored likelihood.
- **Infrastructure errors** are retried up to 4 times. Records still errored are reported, excluded from R, and
  count as 0 for accuracy.
- **Repeats** are averaged within (question, arm) before cluster resampling. π is estimated from repeats per cell.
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
- **Compute hard stop:** 300 machine-hours. If it is reached, Study E's `agent-llm` arm is cut first, then Study C
  wide tables.

## 8. Compute estimate

Dev throughput, in output tokens per second:
- 3 workers: about 136–139 aggregate, 47–49 per stream (IV, REALDEV);
- 2 workers: about 157 aggregate, 86 per stream (P6; minute-resolution timestamps);
- the sub-call arm at 1 worker with 4 threads: about 162.

3 workers showed no aggregate gain over 2, and per-stream decode fell by about 40%, so v3 fixes 2. The planned
2-vs-3 A/B was never run cleanly.

| Study | Estimate |
| --- | --- |
| A | 288 tables-by-question cells × 3 repeats, mostly short; about 10–15 h |
| B | under 2 h |
| C | about 15–25 h |
| D | about 2 h |
| E | about 40–70 h at 48 windows (the `agent-llm-final` sub-calls dominate). If the hard stop binds, `agent-llm-final` runs on the first 4 windows per cell |
| F | about 5–8 h |
| **Total** | **about 75–120 machine-hours** (estimated at about 140 tok/s; the 2-worker rate may shorten this) |

## 9. Frozen files (sha256 recorded at freeze in `prereg.lock` by `scripts/freeze.sh`)

`harness2.py`, `gen.py`, `extgen.py`, `realgen.py`, `probes/raw.py`, `probes/zerothink.py`, `probes/truncate.py`,
`probes/surgery.py`, `grade2.py`, `stats2.py`, `trace_align.py`, `inputs.lock` (with the OOLONG test-split revision
and checksums added at download, after the timestamp) and this file.
