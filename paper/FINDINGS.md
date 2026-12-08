# Findings (final; exploratory)

2026-12-07. **These are the study's final findings, and they are exploratory.** On 2026-12-07 the decision was to
end the study on the dev evidence: no confirmatory run was made (§7). This file states what the dev pilots support
as precise, falsifiable propositions, each with its evidence, its scope and the test that would settle it. Numbers
come from `LAB_NOTEBOOK.md` (raw data in `runs/`) and were checked by an independent re-analysis (§8).

**Limits to read every proposition against:**
- **One model:** a single local model (Inkling-2-Mini, minimal effort, served by Splash). Nothing here has been
  shown to transfer to other models or effort levels.
- **Small cells:** typically 3–12 tables per cell and 1–3 repeats. The p-values are table-level sign-flip tests on
  few clusters, with no multiplicity correction across the many comparisons explored.
- **Thresholds chosen post hoc on the same data:**
  - the sweep indicator R/N > 2.5, read off the dev distribution;
  - the ×2 price-transfer criterion, set after REALDEV, where ×1.5 failed at 5/8;
  - the lookup-flatness bound of 0.5, revised after seeing real-table slopes of about 0.4.
- **The pilots informed one another:** later ones were designed after seeing earlier results (garden of forking
  paths).
- **Status:** treat every proposition as a hypothesis with supporting dev evidence, not an established result.

Evidence tiers follow `OPTION_SPACE.md`:
- **[M]** measured here (dev, single model: Inkling-2-Mini, minimal effort, Splash);
- **[E]** measured on an established external benchmark;
- **[R]** reported by others and verified (`research/VERIFIED_CLAIMS.md`);
- **[D]** derivation;
- **[C]** conjecture.

## 1. Setup and notation

| Symbol | Meaning |
| --- | --- |
| T | a table with N rows, presented in context (CSV unless stated) |
| q = (op, P) | question: operator op ∈ {lookup, exists, count, sum, max, ids, majority, …} over the rows satisfying predicate P |
| k | number of rows satisfying P (matches) |
| R | reasoning tokens the model emits before answering (the serial work) |
| A | 1 if the answer is correct |
| arms | **read** (table in context); **code** (agent writes Python over the file; `agent`); **hybrid** (code selects a slice, the model reads it; `slice-read`); **code+llm** (code may call the model per item; `agent-llm`); **choice** (the model picks read or code) |
| pop-out target | the predicate value never occurs elsewhere and is out of the column's vocabulary (City99 among City00–19) |
| in-vocab target | the predicate value is an ordinary vocabulary value (City09) removed from all other rows (§3, F3b) |

## 2. The model of in-context reading the data supports

**Two stages.** The stages are inferred from the trace text and from token counts. "Parallel" is a mechanistic
*interpretation* of recall without enumeration, not an observation of attention.

1. **One-pass recall.** The model writes down matching rows before any enumeration: "I see SKU-199 appears once
   at row 230" [M]. Its cost does not grow with N.
   - It dominates at N ≥ 200 (19/24 traces).
   - At N=50, most traces (7/12) find the targets during a scan instead.
   - Recall is fallible. The one needle error in 84 runs was a recalled wrong row.
2. **Serial enumeration** writes rows into the trace at ρ tokens per row written. It occurs for two different
   reasons:
   - (a) **Necessary:** the operator needs a serial pass over the retrieved or matching rows (count, sum). Even 5
     retrieved rows cannot be counted without writing them out (F2).
   - (b) **Optional:** a completeness sweep over all N rows, run with a probability π(op, k, N, salience). The
     probability is far lower for pop-out targets and for absence of a pop-out target (F3a, F3b). The sweep
     re-derives answers from the source, which is how corrupted or mis-recalled state gets corrected (F5, F3a).
     So it is verification, not idle cost, but on clean pop-out items it is mostly redundant.

**Cost law, revised** [M, dev; replaces the S1 form a + b·tokens/row]:

  E[R | op, N, k, w] ≈ c₀(op) + ρ(w)·m(op, k) + π(op, k, N)·ρ(w)·N

where:
- m(op, k) is the rows that must be enumerated: about k for count, sum and max over a retrieved set, and 0 for
  exists and lookup;
