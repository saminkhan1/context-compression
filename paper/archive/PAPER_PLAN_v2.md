# Paper plan v2: "Thinking Through Data"

Supersedes `PAPER_PLAN.md` (v1, kept for the record). Written 2026-12-07, after two independent adversarial
reviews (Fable, Opus) and re-computation of their key numbers from the raw pilot files. Labels: **measured**
(from a named file), **inferred**, **guess**.

## 0. Why the thesis changed

v1's spine was a token "cost law" plus a router. Three checks on the pilot data, recomputed here
(`pilots/out-small-9001`, `pilots/scaling.jsonl`), knock that spine out:

| v1 claim | What the data say (measured) | Consequence |
| --- | --- | --- |
| A law in total tokens decides read vs query | File tokens alone predict total reading tokens within a median **6.7%** (small) and **2.3%** (large). Reasoning is about **11–12%** of reading tokens | A total-token law is close to trivial. Reasoning matters for latency, accuracy and the window, not the token bill |
| A router beats baselines | On small-9001 the per-question oracle costs **0.866x** of always-query and the best length threshold **0.869x**, both 235/239 correct | No headroom. The router becomes a paragraph |
| `r × rows scanned` is separable from file size | Every probe question scans every row, so rows scanned = file rows | Not identified. The generator must decouple them |
| The preview mechanism is a cross-model contribution | Inkling answered without code **0/140** times in both arms. The preview costs **+21%** tokens (4,397 vs 3,635; v1 said 16%) | It becomes an observational Haiku finding plus an Inkling null |

Further corrections to v1:
- Tokens per row are **5.6–9.7** by medians, not 6.4–9.7.
- "3,276 vs 1,495 on identical prompts" compares two models and two tokenizers. Use REPORT §2's same-model
  **4,706 vs 810** tokens instead.
- "Ask the Kate et al. authors" is dropped: no outside contact, and their data has no license.

## 1. The thesis

**When a reasoning model reads structured data, it executes an implicit serial program in its reasoning
trace.** That program has a price list. Because Inkling exposes every reasoning token, each item on it can be
measured directly:
- **ρ:** reasoning tokens per row touched, per operator;
- **ε:** a per-row error hazard;
- **a decode-time rate**;
- **a window ceiling.**

Together these predict reading's accuracy, latency and feasibility on held-out sizes and on real tables. The
traces explain *why* reading fails. They also mark where an interpreter should take over: code removes
computational load, but not semantic load.

**Why practitioners care.** The pilot supports a one-line price list, to be confirmed: "about 7 reasoning
tokens and about 0.2 s per row the question touches, about 0 for a keyed lookup" (measured on 20 probe calls).
It also shows that today's benchmarks (TOON, DataBench) are almost purely computational. That is why "always
query" wins on them. It is a property of the benchmarks, not of the decision.

**Why researchers care.** Tomlinson et al. ("BAPO-CoT", ICML 2026) bound reasoning tokens for majority-style
tasks on synthetic inputs. This paper measures the same quantity for real relational operators, with
readable traces and an interpreter as the alternative. No "first" claims, because several prior-work checks
are abstract-only.

## 2. Contributions, in order of weight

1. **C1. The price list of in-context computation** (core).
   - Fit ρ(op, format, effort), ε(op), the latency rate and the window ceiling on a generator that varies rows,
     rows touched, row width, selectivity and predicate count independently.
   - Prediction is out of sample: fit on tables of at most 1,600 rows, then predict 2,400 and 3,200 rows and
     row-subsampled real DataBench tables.
2. **C2. Trace anatomy.**
   - Align reasoning traces to table rows to measure coverage: the fraction of qualifying rows the trace
     actually enumerates.
   - Classify strategy (enumerate, tally, chunk, shortcut) and locate the first error.
   - Build a failure taxonomy: skipped rows, tally slips, misreads, truncation.
   - This is the part that needs visible reasoning, so it is what justifies using one open model.
3. **C3. Compute vs comprehend** (headline-practical; gated by a pilot, §5 P2).
   - A phase diagram over computational load × semantic load.
   - Arms: read, code agent, and a hybrid in which code filters and the model reads only the slice.
   - Harness overhead c is a manipulated factor: lean API vs +3,896 tokens per turn.
   - Scored by decision regret, not token error.
   - **Fallback if the gate fails:** session amortization, i.e. the number of questions k* that makes
     reading the file once worth it.
4. **C4. Cross-model observations and measurement traps** (section or appendix).
   - The Haiku preview compliance effect: 109 no-code answers, against 0 for Inkling.
   - The traps, each with a measured size and a regenerating script.