- ρ(w) depends on **row complexity w** (fields per row, nesting), **not on input tokens per row** (F4);
- π rises sharply for non-salient (in-vocabulary) targets: sweeps occur on 36/48 in-vocab vs 19/48 pop-out
  questions, and 9/12 vs 0/12 when the target is absent (F3b). Salience shifts π; it does not switch recall on or
  off.

The law is a **mixture**, not a line. Per-row cost on the same cell is bimodal: 0.06–1.62 tokens per row (no
sweep, including rare partial sweeps) vs 3.19–15.2 (sweep). **The sweep test used throughout is R/N > 2.5.** The region
between the modes is not empty: several runs at N ≥ 200 lie in 2.12–2.79 (7 or 8, depending on which arms are
pooled), so the test misclassifies a few runs. Conclusions are checked at 1.0 and 3.5. Medians of small samples are therefore not estimates of anything. The confirmatory analysis must
model π and ρ separately (§7).

## 3. Propositions

Each proposition gives a claim, evidence, scope and a falsifier. "Refuted" items are listed in §5 and are not
softened.

**F1: lookups are near-flat in N.** R for a keyed lookup grows far more slowly than N: sublinear, with a log-log
slope of about 0.3–0.4 (0.32 on synthetic P3 medians, 0.40 on real tables). It is not constant.
- [M] P3 lookups cost 51–193 tokens at N = 50–400; the medians go 59 → 115 (slope 0.32). The falsifier below
  (slope > 0.2) therefore fires on synthetic data too, not only on real tables (n = 6 per cell; one 139-token
  outlier at N=50).
- [E] TOON-suite field retrieval costs a median of 33–175 tokens at N = 50–2,000 (small and large sets, 0.04–2.5
  tokens per row).
- [E] DataBench real lookups cost 106 tokens at N=200 and 185 at N=800: near-flat, but not constant. H1's slope
  bound of < 0.2 is at risk; the dev slope is log(1.75)/log 4 ≈ 0.40 on these medians.
- **Falsifier:** the slope of log R on log N is > 0.2 (H1c).

**F2: retrieval dissociates from aggregation.** In one pass with no reasoning, the model can *list* pop-out rows
but cannot *count* them. Count and sum need serial tokens even when k is tiny.
- [M] Zero reasoning at N=50, k=5: ids correct 9/9, count 3/9, sum 0/9. P3 at N=400: lookup 24/24, count 2/23
  (stop-finished answers; 2/24 of all).
- **Scope:** one-pass listing is firm only at N=50. At N = 200 / 800 / 3,200, ids are right in 2/9, 2/9 and 1/9
  samples. Counting answers that start correctly before the model drifts into reasoning, they are right in 4/9, 6/9
  and 3/9. Count stays near 0 everywhere.
- [M] Truncation ordering (forced answer after 25% of the trace, N=400): lookup 6/6, max 4/6, count 0/6, sum 0/6.
  **Control:** a forced answer after the full trace (f = 1) recovers 58/60, so the method is valid. At f = 0,
  N=400: lookup 6/6, max 6/6, count 0/6, count2 0/6, sum 0/6.
- **Theory link** [D/C]:
  - existence and listing a single-token match are OR/selection, which hard attention computes in O(1) layers;
  - exact count reduces to Parity, which is outside UHAT (the conjecture in `research/wave3_puremath_tcs.md`).
  - So the dissociation is the predicted one. It is **evidence consistent with**, not a test of, the separation:
    the model is not a UHAT.
- **Scope:** "max needs no reasoning" is **not** claimed. P3 max (19/24 at zero reasoning) is confounded, because
  the filtered maximum lies in the global top 5 in 6/6 tables. Needle-max collapses at N≥200.

**F3a: the linear cost of reading is largely an optional verification sweep.**
- Per-row cost is bimodal: 0.06–1.62 tokens per row vs 3.19–15.2, with a rare partial-sweep mode.
- At N ≥ 200 the dominant strategy (19/24 traces) is recall-first: the model writes down the target rows, then
  optionally sweeps. At N=50, 7/12 traces find the targets *during* a scan instead.
- [M] Sweep rate for pop-out targets, measured as R/N > 2.5 (identical to R/N > 1 except for one partial sweep:
  k=1 count at N=800 is 2/6 at > 2.5 and 3/6 at > 1):

  | Condition | Sweep rate |
  | --- | --- |
  | exists | 0/24 |
  | count, k=0 | 1/12 |
  | count, k=1 | 7/12 |
  | count, k=5 | 5/6 |
  | max, k=5, N=800 | 0/3 |

  Sweeps fall with N at fixed k.
- [M] Accuracy is 48/48 on k ∈ {0, 1} with or without a sweep, which is at ceiling.
- For k=5 the only error in 84 needle runs was a no-sweep recall error (row 358 recalled for 558): no-sweep 1/7
  wrong vs sweep 0/29 at the declared R/N > 2.5 (1/6 vs 0/30 at R/N > 1.0; the 1.15 sum run is the swing). "The sweep buys no accuracy" is **not** claimed; see F5 for its error-correcting role.
- [M] Absent targets cost about 130 tokens at N=800. The model asserts absence without scanning (see F3c).

**F3b: target salience controls the sweep (feature vs inefficient search).**
- **Design:** paired control on the same tables, with the pop-out marker replaced by an ordinary vocabulary value
  that is removed elsewhere (17/200 rows differ).
- [M] Sweep rate (R/N > 2.5):

  | Targets | In-vocab | Pop-out | Discordant pairs (in-vocab only / pop-out only) |
  | --- | --- | --- | --- |
  | all | 36/48 | 19/48 | 18 / 1 (exact McNemar one-sided p = 3.8e-5) |
  | absent (k=0) | **9/12** | **0/12** | — |

  - The absent-target sweeps split by question: count 6/6; exists 3/3 at N=200; exists at N=800 had 2/3 clear
    no-sweeps (R/N 0.38 and 0.14) and one partial sweep (2.45).
  - For absent targets the paired cost ratio (in-vocab / pop-out) has median 10.1 and geometric mean 11.7. For
    k=1: 2.35 and 3.32. For k=5: 1.11 and 1.63.
  - The per-k cluster tests are not individually significant for k=5 (p = 0.125–0.25) or k=1 (p = 0.125). The
    effect comes from k=0, helped by k=1.
- **Cluster-level test.** Questions share tables, so the unit is the table: the exact sign-flip over per-table
  mean differences gives:
  - all 18 tables: one-sided p = 0.0004 (12 positive, 5 zero, 1 negative);
  - absent-target tables: 6/6 positive, p = 0.016, the minimum attainable with 6 tables.

  The per-question McNemar p is not used.
- **Threshold sweep (added 2026-12-07, offline audit).** The result does not depend on the post hoc 2.5:

  | Sweep test | In-vocab | Pop-out | Absent: in-vocab / pop-out | Table-level p (18 tables) |
  | --- | --- | --- | --- | --- |
  | R/N > 1.0 | 38/48 | 21/48 | 10/12 / 0/12 | 0.0005 |
  | R/N > 1.5 | 38/48 | 20/48 | 10/12 / 0/12 | 0.0004 |
  | R/N > 2.0 | 38/48 | 19/48 | 10/12 / 0/12 | 0.0002 |
  | R/N > 2.5 | 36/48 | 19/48 | 9/12 / 0/12 | 0.0004 |
  | R/N > 3.5 | 36/48 | 18/48 | 9/12 / 0/12 | 0.0002 |

  The single item that swings the absent count is in-vocab exists at N=800 (R/N 2.45).
- **Threshold-free test (added 2026-12-07).** Per table, take the mean of log(R in-vocab / R pop-out) over its
  paired questions. It is positive in **16/18 tables**, exact one-sided sign-flip p ≈ 4e-5 (3.8e-5); 6/6 absent
  tables, p = 0.016. This needs no sweep threshold and is the test to print. No multiplicity correction.
- [M] With reasoning, accuracy is at ceiling (in-vocab 48/48, pop-out 47/48).
- **Without reasoning, salience does change accuracy.** ZEROIV needle-ids, scored by the leading id list (gold
  list exact, trailing text allowed): pop-out 10/18 vs in-vocab 3/18. Under strict grading it is 4/18 vs 1/18.
  In-vocab errors insert or drop ids *inside* the list; pop-out errors are trailing additions.