**Dropped:** the selector and ctab; "law" as a word; the router as a contribution; per-request budget caps
(§4).

## 3. Evidence in hand

- **Frozen Haiku study.** Re-analysed with `stats2.py`, which reproduces all 17 strict-accuracy lines of
  `FINAL_STATS.txt` and REVIEW §1.2–1.3. Check: `check_stats2.py`.
- **Inkling pilots** (exploratory) in `pilots/`. Numbers as in v1 §4, with the corrections above.
- **Inputs pinned.** Seeds 777 and 9001–9003 regenerate from toon@22caca3 plus `inputs/toon-seed.patch`,
  matching every frozen id and gold answer. All 240 DataBench parquet files match HF revision `e75d53a`. Check:
  `scripts/pin_inputs.py`, which writes `inputs.lock`.
- **Harness.** `harness2.py` sends byte-identical prompts to the pilots and the frozen harness (check:
  `scripts/check_prompts.py`). It logs full reasoning traces to `traces/*.jsonl.gz`, and a truncated call
  yields no answer.

## 4. Facts about the instrument that shape the design (measured 2026-12-07)

- **Reasoning cannot be turned off.**
  - The chat template maps effort to a continuous "Thinking effort level" in [0, 0.99]: none 0.0, minimal 0.1,
    low 0.2, medium 0.7, high 0.9, xhigh 0.99.
  - Effort 0.0 still produced 306 reasoning tokens on a trivial question.
  - Per-request `thinking_token_budget`, `thinking.budget_tokens` (Messages API) and
    `chat_template_kwargs` are all ignored. A budget exists only as a server-wide restart flag
    (`--thinking-token-budget`).
  - So budget-cap arms are out of the confirmatory design. They are optional at the end, under a server
    restart.
- **Efforts used:** minimal (0.1) is the main level, for continuity with the pilots and U1. High (0.9) runs on a
  subset.
- **Token accounting.** `completion_tokens` includes reasoning tokens: 47 = 39 reasoning plus answer, measured.
  The prefix cache reports `cached_tokens`.
- **Server limits.** Splash 1.7.2 has `--request-timeout 30m` and `--max-context 128K`. Reading arms run at 2
  fixed workers. A timeout is logged as an error and treated as censored.
- **Sampling** uses the server's family default; the model's generation config sets temperature 1.0. Runs do not
  repeat, so repeats estimate noise.
- **Tokens are exact.** The model's own `tokenizer.json` is local, so table sizes are set in exact Inkling tokens.

## 5. Work plan

U0 (base) is done: stats module, pinned inputs, two-source harness, trace logging. Units run in order, each
behind a check.

### U1. Noise floor (dev seed 777; running)
- Agent and TOON reading, 3 repeats, on small-777 (all items) and large-777 (agent on all items, reading on 16).
- **Check:** per-item flip rates and the repeat spread of log reasoning tokens. These set the number of
  repeats and the error bounds in the pre-registration.

### U2-pilots. Decide what gets pre-registered (dev tables only; about 6 machine-hours)
- **P1, ε pilot.** 30 scan questions at 1,600–3,200 rows on dev-seed generator tables. If errors stay near 0 up
  to the window, ε is not pre-registered and C1 becomes cost, latency and ceiling only.
- **P2, semantic gate.** Can we plant semantic gold that code cannot recover with regex and that does not need
  Inkling to label it? Candidates:
  - free-text fields whose category is fixed by construction from templated paraphrase families held out from
    keyword lists;
  - world-knowledge joins, e.g. a country's continent, with gold from a fixed table the model never sees.
  - If a regex baseline recovers more than 80%, the gate fails and C3 falls back to amortization.
- **P3, generator dry run** at ≤400 rows. Checks: every cell fits the window, gold is unique, and no ties.
- **P4, trace alignment dry run.** Can row mentions in traces be matched to row ids automatically? Target: at
  least 90% precision on 30 hand-checked traces.

### Pre-registration gate (human step)
- `PREREGISTRATION_v2.md` is drafted from U1 and P1–P4. **The user posts it to OSF** (or approves a signed
  commit and tag as the timestamp) **before any confirmatory run.**

### U2. Price-list grid (confirmatory; about 45 machine-hours, inferred)
- **Generator.** See `gen.py`.
  - Rows N ∈ {50, 100, 200, 400, 800, 1600} fit the model; 2,400 and 3,200 are held out.
  - Width: narrow (6 columns, about 16 tokens per row) or wide (10 columns, about 32 tokens per row; N ≤ 2,400 to fit
    the window).
  - Rows touched: the whole table, or a contiguous id range of N/4.
  - Selectivity: about 10% or about 40%.
  - Operators: lookup, count, two-predicate count, sum, max, top-3, group-argmax.
  - 6 independently seeded tables per (N, width) cell, about 90 tables; the table is the cluster. Pooled fits have
    90 clusters, while per-cell contrasts have 6–12 and are descriptive (coverage simulation in `LAB_NOTEBOOK.md`).
- **Main arm.** CSV reading at minimal effort, 1 repeat.
- **Subsets.**
  - High effort: 2 tables per cell, N ≤ 1,600.
  - JSON-compact and TOON: 2 tables per cell, N ≤ 1,600.
  - 3 repeats: 2 tables per cell, N ≤ 800.
  - Agent with preview, on every item.
- **Compute.** About 0.21 s of decode per row touched, 1.5x throughput at 2 workers, summed over the grid (inferred
  from the pilot).

### U3. Out-of-sample prediction on real tables (about 15 machine-hours)
- 20 DataBench tables, 10 of them dev, row-subsampled to {200, 800, 1,600}.
- Templated count / sum / max / lookup questions on real columns, with gold computed by code.
- CSV reading at minimal effort, plus the agent.
- The DataBench tables touched in the pilot are listed as exploratory exposure.

### U4. C3, phase diagram (about 25 machine-hours; gate P2 passed 2026-12-07)
- Table size N ∈ {200, 800, 2,400} × slice (1 row, about 25 rows, the whole table) × semantic level {S0, S1, S2} ×
  {read-csv, agent, slice-read}, 2 repeats.
- The hybrid is `slice-read`: code selects the slice using structured columns only, then the model reads the slice.
  `agent-llm` (code may call `ask()`) is exploratory: in the dev smoke it never called `ask()`.
- c ∈ {lean, +3,896 tokens per turn} is applied analytically.
- At least 24 tables in the primary contrast cell (S2, about 25-row slice, N = 2,400).

### U5. C2, trace anatomy (offline, on the U2/U3 traces)

### U6. C4, traps and cross-model observations (offline, partly done in `check_stats2.py`)

### U7. Write and release
- **Figures:**
  - reasoning tokens vs rows touched per operator, with the held-out points;
  - accuracy vs rows with the ε fit;
  - a trace-coverage panel;
  - the phase diagram.
- **Release check:** a fresh clone regenerates every number without model calls.

**Total:** about 100–120 machine-hours, roughly 5 days of local compute (inferred). Hard stop at 300 h.

## 6. Hypotheses (draft; final numbers after U1 and the pilots)

All accuracy tests are cluster-level (table), one-sided where directional. The Holm family is H1–H4.

- **H1 (ρ).** For scan operators, the log-log slope of reasoning tokens on rows touched, at fixed file size, lies
  in [0.8, 1.2]. For keyed lookup it is below 0.2. Fit with table random effects. Calls capped by max_tokens
  are treated as censored (Tobit).
- **H2 (out-of-sample).** A model fit on N ≤ 1,600 predicts the median reasoning tokens of held-out cells
  (2,400 and 3,200 rows, and row-subsampled real tables) within a factor of 1.5 for at least 80% of cells.
- **H3 (ε)**, only if P1 shows errors. A per-row hazard model fit on N ≤ 1,600 has a lower held-out Brier score
  than a constant-per-operator baseline, by a margin set after U1.
- **H4 (C3)**, only if P2 passes. In the mixed quadrant the hybrid beats both pure arms by at least 10 pp, at no
  more than half of reading's tokens.
- **Replications (confirmatory, not headline):**
  - agent tokens do not grow with file size (TOST equivalence, bound set in advance);
  - the preview reduces turns.

## 7. Kill criteria

| If | Then |
| --- | --- |
| Within-cell spread above 3x after covariates | There is no price list; publish a measurement study |
| ε is about 0 up to the window (P1) | C1 covers cost, latency and ceiling only; drop H3 |
| Trace-to-row alignment precision below 90%, or coverage unmeasurable | Drop C2's mechanism claims; keep strategy counts |
| P2 gate fails | C3 becomes session amortization |
| H2 fails | Report miss rates; the paper becomes descriptive (TMLR) |

## 8. Venue

COLM 2027 (deadline projected late March, unverified) is the target, with NeurIPS 2027 second and TMLR as the
fallback. A workshop version of C4 can go out now.

## 9. What stays unproven

- Whether ρ and ε transfer to frontier models. They cannot be tested under the lab restriction; Haiku
  supports only the file-token and agent-constant terms.
- Whether effort 0.0 is a fair stand-in for models that do not reason by default.
- Production-harness value.