- **Reading:**
  - salience sets the probability π that the model trusts its one-pass retrieval, and (at zero reasoning) how good
    that pass is. It is not an on/off switch: in-vocab exists at N=800 rarely sweeps, both present (0/3) and absent
    (2/3 clear no-sweeps), and is correct;
  - the analogue to visual search is flat absent-trial cost for feature search and exhaustive absent trials for
    inefficient search (Treisman; Wolfe). The "exhaustive" side rests mainly on count questions; exists at N=800
    departs from it.
  - **Session caveat:** the pop-out arm ran in queue6 (2 workers, an earlier harness fingerprint) and the in-vocab
    arm in queue7 (3 workers). The prompts were identical, but the sessions differ. v3 runs both arms in one
    session.

**F3c: when the certificate prediction holds depends on salience.**
- [D] In the query model, certifying "no match" needs n queries, while "yes" needs 1.
- [M] For non-salient targets it mostly holds: 9/12 absent trials scan (count 6/6, exists 3/6). For pop-out targets
  it fails: absent-target cost is 39–174 tokens on the paired items, and 0/12 trials scan.
- **Interpretation:** the cost of in-context reading is set by two things:
  - what one attention pass can retrieve reliably (an OR over a salient token is O(1) in a circuit model);
  - whether the model trusts that pass.

  Query complexity is the right model only when the one-pass channel is not trusted. This is a methodological
  point for the paper.

**F4: no detectable format effect; cost follows rows and fields, not tokens.**
- [M] JSON-compact vs CSV on the same 24 questions at N=400, with 2.85× the input tokens (2.64–3.16):
  - accuracy is equal (23/24 each, missing different items);
  - the paired per-row reasoning difference is −0.6 ± 0.9 (SE; 18 scan questions); table-level (6 tables)
    two-sided p = 0.59;
  - the S1 b-term predicted +2.3 to +6. It is refuted.
  - **Power is low.** The approximate 95% CI is −2.5 to +1.3 tokens per row, so an effect of about ±2 tokens per
    row cannot be excluded. Read this as "no detectable effect", not invariance.
- [M] Width (more fields per row) does raise ρ: narrow 6.6–7.0 vs wide 9.0–9.7 tokens per row on P3 (scan
  medians at N=50 and N=400). Width also doubles CSV tokens per row (about 16 → 32), so this contrast is
  confounded with tokens per row.
- [E] TOON-suite aggregation and filtering cost 8.5–9.1 tokens per row on flat 100-row tabular data, and 12–22
  on nested or wide (github, nested) data. Same ordering.
- **Falsifier:** a confirmatory format contrast with |Δρ| > 1 token per row.

**F5: reasoning is load-bearing by operator, firmly at N=400.** Truncating the trace destroys count and sum
answers and leaves lookup answers intact (F2 table). At N=50, count with no trace still scores 4/6, so small-table
counts are partly answerable without enumeration.
- [M] Single-row corruption of a count trace, two runs on the same 12 cuts (the unit is the trace: 12 traces, not
  24 independent trials):
  - corrupt: 19/24 continuations correct, 5 propagate +1, coming from 3 traces;
  - control: 24/24.
- **Propagation is trace-specific and reproducible.** The same two 400-row traces propagate in both runs. Both
  use a "value yes/no" enumeration, where the corruption plants an explicit "yes" mark: 4/10 such continuations
  propagate, vs 1/14 unmarked.
- **Mechanism, read from the saved text (SURGERY2):**
  - **Every observed recovery re-reads the specific CSV row before finalizing** ("Actually now I see row21 is
    City14 not City02"; "168 SKU-101 yes? Need check rows 167/168").
  - In 4 of 7 unmarked cuts (all at N=50) the model first wrote a tally *including* the bad row, then corrected it.
  - Propagation happens when the final tally is assembled from the trace's own marks without re-reading that row.
    One propagating trace (n400-wide-0) ran an explicit verification pass against its own recall list and touched
    row 159's name, but never re-checked its city. **Verification passes do not by themselves re-derive from the
    source.**
  - **Two explanations compete:**
    - format: the planted line matches the trace's own match-mark format (in the unmarked traces, earlier matches
      carry inline markers and the planted line does not);
    - row count: all 4 yes-marked propagations are at N=400 (yes-marked: 4/6 at N=400, 0/4 at N=50; unmarked: 0/6
      at N=400, 1/8 at N=50).

    12 traces cannot separate them.
- **Formal reading:**
  - the trace is a *draft register*: necessary for count and sum (TRUNC), but overwritten by re-derivation from the
    source whenever a verification pass runs;
  - the error survives only on the path draft → tally.
  - **Hypothesis (untested):** the optional sweep (F3) serves as error correction. The observed recoveries are
    one-row re-reads, not N-row sweeps, and all surgery traces were already mid-enumeration (§6).
- **Scope:** 12 traces. The unit of analysis is the trace (2 of 12 reproducibly propagate).

**F6: zero-reasoning majority answers discriminate only at the widest margin (otherwise a constant "yes").**
- [M] Zero reasoning, P(correct): margin 0.40 → 22/24; margins 0.03 and 0.15 → 25/48.
- The narrow-margin result is a **constant "yes"** (47/48 samples), not chance discrimination. Discrimination
  appears only at the wide margin: "no" at q = 0.10 in 6/6 (N=200) and 4/6 (N=800). The threshold claim rests on
  that one cell. Calling it ensemble perception is an interpretation.
- With reasoning, the model counts, and cost scales with N (×2.6 for majority and ×3.1 for count, from 200 to 800
  rows). With n=2 per cell and wide spreads, the "peak near q = 0.5" shape is suggestive only.
- Refuted: property-tester early stopping (§5).
- **Psychophysics analogue:** an ensemble or numerosity threshold.

**F7: in code mode, semantic accuracy depends on whether the agent terminates with an answer (OOLONG-synth,
validation split).**
- [E] Structured questions:
  - code is 6/6 at about 2.2k tokens;
  - read is 5/6 at about 26k tokens.
- [E] Hybrid questions:
  - hybrid reading is 12/12 at 2.0k tokens;
  - read is 12/12 at 9.9k tokens;
  - code is 11/12.
- [E] Semantic questions, official OOLONG metric (numeric partial credit 0.75^|err|; non-answers score 0):

  | Arm | Score | Exact match |
  | --- | --- | --- |
  | read | 8.13/12 | 7/12 |
  | hybrid | 8.99/12 | 8/12 |
  | code | 4.44/12 | 4/12 |
  | **code + forced final answer (`agent-final`)** | **9.00/12** | 9/12 |

- [E] **Plain code mode does not terminate.** 6 of its 8 misses are non-answers: the execution budget ran out, and
  the harness took the next code block as FINAL.
- [E] **Forced to answer, code mode becomes "read what you printed".**
  - It prints raw rows, capped at 3,000 characters per execution by the frozen harness, so it sees only part of the
    window. Census: all 10 answered runs printed raw rows in 2–6 of their 6 executions. 8/10 final traces use
    estimation or sampling words (keyword match, coarse).
  - It judges the printed items itself and, where needed, **extrapolates from the sample**. The exact 75 came from
    18/31 ham × 129: right by luck.
  - **Row coverage differs by window.** Distinct rows printed per run:

    | Window | Coverage per run |
    | --- | --- |
    | spam-8K | 24–84% |
    | spam-32K | 4–8% |
    | trec-8K | 94–100% |
    | trec-16K | 33% |

    - So code mode is a *sampling estimator* on the spam windows only.
    - On trec-8K it read essentially every row in chunks. One comparison answer came from a hand-typed list of 185
      labels that the model wrote in its reasoning and tallied in code (4.0% label error).
  - The label and comparison results (7/8) are weak evidence: all 4 comparison golds are "more common than" (a
    constant answer scores 4/4), and the spam majorities are 58–64%.
  - On the official metric, numeric questions score read 2.13, slice 2.99, agent-final 2.00 (/4). Reading's misses
    there are near misses (77 vs 75, 345 vs 347).
  - Cost: agent-final median 33.3k total tokens vs read 24.8k.
- **The claim that survives.** "Code mode fails on meaning" is **not** supported. What is supported (n=12, dev):
  - code mode's semantic accuracy depends on the **forced-final rule**. Without it, the agent fails mostly by not
    terminating (6/8 misses);
  - with the rule, it answers by reading printed rows. Under the 3,000-character cap that means sampling on large
    windows (spam) and chunked full reads on small ones (trec-8K);
  - **the output cap's effect is a hypothesis.** The cap was never varied (the planned cap sweep in §6). It is
    relevant to the Codex 10k-token and Claude Code 30k-character defaults.
- **Per-item model calls from code (`agent-llm`, after the import-bug fix).**
  - [E] Used on 11/12 semantic questions (one `ask` per item; median ≈ 390 sub-calls: 387 counted from the
    `sub` call records).
  - Semantic official score **5.56/12**, vs read 8.13, at **about 4× the tokens** (median 97k: 3.9× by median,
    4.6× by mean).
  - 3 of its 7 semantic misses are non-answers: the arm has no forced-final rule. On the 9 answered questions it
    scores 5.56, vs read 6.56 and agent-final 7.00 on the same ids. So the label-quality gap is about 1 point in 9;
    the rest is non-termination.
  - **Per-window label error of the printed per-item tallies** vs gold class counts (total variation):
    - spam: 0–10%. All 9 non-zero tallies over-assign spam, so this is noise around a consistent spam
      over-assignment. Its size depends on the instruction the agent wrote: the terse prompt gave 10.1%, prompts
      with a spam definition 1–2%;
    - trec: 13–20% in all 4 tallies, which is systematic. 'abbreviation' is under-assigned 2.6–6×, 'entity'
      over-assigned (+17 to +49) and 'description' over-assigned.
    - The two trec misses are LEAST_FREQ and a comparison:
      - the LEAST miss comes from abbreviation under-assignment (25 vs 64);
      - the comparison miss comes from description over-assignment (37 vs 23).
      - Entity over-assignment decides neither.
    - The earlier "error ∝ b·n" reading is withdrawn: the spam 32K error was 2 at 539 items.
  - **Interpretation (hypothesis, not shown):** isolated items lose the window's label definitions and the contrast
    between items. This hurts most where label boundaries are conventional (trec ABBR).
  - Contrast: RLM's GPT-5 gains [R]. Per-item calibration is the proposed moderator.
  - The model **uses** sub-calls when they work (11/12 semantic questions). Whether that is *over*-delegation
    depends on the answered-only comparison: it is costlier at 4× tokens and somewhat less accurate (−1 point in
    9).
- **Scope:** n = 30 questions in 4 windows; dev split.

**F8: the model's choice ignores its own prices on small tables.**
- [M] On 16–24-row tables the model chose code 23/24, and 20/24 with a price note.
- Read is equally accurate (24/24) and cheaper on 24/24 questions on a total-token basis. On output tokens, code is
  cheaper on 5/24.
- The choice arm's own regret is a median of +1,095 total tokens and +136 output tokens, with wall time 5.6 s vs
  3.0 s.
- **Connection:** TableRoute's self-routing gap [R]; the resource-rational metareasoning prediction fails.

**F10: the per-operator price list transfers to real tables.**
- [E] On DataBench real tables (dev, 43 questions, N ∈ {200, 800}), the price list fit on synthetic P3 at N=400
  predicts every cell's median R within a factor of 2 (8/8, one cell at 1.99×), and 5/8 within 1.5 (max@800 at 1.502×). Both bounds are knife-edge at n = 5–6 per cell, and the ×2 criterion was chosen post hoc, after ×1.5 failed. ρ per op: count 7.05, sum 10.43,
  max 7.34 tokens per row; lookup a constant 115.
- **Misses:**
  - max is over-predicted (×0.50–0.67);
  - lookup at N=800 is under-predicted (×1.61). Lookup R grows mildly with N (106 → 185), consistent with F1's
    sublinear form.
- [E] Sweeps on real (in-vocab) predicates: 28/32, consistent with F3b.
- **Pre-logged predictions that failed:**
  - the R/N band [3, 12] (sum sweep runs span 4.7–22.5);
  - lookup ratio < 1.5;
  - max ratio ≤ 5 (5.30).
- Accuracy is 42/43.
- The per-row cost ordering by csv tokens per row (6 tables: 8.0→8.0, 20.9→6.9, 21.0→3.6, 34.5→7.1, 35.8→7.7, 41.6→12.4) is not monotone, but the densest table is the costliest. Support for F4 here is weak.

**F9: no degradation of reading detected with N up to 2,400 rows (n = 6 per size)** (our semantic bank): 6/6, 5/6,
5/6 [M].
- n = 6 per size cannot detect a moderate decline (the counts are nominally falling). This does not support the
  S4 clause "reading degrades with N", but it does not refute it either.
- The established-benchmark test of degradation is OOLONG at longer windows (planned, test split).

## 4. Decision-theoretic formalization (what the findings imply for a harness)

- **Per-question cost of each arm**, as a function of the quantities in §2:
  - Cost_read = c₀ + ρ(w)·[m + πN] decode tokens, plus N·t(w) input tokens (cached or uncached);
  - Cost_code ≈ constant: about 1.8k total tokens, 5 s, 1–2 executions on structured questions;
  - Cost_hybrid = Cost_code(select) + Cost_read(slice).
- **Accuracy:** read and hybrid are about equal on structured and hybrid questions; code wins at large N on
  structured; code fails on semantic.
- **Optimal policy** π\* = argmin cost subject to accuracy ≥ the best arm − ε. Its prediction is:

  | Question type | Optimal arm |
  | --- | --- |
  | tiny tables (N below the break-even, about 35–45 rows for scans; §4.1) | read |
  | pop-out lookup or exists | read (cost is flat) |
  | structured scans beyond n\* | code |
  | semantic with a selectable slice | hybrid |
  | whole-window semantic aggregation | read or hybrid (on dev, hybrid scored 8.99 vs read 8.13; its cost was not clearly lower: cheaper on 4/12 paired questions). Code needs a forced-final rule; the effect of the output cap is untested. Per-item calls cost about 4× and showed systematic label confusion on trec |

- **The model's policy:**
  - it chooses code almost always (F8);
  - offered per-item calls, it uses them on almost every semantic question (11/12). That is the costliest option
    (4× read). On answered questions it is about 1 point in 9 less accurate than reading, while plain `agent` scores
    lower still because it does not terminate (F7).
  - Both are regret relative to π\*. **Regret** is the confirmatory
  outcome (§7, H5).

### 4.1 Derived offline: per-row price list and read-vs-code break-even

Added 2026-12-07. **Derived offline from the existing dev runs, not a new experiment and not pre-registered.**
Reproduced by `scripts/report_numbers.py`.

- **Price list** [M, P3 synthetic, 6 questions per cell, one run each]. Reasoning tokens per row, median R/N at
  N=400 (the 50→400 slope, which removes the fixed intercept, agrees within 0.5):

  | Operation | Tokens per row (P3) | DataBench real tables (N = 200/800 pooled) |
  | --- | --- | --- |
  | count | 7.05 | 7.3 |
  | max | 7.34 | 4.3 (sweeps only 4.9) |
  | top-3 | 7.6 | — |
  | count, two predicates | 8.35 | — |
  | sum | 10.4 | 14.1 (real numbers are longer) |
  | argmax | 13.5 | — |
  | lookup | 0.29 (51–193 tokens in total, sublinear) | 0.33 |

  On needle tables the sweep-mode cost is about 5.5–6.1 tokens per row for every operation; without a sweep it is
  about 0.1–0.3 (range 0.06–1.62).
- **Break-even** [D from M]. Code cost is flat in N (median about 1.6–1.7k total tokens, about 280 output tokens at
  both N=50 and N=400). Read cost is linear (two-point fit, pooled over the 9 scan operations). The break-even is
  **≈ 35 rows on output tokens** (read slope 8.1 per row) and **≈ 45 rows on total tokens** (34.3 per row,
  uncached). Per-operation total-basis break-evens span 37–66 rows; wide tables cross earlier than narrow ones.
  Lookups have no output-basis crossover.
- **Direct check:** reading is cheaper (total tokens) on 24/24 questions at 16–24 rows (F8), on 31/60 at 50 rows
  (about a tie), and on 0/60 at 400 rows. Accuracy on P3: code 120/120, read 117/120.
- **Caveats:** two points per line; one model; tokens counted uncached and priced equally. Code's own cost is
  mostly multi-turn input, so prompt caching moves the total-basis figure toward the output-basis one.

## 5. Refuted or withdrawn predictions (stated as such in any write-up)

1. **R scales with input tokens per row (the S1 b-term).** Refuted by F4.
2. **Majority stops early in proportion to 1/margin², independent of N** (property testing). Refuted. Cost scales
   with N, and count shows the same shape.
3. **Certifying "no match" costs N.** Refuted for pop-out targets (F3c).
4. **Reading degrades by 2,400 rows.** Not detected (F9; n = 6 per size).
5. **Max needs no reasoning.** Confounded; withdrawn.
6. **"Code mode fails silently on semantics."** Withdrawn. Most failures were non-answers. With a forced final answer, code mode matches reading on the official metric (9.00 vs 8.13/12, n=12), at higher cost.
7. **The price note changes nothing.** Retracted. On tiny tables reads moved from 1/24 to 4/24, within noise.
8. **Linear cost means serial filtering.** For pop-out targets the filter is parallel, and the linear part is an
   optional sweep.
9. **"Offered sub-calls go unused."** Withdrawn. It was a harness import bug. With working calls, the model
   uses them on 11/12 semantic questions. Whether that counts as over-delegation is unsettled (F7).
10. **"Certifying no costs N" is refuted.** Too strong. It holds for non-salient targets (F3c).

## 6. Open questions the dev data cannot settle


- **F5 × F3, the sweep as error correction.** Does the verification sweep's recovery rate justify its linear cost?
  The test is to corrupt traces that have no sweep and compare them with traces that have one. This needs
  per-trace sweep labels and more traces than 12.
- **F7 output-cap sweep.** Code + forced final at output caps of 3k, 10k and 30k characters on OOLONG. The test is
  whether semantic accuracy tracks the fraction of the window that code can print. This is the direct test of the
  F7 mechanism, and it needs a harness parameter, not a prompt change.
- **Second model:** out of scope. Only the functional forms are claimed to transfer.

## 7. Confirmatory test (proposed, not run)

A confirmatory test is specified in **`PREREGISTRATION_v3.md`**, but it was **neither frozen nor run**. It covers
studies A–F and H1–H8, with repeats, the table as the unit, positive controls and kill criteria.

The tooling for it exists and was checked offline:
- `runs/confirm.sh`;
- `analysis_h3a.py`, checked by simulation: 0/10 false positives, 10/10 power;
- `analysis_tests.py`, validated on dev analogues;
- `scripts/smoke_check.py`, `ids.py`, `merge_sets.py` and `fetch_oolong_test.py`.

It is kept for a possible future study. No test-split data was generated or downloaded. Earlier drafts of this
section, with H1 < 0.2 and H6 "read − code", are superseded and were removed to avoid contradiction.

## 8. Verification log

- **Independent re-analysis** of all queue6 numbers from the raw jsonl: a separate agent that did not see these
  write-ups until after computing (`research/VERIFY_queue6.md`; scripts in `research/verify_queue6_scripts/`).
  - It reproduced every number exactly.
  - It found the `llm()` import bug.
  - It corrected these interpretations: zero-reasoning majority yes-bias, needle-ids scope, the sweep-accuracy
    claim, bimodal ranges, recall vs scan by N, the missing TRUNC f=1 control, MAJ shape, FORMAT scope, and choice
    regret.
  - All corrections are applied above and logged in `LAB_NOTEBOOK.md` (~13:35 entry).
- **Second independent re-analysis** of queue7–9 and the official-metric scorer: a separate agent, blind to these
  write-ups until after computing (`research/VERIFY_queue7-9.md`; scripts in `research/verify_queue7-9_scripts/`).
  - The metric implementation and most numbers reproduce exactly.
  - Corrected: REALDEV within ×1.5 is 5/8 (not 6/8), and accuracy 42/43; F5 has two competing explanations; the
    absent-target split; the ZEROIV ids secondary score; spam bias direction; trec mechanism; agent-final coverage
    and base rates; §4/§5 wording; the "empty gap" wording.
  - All applied here, in `PREREGISTRATION_v3.md` and in `LAB_NOTEBOOK.md`.
- Generator changes (`--invocab`) leave the existing `dev-needle`, `-k0` and `-k1` sets byte-identical (checked
  with `diff -r`).
- The `agent-final` arm leaves the frozen-prompt check passing (`scripts/check_prompts.py`: ALL CHECKS PASS).
- **Third offline audit (2026-12-07, pre-publication)** of every number here from the raw `runs/` files, with no
  model calls. Almost every number reproduced. Fixed as a result: F1 (sublinear, not constant; range 51–193), F3a
  error split at the declared threshold (1/7 vs 0/29), F4 width (6.6–7.0 vs 9.0–9.7) and format wording, the
  "several runs" between the modes, the sub-call count (≈ 390), F9 wording, the surgery unit, the REALDEV
  knife-edge note, and the §4 "hybrid was cheaper" claim (dropped: hybrid is cheaper on only 4/12 paired
  questions). Added: the F3b threshold sweep and threshold-free test, and §4.1. All of it is reproduced by
  `scripts/report_numbers.py`; logged in `LAB_NOTEBOOK.md`.
