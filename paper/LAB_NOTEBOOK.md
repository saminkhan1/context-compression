# Lab notebook: "Thinking Through Data"

This notebook is append-only. It records every decision, gate result and exploratory number, with its date and
the script that produced it. Nothing here is confirmatory. The pre-registration (`PREREGISTRATION_v2.md`) cites
this file for the exploratory exposure.

## 2026-12-07

### U0 base (done)

**Durable home.** Everything moved from the session scratchpad into `paper/` on the `paper/read-reason-run`
branch.
- Downloads go in `paper/data/` and are gitignored. They are pinned in `inputs.lock`.
- The environment is `paper/.venv`, locked in `requirements.lock`.

**`stats2.py`** (check: `check_stats2.py`, ALL PASS):
- Legacy options reproduce all 17 strict-accuracy comparison lines of `bench/results2/FINAL_STATS.txt` as text.
- It reproduces REVIEW §1.2. Clusterings:
  - legacy (48 clusters): +1.1 [+0.2, +2.1];
  - dedup (40): +1.2 [+0.1, +2.4];
  - dataset-type (8): +1.1 [−0.1, +2.4].
- It reproduces §1.3: H1 exact p is 0.03125 two-sided and 0.015625 one-sided, and Holm rejects H1 only
  one-sided.
- `load` keys harness2 records on (id, repeat). A successful record beats an errored retry.

**Inputs** (check: `scripts/pin_inputs.py`, ALL PASS):
- `scripts/export_sets.sh` regenerates seeds 777, 9001, 9002 and 9003 from toon@22caca3 plus
  `inputs/toon-seed.patch`.
- All 7 frozen sets match every used id and gold answer.
- All 240 DataBench parquet files match the LFS sha256 at HF `cardiffnlp/databench@e75d53a`.

**`harness2.py`** (check: `scripts/check_prompts.py`, ALL PASS):
- Byte-identical prompts to the pilots and the frozen builders: TOON read, agent and agent-nopreview, and
  DataBench agent, agent-nopreview and agent-forced, 20 or more questions each.
- Logs full reasoning text to `traces/*.jsonl.gz`.
- A truncated call (`finish_reason == "length"`) yields `actual = None` and is never regex-graded.
- New arms: `agent-tool` (native function calling; smoke 4/4), `agent-llm`, and `slice-read` (C3 hybrid).

**`grade2.py`** grades each source with its own comparator:
- TOON sources with `bench/grade.ts`, unmodified;
- DataBench with `harness_db.grade`, unmodified;
- generator sources with `gen.grade`.

### Instrument facts (measured)

**Token accounting.** `completion_tokens` includes reasoning: 47 = 39 reasoning plus the answer.

**Reasoning cannot be turned off.**
- The chat template maps effort to a continuous "Thinking effort level" in [0, 0.99]: none 0, minimal 0.1,
  low 0.2, medium 0.7, high 0.9, xhigh 0.99.
- `reasoning_effort: "none"` still gave 306 reasoning tokens on a trivial question.
- These are all ignored:
  - per-request `thinking_token_budget`, both top-level and in `chat_template_kwargs`;
  - `reasoning.effort`;
  - Messages API `thinking.budget_tokens` and `thinking: disabled`.
- Splash only offers server-wide `--thinking-token-budget` and `--reasoning-effort` restart flags.
- **Decision:** budget-cap arms leave the confirmatory design.

**Server configuration.**
- Splash 1.7.2: `--max-context 128K`, `--request-timeout 30m`, `--persistent-cache`, `--max-memory 32G`.
- Sampling uses the family default (`generation_config.json`: temperature 1.0).
- The model's own `tokenizer.json` is local, so token counts are exact.

### Adversarial reviews (Fable, Opus; independent)

The reviews converge on these points:
- the router has no headroom;
- the law is not identified (rows scanned = file rows);
- total-token prediction is trivial;
- the preview decomposition cannot run on Inkling;
- U2 is under-budgeted;
- 6,400 rows does not fit the window;
- visible reasoning is claimed but unused.

Recomputed here (the `pilots/` raw files):

| Check | Measured |
| --- | --- |
| Oracle vs best length threshold, small-9001 | 0.866x vs 0.869x of always-query, both 235/239 |
| File-tokens-only error on reading tokens | median 6.7% (small), 2.3% (large) |
| Reasoning share of reading tokens | 10.7% / 12.2% |
| Preview token cost on DataBench | +20.9% (v1 said 16%) |
| Reasoning per row (medians) | 9.7 (50 rows), 5.6 (200), 7.5 (800), 6.4 (3,200) |

The thesis was rewritten as `PAPER_PLAN_v2.md`.

### Generators

**`gen.py`** (C1, price list).
- Families: employees, orders, events.
- Width: narrow is 6 columns (about 16 Inkling tokens per CSV row); wide is 10 columns (about 32 tokens per row).
- Each table has 10 questions, varying operator, selectivity (about 5%, 17% or 40%), rows touched (all, or a
  contiguous quarter) and predicates (1 or 2).
- Ties are rejected by construction.
- **Window limits** (measured on a dry build):
  - narrow CSV at 3,200 rows is about 51–57k tokens and fits with a 32k completion cap;
  - wide CSV at 3,200 rows is 102–108k tokens and does not fit, so wide stops at 2,400;
  - JSON-compact is about 3x CSV, so it runs only up to 1,600 narrow and 800 wide.

**`semgen.py` + `semantic_bank.py`** (C3, compute vs comprehend).
- Orders tables of N = 400 rows with a free-text note, about 9.1k CSV tokens.
- Semantic levels:
  - S0: a structured `issue` column;
  - S1: a literal keyword in the note;
  - S2: a keyword-free paraphrase (family A for dev, family B held out for test).
- Compute levels: slice sizes of 1, about 25, about 125 and 400 rows.

### P2 semantic gate: PASS

**Offline** (`scripts/gate_p2_offline.py`), testing lexical code trained on family A against family B:

| Method | Accuracy |
| --- | --- |
| Naive Bayes on unigrams and bigrams | 0.60 |
| Keyword lists | 0.48 |
| S1 literal rule | 1.00 |

Chance is 0.20, and the gate threshold is 0.80 or less.

**Online** (`scripts/gate_p2_online.py`): Inkling classifies single family-B notes **60/60**.

**Dev smoke** (`runs/sem-smoke`, S2, one table, one run each):

| Arm | K1 (1 row) | K2 (21 rows) | K3 (121 rows) | K4 (400 rows) | Tokens/Q |
| --- | --- | --- | --- | --- | --- |
| read-csv | ✓ | ✓ | ✓ | ✓ | 11–18k |
| agent (code only) | ✓ | ✓ | ✗ (14 vs 20) | ✗ (30 vs 57) | 2–7k |
| agent-llm | ✓ | ✓ | ✓ | ✗ (exec limit) | 1–12k |
| slice-read | ✓ | ✓ | ✗ (19 vs 20) | ✓ | 2–11k |

- `agent-llm` never called `ask()`. It printed notes and read them from the execution output, which is an
  implicit hybrid limited by the 3,000-character truncation and the 6-execution cap.
- **Decision:** `slice-read` (stage 1: code prints the slice, filtering only on structured columns; stage 2: the
  model reads the slice) is the confirmatory hybrid. `agent-llm` stays exploratory.

### CI coverage (`scripts/sim_coverage.py`)

Simulated: a heterogeneous paired binary design with cluster sizes 10–60.

| Clusters | Wild-cluster coverage | Pairs bootstrap coverage |
| --- | --- | --- |
| 6 | 0.873 | 0.885 |
| 8 | 0.912 | 0.915 |
| 12 | 0.925 | 0.943 |
| 24 | 0.943 | 0.948 |
| 48 | 0.955 | 0.948 |

**Decision:**
- Primary contrasts need **24 or more clusters**.
- With fewer than 24 clusters, report exact sign-flip p only, with descriptive CIs.
- The wild-cluster CI is not pre-registered as primary.

### Trace alignment (P4, in progress)
- `trace_align.py`: a line (or a ", <digit>"-separated segment) mentions row i if it starts with i and contains, as
  a whole word, another field value of row i (categorical, numeric, the boolean flag, or a name token).
- First look at P3 traces (50 rows): count, count-hi, count-range and sum-range traces **enumerate every touched
  row** one per line (coverage 1.0). count2, max and top3 traces are **selective**: they list only qualifying rows
  (coverage 0.16–0.42) yet recall all of them (1.0). So part of the scan is not visible in the trace. That is a C2
  finding to measure, not an aligner bug.

### Study 3 generator (`realgen.py`)
- Dev build: 6 of the 10 dev tables are eligible (002, 019, 048, 049, 061, 068), giving 15 table-size cells and
  118 questions.
- Fixed: count and count-hi could duplicate on two-level columns. The low-selectivity predicate now uses the
  categorical with more levels, and the ~40% predicate a distinct value.
- Test eligibility was computed once, to confirm the rule yields 10 tables. Only the table names were inspected:
  001, 006, 008, 016, 020, 022, 032, 059, 060, 079, 30 table-size cells. The build was deleted, and no test
  questions were looked at or run.

### Pre-registration draft
- `PREREGISTRATION_v2.md` (draft) and `scripts/freeze.sh` (writes `prereg.lock`).
- U1 trimmed: small-777 TOON reading is limited to a stratified 80-question subset (10 per dataset; 40 were already
  done) × 3 repeats, so P1/P3 are not blocked. agent-nopreview was dropped from U1.

### U1 noise floor, small-777 (`scripts/noise_floor.py`)

| Arm | Items × repeats | Accuracy per repeat | Items with a correctness flip | Within-item SD of log reasoning (median, p90) |
| --- | --- | --- | --- | --- |
| agent | 239 × 3 | 98.3 / 97.9 / 98.3% | 1 (0.4%) | 0.23 (×1.26), 0.50 |
| read-toon (stratified 80) | 80 × 3 | 100 / 100 / 100% | 0 | 0.13 (×1.14), 0.35 |

- Repeat noise in reasoning tokens (×1.14 median for reading) is well inside the ×1.5 prediction bound of H2. One
  repeat for the main grid is enough; 3 repeats on a subset estimate noise in the large-table regime, where the
  pilot suggests more spread.
- No truncations at small sizes.

### Direction reset requested by the user (2026-12-07): explore, do not lock choices
- The research scan is in `RESEARCH_SCAN.md`, with a second wave running: late-2026 developments, theory
  foundations, and semantic operators / systems / cognition.
- `PAPER_PLAN_v2.md` and the `PREREGISTRATION_v2.md` draft are **working hypotheses only**. The dev pilots
  (P1/P3/P5/P6) are cheap probes that discriminate among options.

### New probes built
- **Needle variant** (`gen.py needle`): exactly k=5 planted rows with a unique marker value, N ∈ {50, 200, 800,
  3,200}. This separates parallel filtering (flat in N) from serial scanning (linear in N). Queued as P6 after P5.
- **Choice arms** (`harness2.py` `choice`, `choice-price`): the model gets the preview plus two native tools,
  `read_file` (whole file into context) and `run_python`, and picks.

### Choice smoke (4 dev questions × 2 arms)
- Inkling picked **code in 8 of 8**, including a keyed lookup at 400 rows and a 50-row sum (about 800 file
  tokens).
- Telling it its own cost profile (`choice-price`) changed nothing.
- In tokens, code was cheaper or close in these cases, so this is not yet evidence of a bad choice. Small tables
  and semantic questions are needed to test whether the choice tracks cost.

### Trace surgery is possible (raw completions)
- `/v1/messages` rejects an assistant prefill (400). Chat `reasoning_content` prefill was ambiguous.
- **`/v1/completions` with a raw prompt works**:
  `<|message_system|><|content_text|>Thinking effort level: 0.1<|end_message|><|message_user|><|content_text|>Q<|end_message|><|message_model|><|content_thinking|>` + partial reasoning.
  The model continues the given trace.
- Probe ("a" count in "banana bandana"):
  - clean partial → "6";
  - corrupted partial (bandana → 5) → first propagates the error ("8"), then notices and corrects it to 6.
- This enables two experiments ruled out earlier:
  1. **Causal faithfulness:** corrupt one enumerated row or a running tally, and measure whether the final answer
     shifts by the corrupted delta (the trace carries the computation) or recovers (verification, or computation
     elsewhere).
  2. **Forced early answering / budget curves:** truncate the trace after B tokens, then close thinking with
     `<|end_message|><|message_model|><|content_text|>` to force an answer, giving P(correct | B).
- Caveat: the raw prompt must reproduce the chat template exactly (system prompt, effort message). Verify this by
  comparing chat vs raw outputs on identical prompts before use.

### Public agent trajectories exist (for an offline audit of real agent context)
- On HF: nebius/SWE-agent-trajectories, nebius/SWE-rebench-openhands-trajectories, SWE-bench/SWE-smith-trajectories,
  among others. Licenses not yet checked.

## 2026-12-07: research wave 2 (theory, semantic operators) saved; wave 3 plus math/physics launched

- Saved agent outputs: `research/wave2_theory.md` and `research/wave2_semops.md`. Their sources are unverified unless marked "read".
- **Theory takeaways (not yet verified):**
  - BAPO classifies lookup as Index-easy, i.e. O(1).
  - Count reduces to Majority, giving Ω(n) and O(n log n). So tokens per row versus log n is a direct empirical test of whether that bound is tight.
  - Filter, max and conjunction are unclassified, which makes them candidate theorems.
  - Zhao (arXiv 2611.32415): hazard shape is identifiable only from step-level outcomes, and visible traces provide them.
- **Semantic-operators takeaway:** no DB system costs in-context reading as an operator, uses code as an implementation of a semantic operator, or models reasoning tokens. ML tool-use work counts tool calls as the cost. In our setting the expensive side is reasoning, so the failure to test for is *under*-use of code.
- **Interim P3 (100/120 runs):**
  - Lookup is flat at 59–96 reasoning tokens.
  - count, sum and max cost about 7–10 tokens per touched row.
  - Range operators cost 13–23 tokens per *touched* row. Touched is smaller than rows scanned, so the denominator choice matters.
  - An ad hoc numeric-only accuracy script reported argmax and top3 at 0%. That was an artifact of the script: the answers match. Use `grade2.py`.
- The user asked for a stronger focus on pure math, applied math and physics, so two more agents were launched: pure math/TCS (noisy decision trees, certificates, streaming, circuits) and applied math/physics (random-walk errors, finite-size scaling, Buckingham π, thermodynamic speed limits, scaling laws).

## 2026-12-07: late-2026 scan and systems/economics transfer saved

- Saved `research/wave2_late2026.md` and `research/wave3_systems_econ.md`.
- **New near-competitors (must cite and differentiate):**
  - **Net-Reason** (2611.39927): per-category tokens for reading vs Python agents, but only on ~14-row tables, open models ≤32B, and no hybrid arm.
  - **TableRouter** (2611.32006): rule-based routing between statistics and rows, with small non-thinking models, FLOP estimates and no LLM-written code.
  - **TallyMem** (2610.19474): in-context counting falls from 100% to 80% as events grow from 14 to 53; executed aggregation gains +13.8 EM; reports accuracy only.
  - **The Value of Thinking** (2611.16961): routes between thinking and not thinking by price.
- **Remaining white space:**
  - scaling in N with thinking-model reasoning-token slopes;
  - LLM-written code as one arm;
  - a hybrid arm;
  - prices that separate cached input, uncached input and output;
  - trace-level mechanism.
- **Cost accounting:** Context Has a Price (2611.22238) refutes "token savings = cost savings" under caching. Our accounting must price cached input, uncached input and output separately, and count extra steps.
- **Systems/economics transfer (agent's construction, to be checked):**
  - expected-value-of-computation choice among read, code and hybrid;
  - the predicate rank rule as the formal reason for the hybrid;
  - ski rental for k reuses;
  - a cost-only break-even near 214 rows on our figures, before any error term;
  - prediction: caching barely moves n*, because the per-row cost is reasoning output, which caching does not discount.
- **Repo-side note, not paper:** in Claude Code's Code Mode (v2.1.323), PreToolUse hooks receive commands built by code. Worth checking against `hook.py`'s Bash-rewrite no-op rules later.

## 2026-12-07: applied math/physics transfer saved (`research/wave3_appliedmath_physics.md`)

- **Signed-error model for count (agent derivation).**
  - False alarms on non-matching rows occur at rate p₊ and misses on matches at rate p₋. The signed error is then approximately Skellam.
  - Exact-match accuracy A = e^{−(μ₊+μ₋)} I₀(2√(μ₊μ₋)), with μ₊ = p₊(N−k) and μ₋ = p₋k.
  - **Independently checked here against exact binomial convolution:** (800, 40, .003, .02) gives 0.1772 exact vs 0.1767 Skellam; (3200, 40, .001, .05) gives 0.1622 vs 0.1604; (200, 5, .005, .005) gives 0.3760 vs 0.3769.
  - Unbiased slips decay as a power law, A ~ (2πλ)^−½. Biased slips and pure omissions decay exponentially.
  - The mean and variance slopes in N and k identify p₊ and p₋. That turns A(N, k) into a zero-parameter prediction, a strong falsifiable test that needs only P1/P3/needle data.
- **Sharpness statistic R = N₁₀/N₉₀:** 21.9 for an exponential and about 149 for an unbiased walk.
  - Data collapse alone does not show a phase transition, since a constant hazard collapses perfectly.
  - A true transition needs a separate size variable that sharpens the curve, for example the semantic fraction s or k/N, with L = N.
- **Dimensionless groups:**
  - Π₁ = ρn/C₀
  - Π₂ = εn
  - Π₃ = k/N
  - Π₄ = F/C₀
  - plus q, s and the price ratio.
  - The reasoning-only break-even is Π₁ = 1, giving n* ≈ 155–268 rows on our figures. With errors and verifiable retries the condition becomes Π₁e^{Π₂} = 1.
- **Hazard shape:** chunked counting helps only if the Weibull hazard shape β > 1. The row where the trace first diverges, analysed with Kaplan–Meier, estimates β directly from step-level outcomes.
- **Truncation collapse:** forced-answer accuracy vs B/(ρN). If the model reports a partial running count when cut off, the mean error should be −k(1 − B/ρN).
- **Candidate universal law:** A(N, B) = 𝒜(εN)·Φ(B/ρN), with model, width and operator entering only through ρ and ε. Falsifiers: the collapse fails across widths or operators, R drifts, or boundaries cross in the Π plane.
- **Thermodynamics:** analogy only. The trace is Bennett's history tape, not Landauer erasure. No paper links reasoning tokens to Landauer.

## 2026-12-07: psychophysics transfer saved (`research/wave3_psychophysics.md`)

- **Prior work to cite and differentiate:** Wick (arXiv 2606.25066) uses reasoning tokens as a reaction-time analog in visual search with VLMs.
  - Feature-search slopes are ≤0.5 tokens/item.
  - Conjunction target-present slopes: 2.76 tokens/item (Sonnet 4.6) and 4.98 (GPT-5.5).
  - It did not analyse trace content, scan order or stopping point.
- **Not found in the literature:** SFT (survivor interaction contrast, capacity coefficient) applied to LLMs, search paradigms on text tables, or target-position manipulations. Each is a gap we could fill.
- **Design consequence for P6.** A count needle forces exhaustive processing, so it can separate flat from linear cost but cannot show self-termination. Candidate add-ons for the design, not run yet:
  1. present/absent existence queries ("any row with X?", 0 or 1 match) × N;
  2. target position (one target moved from row 1 to row N at fixed N): serial scan predicts tokens linear in position;
  3. guided-subset decomposition for count2: vary A-only, B-only and true matches independently, then fit tokens on N plus each of them;
  4. enumeration break (k = 1…12 at fixed N);
  5. SAT via truncation (asymptote, rate, intercept vs N).
- **Pitfalls to adopt in the pre-registration:**
  - A linear slope ≠ serial processing, because limited-capacity parallel models mimic it.
  - The 2:1 absent/present ratio is not diagnostic.
  - Tokens measure narration, so segment search tokens from justification tokens.
  - N is confounded with context length and position, so pad and randomise.
  - Effort settings act as ceilings, not dials; use hard truncation.

## 2026-12-07: key claims verified against primary sources (`research/VERIFIED_CLAIMS.md`)

- Of 10 claims, 4 hold as written. The rest needed corrections, version pins or narrower scope. `RESEARCH_SCAN.md` and `FIRST_PRINCIPLES.md` §1 are corrected.
- **Corrections that change our framing:**
  - BAPO-CoT's flat token use for Max/Equality is a single GPT-5.2 plot in v2, Fig. 5; the wording is "plateaus". Max is easy only under score-BAPO.
  - BAPO-CoT gives plots only, with no per-n tables and no fitted slopes. Our per-element constants remain novel.
  - TableRoute's capability-aware routing beats length-only routing by only +0.8/+1.1 points.
  - Kate's "15/15" holds only with the schema in the prompt. They measured no tokens or cost.
  - RLM numbers must carry a version (v3 changed Table 1).
  - Anthropic's wording is "less beneficial when", not "doesn't fit".
  - OpenAI never says "slice".

## 2026-12-07: CHECK, does trace strategy follow the operator? (P3 interim, 74–112 records). Claim DOWNGRADED

The advisor flagged that the "max and count2 list only matches, so filtering is nearly free" premise conflicts with P3 cost per row. Checked on existing data:

- **Cost.** max costs 7.3–8.2 tokens per row and count2 7.8–8.4, the same as count (6.8–8.4). At 400 rows count2 costs more than count (3,355 vs 2,715).
  - An OLS fit of tokens on rows, touched and matched is unreliable: there are only two N levels, and touched/rows is constant within each op (1.0, or 0.24 for range ops), so the terms are collinear.
  - Range ops cost about 8 tokens per *scanned* row equivalent. Rows vs touched cannot be separated in this design; P1 and the needle test are needed.
- **Trace content.** The fraction of rows listed by id varies *within* an operator, from 0 to 1, for count, count2, max, sum and top3 alike.
  - Example (dev-n400-narrow-0:max): the trace starts selective ("Finance rows seen: …") and then switches to listing every row, abbreviating non-matches ("149 Michael Allen Engineering").
  - The 0.00 entries are probably formats my id regex does not catch. The aligner gives max coverage 0.46 and count2 0.69, under the same caveat.
- **Conclusion.** "Trace strategy follows BAPO hardness" is NOT supported as stated. What P3 shows:
  - every scan operator costs about the same per row;
  - the trace touches every row and compresses non-matches;
  - strategy switches within a trace.
  - This fits *certificate complexity* (T3 in `research/wave3_puremath_tcs.md`): max's certificate is all n rows, so a checkable trace must cover every row. It fits the "parallel filter is free" story worse.
  - Now an open question to test with P6, not a premise.

## 2026-12-07: synthesis written (`OPTION_SPACE.md`); P6b probe queued

- `OPTION_SPACE.md` is the non-locked synthesis. It contains:
  - a value proposition per audience;
  - evidence tiers on every claim: [M] measured, [V] verified, [R] agent-reported, [D] derivation, [C] conjecture;
  - a conflicts table;
  - the theory toolbox;
  - programs A–F (F, psychophysics of in-context search, is new);
  - probes;
  - the must-not-claim list.
- `gen.py needle` now emits a `needle-exists` question plus a count question when k ≤ 1. Table ids get a `-k{k}` suffix when k ≠ 5.
  - The existing `data/gen/dev-needle` (k=5) was regenerated byte-identically, checked with cmp.
- New dev probe sets:
  - `dev-needle-k0` and `dev-needle-k1`: N ∈ {200, 800, 1600}, 6 tables each, 36 questions each. Present vs absent; k1 target positions are in the manifest.
  - `dev-needle-k12`: N=800, 3 tables, 12 questions (enumeration break, min(k, n−k)).
- `runs/p6b.sh` waits for P6-DONE (queue: P13 → P5 → P6 → P6b).

## 2026-12-07: corrections to the CHECK entry (advisor review)

- **Range ops: correction.** These are not "about 8 tokens per scanned row". P3 medians per scanned row:
  - count-range: 4.5 at N=50 and 3.3 at N=400;
  - sum-range: 5.6 at N=50 and 5.5 at N=400.
  - That is roughly half a full scan. This is the only on-disk evidence that cost falls when rows can be skipped, i.e. cost is not purely ∝ N.
- **argmax** costs 11–13 tokens per row, more than the 7–10 of the other scan ops.
- **Trace content is UNRESOLVED, not refuted.**
  - The mid-trace switch is one excerpt (n=1).
  - My id regex scored 0.00 on count traces that the aligner scores at coverage 1.00, so that regex census is invalid.
  - **Aligner strategy vs reasoning tokens, P3 medians (tiny n):**

    | Op | N | enumerate | selective / other |
    | --- | --- | --- | --- |
    | max | 50 | 497 (n=2) | 363 selective (n=3) |
    | count2 | 50 | 415 (n=3) | 316 selective (n=3) |
    | sum | 50 | 505 (n=3) | 280 selective (n=3) |
    | top3 | 50 | 694 (n=3) | 265 selective (n=3) |
    | max | 400 | 3,518 (n=1) | 1,510 "none" (n=1) |

  - Selective traces are cheaper, so writing rows down costs tokens. Yet selective traces still cost about 5–7 tokens per row at N=50, so much of the cost is not explained by enumeration.
- **Code-agent overhead, measured** (U1 small-777 agent, n=717, TOON suite with mixed question types), medians per question:

  | Accounting | Tokens |
  | --- | --- |
  | Total input+output | 1,287 |
  | Uncached input + output | 468 |
  | Output | 179 |
  | Reasoning | 80 |

  Median turns: 2.
  - **The break-even depends on which tokens are counted.** Against output/decode tokens only, the code overhead is about 179, so n* ≈ 179/7 ≈ 25 rows. Against total tokens, reading's file tokens must also be counted.
  - The "1.5k overhead, n* ≈ 155–270" figures used in the research prompts are therefore NOT measured, so don't repeat them. The accounting basis (decode-only, uncached, cached-priced dollars) must be fixed in the pre-registration.

- **P6b revised.** `dev-needle-k12` is replaced by `dev-needle-ksweep/k{2,5,12,40}`.
  - Planted into the SAME base tables (`--base-k 0`) at N=800: 3 tables × 4 ops per k. Verified that only planted rows differ (40 of 800 rows between k=2 and k=40).
  - The k0, k1 and dev-needle sets were regenerated byte-identically.
  - P6b order: ksweep first, then k1, then k0.

## 2026-12-07: user direction, code mode as the default harness behaviour

- The user pointed out that recent LLMs and harnesses run code mode by default. `OPTION_SPACE.md` §0b reframes the programs:
  - the decision moves to *what code prints*: an answer, a slice of rows, or `llm()` sub-calls;
  - Program D flips to over-coding: silent lexical-proxy errors, overhead on tiny data, unused sub-calls.
- **Existing data:** U1 small-777, agent arm (≈ code mode), n=717. Accuracy 98.2%; median 110 characters returned to context (p90 415). U1 is complete (717/717 large-777).
- **sem-smoke (n=4 per arm, anecdotal):**
  - code mode: 0.50 accuracy; keyword proxies in 3/4; more than 2k characters printed back in 4/4;
  - code + `llm()`: 0.75;
  - hybrid: 0.75;
  - reading: 1.00.
- **P5 restarted** (it had not started) with the `agent-llm` arm added: agent, agent-llm, slice-read, then read-csv.
- Default status per harness is being verified from primary docs.
- **Code-mode defaults verified from primary docs: NOT on by default anywhere verified.**
  - Claude Code Code Mode: "experimental and off by default" (v2.1.323+).
  - Anthropic programmatic tool calling: stable, opt-in per tool.
  - Cloudflare: an opt-in SDK helper.
  - OpenAI hosted shell: default unverified.
  - Design for code-first as the default in practice, since coding agents use shell and scripts, but the paper must state the verified status precisely.
- **Hooks in Claude Code Code Mode:** PreToolUse fires per inner call under the tool's usual name, e.g. Bash. The PostToolUse hook on REPL sees result, stdout, stderr and toolsUsed.

## 2026-12-07 08:56: pilot queue re-planned (`runs/queue2.sh`)

- **Provenance.** A side-chat agent relayed that the user approved re-planning the pilot queue around `OPTION_SPACE.md`: dev only, and no compute on runs we don't need.
- **Stopped:** the p13 (P1), p5, p6 and p6b waiters, and the in-flight P1 harness. P1 kept 8 records; 7 had completed at 1,600 rows, 6/7 correct, one off by +1.
- **The U1 waiter (bqa0yvqp2) was stopped. U1 is complete:**

  | Run | n | Accuracy |
  | --- | --- | --- |
  | large-777 agent | 717 | 0.986 |
  | large-777 read-toon | 48 | 0.812 |
  | small-777 read-toon | 312 | 0.990 |

- **New queue:** P1trim → P5 → TRUNC → CHOICE → SURGERY → P6 trim → KSWEEP (plus repeats) → EXIST. The table and rationale are in `OPTION_SPACE.md` §5.
- **Raw completions verified.**
  - Prompt = system message + effort message + user message, with no generation prompt (`probes/raw.py`, from the official `chat_template.jinja`).
  - Prompt tokens equal chat (910 = 910). Raw-vs-chat greedy divergence is at character 769, the same as chat-vs-chat, so it is nondeterminism, not template mismatch.
  - The server strips special tokens from output text, so surgery uses a second short forced-answer call.
- **TRUNC smoke on 50-row lookups (6 traces × 5 fractions): 30/30 correct, including f=0 (no reasoning at all).** This is the first direct evidence that keyed lookup needs no serial reasoning, consistent with Index being BAPO-easy. Dev and anecdotal.
- **New code:**
  - `probes/raw.py`, `probes/rawcheck.py`, `probes/rawcheck2.py`;
  - `probes/truncate.py`, `probes/surgery.py` (resumable; the corruption planner was dry-checked on all 12 P3 count traces);
  - trimmed id files `runs/ids-*-trim.json`, `runs/ids-choice-small.json`, `runs/ids-ksweep-k{12,40}-rep.json`.
- **ETA:** about 13:30 (range 12:30–15:00). The biggest uncertainties are agent-llm sub-call counts and 2,400-row semantic reads.

## 2026-12-07 09:05: rethink from first principles; queue3 replaces queue2

- **User direction.** Think from first principles as pure-math/TCS and applied-math/CS researchers, using all prior research. Re-ask what we actually need to prove, and make the runs optimal for it.
- **Result:** `OPTION_SPACE.md` §0c, a claims ledger S1–S8. Each claim maps to the theory it rests on, its falsifier, current evidence and its run.
- **Width finding (existing P3 data, no new runs).** Reasoning tokens per row: narrow (16 csv tok/row) 6.6–7.0, wide (32) 9.0–9.7. That gives ρ ≈ 4.7 + 0.14·(tokens/row), so per-row cost is mostly per row, partly per token. FORMAT (toon, json-compact) is an out-of-sample test of b.
- **Key methodological change: S3, the error law.**
  - The trace's per-row judgments are a refinement of the final answer, so they carry more information per run. p₊ and p₋, the hazard shape β and the row-specific vs i.i.d. question are estimated offline from traces already on disk.
  - Dedicated repeats were therefore dropped.
- **New probes (dev):**
  - `probes/zerothink.py`: zero-reasoning answer distributions, testing the UHAT separation and approximate counting (Weber);
  - `probes/semmap.py`: per-item semantic calls, the price of the third regime. Per-row gold is regenerated via `semgen.make`, checked equal to the saved tables;
  - `gen.py majority` → `data/gen/dev-maj`: 24 tables. Same base table per (N, t), with only the flag column differing (verified: 0 non-flag cells differ). Margins q ∈ {.10, .35, .47, .53, .65, .90}. This is the property-testing probe.
  - The needle set was regenerated byte-identically again.
- **queue3 order:** P5 → SEMMAP → ZERO → TRUNC → MAJ → CHOICE → FORMAT → P6 → EXIST → SURGERY → KSWEEP(k2, k40).
  - Dropped: KSWEEP k5/k12 and repeats, surgery repeats, TRUNC f=0/1, choice-price on semantic tables.
  - queue2 was killed after P1trim (complete); its in-flight P5 harness continues and queue3 waits for it.
- **ETA ≈ 13:15** (range 12:30–14:30).

## 2026-12-07 09:20: advisor review of the rethink; queue4 replaces queue3

- **S5 was unfalsifiable as queued.** Paired P3 costs at 50 rows: code is cheaper or tied on output tokens for every op except lookup.

  | Arm | Output tokens |
  | --- | --- |
  | read | 396–652 |
  | agent | 217–369 |
  | lookup, read | 67 |
  | lookup, agent | 213 |

  Total tokens are about tied, so "always code" is rational at 50 rows. Output-basis break-even is n* ≈ 30 rows.
  - New `data/gen/dev-tiny`: needle builder, N ∈ {16, 24}, k=3, 24 questions. `gen.py build` cannot make tie-free tables at 10–20 rows.
  - CHOICE now runs read-csv, agent, choice and choice-price on these (a paired oracle), plus the 50-row lookups.
- **Semantic choice had no oracle, and S4 had no level control.** New SEMLVL step: agent, agent-llm, slice-read and read-csv on `sem/dev` (S0/S1/S2 × K1–K4, 400 rows). Choice on `sem/dev` is now scored against it.
- **S3 is unpowered, so demoted.** P1 at 1,600 rows: aligner qualifying recall is 1.00 in all 9 traces (about 14,400 row judgments).
  - The single error (72 vs 71) came from a second chunked pass reconciling a first pass of 57, a false inclusion or tally slip.
  - Row-level errors are below about 1/1,000 rows with thinking on, and the model spontaneously recounts.
  - Not decision-relevant, since structured large N is code territory.
- **Other fixes:**
  - FORMAT is json-compact only, analysed paired against the CSV runs.
  - SURGERY cuts within the first enumeration pass (row ids now about 40% of N) and records any total stated before the cut.
  - ZERO records `finish`.
  - KSWEEP is deferred.
- **Queue4 order:** P5 → SEMMAP → SEMLVL → ZERO → TRUNC → MAJ → CHOICE → FORMAT → P6 → EXIST → SURGERY.
- **ETA ≈ 14:00** (range 13:00–15:00).

## 2026-12-07 09:10: data provenance; queue5 replaces queue4

- **Provenance.** A side-chat agent relayed the user's direction: avoid our data skewing results, and prefer established benchmarks wherever possible.
- **Assessment.**
  - S4 (code mode fails on meaning) currently rests on our hand-written note bank, a high skew risk. It moves to an established semantic benchmark; candidates are being verified by a research agent.
  - Mechanism claims (S1, S2, S6, S7) keep `gen.py` stimuli, which they need for independent control of N, k and margin. Safeguards: frozen seeds, held-out split, published generator. They gain out-of-sample external-validity checks on established tables.
- **DataBench checked locally.** Its questions are structured (e.g. Disneyland: "average rating for HongKong", "reviews in 2019"). Text columns exist in 12 tables (amenities, keywords, abstracts) but questions don't target them. So DataBench serves structured external validity, not S4.
- **queue5:** P5 (finishing; a dev shakedown only) → ZERO → TRUNC → MAJ → CHOICE (tiny + lookup50) → FORMAT → P6 → EXIST → SURGERY.
  - SEMMAP, SEMLVL and choice-on-semantic are deferred.
  - queue4 was killed while still waiting; no work was lost.
- `OPTION_SPACE.md` §0d gives source, skew risk and mitigation per claim.

## 2026-12-07 09:25: established benchmark chosen; OOLONG dev added (queue6)

- Benchmark verification is saved in `research/benchmarks.md`.
- **Choice: OOLONG-synth** is primary for S4/S5; SemBench Movie is secondary (planned); DataBench + WTQ/TabFact serve structured external validity.
  - Rejected: TAG-Bench (aggregation gold empty), KramaBench (no license), TableBench (ROUGE), LOTUS/Abacus sets (no exact counts), TallyMem (unreleased).
- **Downloaded OOLONG-synth validation shards 0–3 only** (1.7 MB) to `data/external/oolong-synth@81d2f8d/`, read with `python -I`.
  - Pinned the revision and sha256 in `inputs.lock`.
  - `scripts/pin_inputs.py` now preserves external pins when it rewrites the lock.
  - The test split is not downloaded and is reserved for confirmatory runs.
- **New `extgen.py oolong`:** native windows → gen layout. Rows are date, user and text without labels. The header paragraph (label definition) is kept verbatim. Only the answer-format sentence is rewritten. Questions are tagged semantic, hybrid or structured from OOLONG's own task groups.
- **dev set:** 4 windows (spam 8K = 129 items, spam 32K = 539, trec_coarse 8K = 188, trec_coarse 16K = 388); 30 questions (12 semantic, 11 hybrid, 7 structured).
- **queue6:** P5 read-csv (finishing) → OOLONG (4 arms) → ZERO → TRUNC → MAJ → CHOICE → FORMAT → P6 → EXIST → SURGERY.
- **ETA ≈ 14:30** (range 13:30–15:30).

## 2026-12-07 11:25: OOLONG dev, interim (114/120 runs; exploratory, n tiny, NOT confirmatory)

| Arm | structured | hybrid | semantic | median total tokens (str / hyb / sem) |
| --- | --- | --- | --- | --- |
| read-csv | 5/6 (1 truncated) | 12/12 | 7/12 (1 truncated) | 39.1k / 12.0k / 25.6k |
| agent (code mode) | 6/6 | 11/12 | **4/12** | 2.3k / 3.4k / 27.7k |
| agent-llm | 6/6 | 11/12 | **3/12** | 2.6k / 5.5k / 20.9k |
| slice-read | 4/5 | 10/10 | 7/9 | 2.4k / 1.9k / 14.8k |

- The direction matches S4 on established data: code mode is exact on structured questions and fails on whole-window semantic aggregation.
- **Reading is also only 7/12 on semantic questions.**
- On hybrid questions the user filter leaves a small slice, so every arm does well. Slice-read is the cheapest.
- Code + `llm()` did not help on semantic questions (3/12). The print and sub-call census is pending.
- **Queue pace.** The OOLONG step has run since 09:57, much slower than the 50 min estimate (code-arm semantic runs reach about 28k tokens). The queue6 waiter hit its 2 h tool limit and was restarted.
- **New ETA for the whole queue ≈ 16:00–17:00.**

## 2026-12-07 13:10: queue6 complete (finished 12:45); dev analysis (exploratory, small n, NOT confirmatory)

All output files have errors=0. Per the advisor review, each interpretation below carries its caveat. Earlier ETAs (14:30, then 16:00–17:00) were wrong in the safe direction, because the steps after OOLONG were small.

**OOLONG final** (30 questions × 4 arms; established benchmark, validation split):

| Arm | structured | hybrid | semantic | median total tokens (str / hyb / sem) |
| --- | --- | --- | --- | --- |
| read-csv | 5/6 | 12/12 | 7/12 | 26.1k / 9.9k / 24.8k |
| agent | 6/6 | 11/12 | 4/12 | 2.2k / 3.4k / 25.8k |
| agent-llm | 6/6 | 11/12 | 3/12 | 2.4k / 5.5k / 20.1k |
| slice-read | 5/6 | 12/12 | 8/12 | 2.4k / 2.0k / 22.1k |

- **Semantic failures, split three ways:**
  - **agent:** 2 wrong numbers and **6 no-answers**;
  - **agent-llm:** 3 wrong and 6 no-answers;
  - **read-csv:** 3 wrong numbers, 1 wrong label, 1 cap;
  - **slice-read:** 2, 1 and 1.
- **What a "no-answer" is.** After the 6th execution (`MAX_EXEC`, inherited from frozen `harness.py`), the next ```python block is not executed. The harness takes it as FINAL text, so `hit_limit` stays False.
  - These are budget non-answers, not silent wrong answers.
  - Only 2–3 code-mode semantic errors are "silent". Paper text must report correct / wrong / no-answer.
- **`llm()` was called 0/30 times.** agent-llm is effectively a second agent sample, not a separate arm. This replicates "offered sub-calls go unused" on an established benchmark.
- **Hybrid:** slice-read matches read-csv (12/12) at 2.0k vs 9.9k tokens.
- **Structured:** code is exact at about 1/12 of read-csv's tokens.

**P5** (note bank, read-csv): 6/6, 5/6, 5/6 at N = 200 / 800 / 2,400. This shows **no reading degradation by 2,400 rows**, against S4's "reading degrades with N" clause. Small n, and the bank is ours.

**ZERO** (empty trace, forced answer). `finish=length` means the model kept reasoning inside the answer channel. Those rows are excluded below as non-measurements (counts are correct/clean-finish):

| Probe | Result |
| --- | --- |
| P3 lookup | 24/24 |
| P3 max | 19/24 |
| P3 count | 2/23 |
| P3 count2 | 0/21 |
| P3 sum, argmax, top3 | mostly length finishes; no measurement |
| needle ids | 9/9 at N=50; when clean, 2/3, 2/2 and 1/1 at N = 200, 800, 3,200 |
| needle max | 9/9 at N=50; 0/9, 1/8 and 3/8 at larger N |
| needle count | 3/9 already at N=50 |
| needle sum | 0 at every N |
| majority, margin 0.4 | 12/12 and 10/12 |
| majority, margin 0.03 or 0.15 | 6–7/12, chance |
| maj-count | about 0 |

- **Caveat on P3 max.** The P3 max questions are filtered (13% selectivity), but the gold lies in the global top 5 in all 6 tables. Zero-reasoning success may come from scanning the top values and checking the predicate. Needle-max, where the gold's rank is random, collapses at N≥200. So "max needs no reasoning" is not established.
- **Robust:**
  - the model can list 5 pop-out rows in one pass (ids at N=50) but cannot count them without writing them down;
  - majority is perceived in one pass only at wide margins, like ensemble or numerosity perception.

**TRUNC** (forced answer at a fraction f of a recorded trace; N=50 | N=400, 6 each):

| Op | f = .25 / .5 / .75 at N=50 | f = .25 / .5 / .75 at N=400 |
| --- | --- | --- |
| lookup | 6 / 6 / 6 | 6 / 6 / 6 |
| max | 5 / 6 / 6 | 4 / 5 / 6 |
| count | 3 / 4 / 2 | 0 / 1 / 0 |
| count2 | 0 / 3 / 4 | 0 / 0 / 1 |
| sum | 0 / 0 / 1 | 0 / 0 / 0 |

Ordering by operation matches S2: the lookup trace is decorative, while the count and sum traces are load-bearing.

**MAJ** (read-csv; 48/48 correct; n=2 per cell):
- Reasoning has an inverse-U in q. At N=800 the majority question costs 1.9k / 4.6k / 10.1k / 5.3k / 6.2k / 2.7k tokens for q = .10 / .35 / .47 / .53 / .65 / .90.
- **maj-count shows the same shape** (3.9k → 10.8k → 5.0k), and both scale with N.
- So this is **not** N-independent early stopping (the property-tester prediction fails). It looks like enumerating the rarer class, which makes MAJ a k-sweep. S1 needs a matches term, so S8 can no longer be deferred.
- The S6 signal that survives is the zero-reasoning majority threshold above.

**P6 / EXIST** (needle; all 84 runs correct but one, needle-ids at N=800). The traces show the mechanism directly:
- The model **retrieves out-of-vocabulary targets in parallel** ("I see SKU-199 appears once at row 230").
- It then *optionally* runs a serial completeness sweep that lists every row. The sweep accounts for the linear cost. The test is reasoning/rows > 1.

| Condition | Sweep rate |
| --- | --- |
| k=5 count | 3/3 at N=200; 2/3 at N=800 |
| k=5 max | 0/3 at N=800 |
| k=1 count | 5/6 at N=200; 3/6 at N=800 |
| k=0 count | 1/12 |
| exists | 0/24 |

- Per-row cost is bimodal (0.1–0.5 vs 4–7). Medians of 3 are meaningless here.
- Sweeps did not buy accuracy: k0/k1 are 48/48 with or without a sweep.
- Absent targets cost about 130 tokens at N=800. This **contradicts the "no-certificate = n" prediction** (the model asserts absence without a scan).
- **Scope:** this holds only for *pop-out* targets (City99 among City00–19). P3 counts on in-vocabulary values always scan. The likely analogue is feature vs conjunction search (Treisman). **The next control is a rare *in-vocabulary* value** (proposed, not run).
- S1's "per-row cost drifts with N" falsifier fired.

**FORMAT** (json-compact vs CSV, same 24 P3 questions at N=400; input 27.4k vs 9.8k):
- Accuracy is identical (23/24 vs 23/24).
- Paired per-id reasoning difference (json − csv), across the 18 scan questions: mean ≈ **−0.6 tokens per row**, sd ≈ 4, SE ≈ 1.
- The ledger predicted +2.3 (b = 0.14 × Δtok/row would give about +6). **S1's b term is falsified as an input-token effect.** Width raises cost, but tokens per row do not.
- Any re-parameterisation (fields per row, or characters echoed per row) is post hoc and needs a fresh test.
- The per-item noise across arms is large (±2k tokens), consistent with the optional-sweep bimodality.

**CHOICE** (tiny tables of 16/24 rows; paired read-csv and agent oracle):
- Accuracy: all four arms are 24/24.
- The model chose code 23/24 (choice) and 20/24 (choice-price). The oracle picks read on 19/24 on an output-token basis, and on 24/24 on a total-token basis.
- Regret per question: about 77 output tokens, about 1,150 total tokens and about 2.4 s (read 669 total, 3.0 s vs agent 1,827, 5.4 s).
- The price-note shift from 1 to 4 reads is within noise. **Retracting "price note changed nothing".**
- 50-row lookups: code 6/6 in both arms.

**SURGERY** (count; 12 traces, control vs corrupt):

| Condition | Correct | Propagated (delta = +1) |
| --- | --- | --- |
| control | 12/12 | 0 |
| corrupt | 9/12 | 3 |

- 3 vs 0 is not statistically distinguishable. The headline is **recovery in 9/12**: the model re-checks against the still-visible source.
- 9/12 continuations mention the corrupted line again. 2 recovered without mentioning it, and 1 propagation did not mention it.
- `surgery.py` did not save continuation text, so the 3 propagations cannot be read. A text-saving rerun is needed before any mechanism claim (proposed, not run).

**Ledger consequences** (`OPTION_SPACE.md` §0c updated):

| Claim | Status |
| --- | --- |
| S1 | b term falsified (FORMAT). N-drift and bimodality (P6). Needs a matches/sweep term |
| S2 | Supported by ordering (TRUNC; ZERO count vs lookup). The max claim is confounded |
| S4 | Supported on OOLONG for structured and hybrid. The semantic wording must use correct/wrong/no-answer. The "reading degrades" clause is unsupported to 2,400 (P5) |
| S5 | Supported on tiny tables (23/24 code vs oracle read). `llm()` 0/30 on OOLONG |
| S6 | Margin early-stopping refuted. Zero-reasoning threshold and existence flatness supported |
| S7 | Weak: recovery dominates |
| S8 | Promoted, because MAJ and EXIST show that matches drive cost |

## 2026-12-07 ~13:22 (reconstructed): queue7 started (3 workers); SURGERY2 done

**queue7** (`runs/queue7.sh`) consists of:
- **SURGERY2:** same 24 cuts, continuation text saved;
- **IV:** a rare *in-vocabulary* needle, paired with the P6 and P6b tables;
- **ZEROIV;**
- **AGENTFINAL:** OOLONG semantic questions, with a forced final answer once the execution budget is spent.

Code changes made for it:
- `gen.py needle --invocab`; the existing needle sets are byte-identical (`diff -r`);
- `harness2.py` arm `agent-final` with `BUDGET_NOTE`, plus `code_as_final` and `budget_noted` fields; `check_prompts.py` passes;
- `surgery.py` saves `cut_tail` and `cont_text`.

**SURGERY2** (24 continuations in 2.6 min with 3 workers):

| Condition | Correct | Propagated (delta = +1) |
| --- | --- | --- |
| corrupt | 10/12 | 2 |
| control | 12/12 | 0 |

Pooled with SURGERY1: corrupt 19/24 vs control 24/24.
- **Propagation is trace-specific and reproducible.**
  - The same two 400-row traces propagate in both runs (narrow-1, wide-0).
  - Both use a "value yes/no" enumeration format, where the corruption plants an explicit "yes".
  - Yes-marked cuts: 4 propagations out of 10 continuations. Unmarked: 1 out of 14.
- **How recovery works (read from the text):**
  - The model goes back to the CSV ("Actually now I see row21 is City14 not City02"; "168 SKU-101 yes? Need check rows 167/168 carefully. Let's revisit around 160-170 from CSV").
  - Or it rebuilds the final match list from the source in a verification pass.
- **How propagation works:** the final tally is assembled from the trace's own match marks ("row152; row165; row171 …").
- **Interpretation:** the trace is load-bearing (TRUNC), but the model treats it as a draft and re-derives from the source when it verifies. Errors survive when aggregation reads the draft instead of the source.
  - n is small: 12 traces, 2 runs. Report at trace level: 2 of 12 traces propagate reproducibly, and 1 more did so once.
- **Throughput:** 3 workers ran fine with no errors. A wall-clock comparison against 2 workers follows on the IV step.

## 2026-12-07 ~13:24 (reconstructed; written before REALDEV started, which waits on queue7): predictions for REALDEV, written before the run (external validity of the cost law)

**REALDEV** runs read-csv on 43 DataBench real-table dev questions (`runs/ids-real-dev-trim.json`):
- tables: `data/real/dev`, built by `realgen.py`, with real columns and in-vocabulary predicate values;
- ops: lookup, count, sum, max;
- N ∈ {200, 800}.

It is queued after queue7 as `runs/queue8.sh`. The predictions below come from the dev cost law (`FINDINGS.md` §2):

1. **Lookup is flat:** median R < 200 tokens at both N, and the median ratio R(800)/R(200) < 1.5.
2. **Scans:** the predicates are ordinary vocabulary values, so no pop-out retrieval is expected and the sweep should run (π ≈ 1).
   - At least 2/3 of count, sum and max questions have R/N in [3, 12].
   - The median R(800)/R(200) for scans is in [2.5, 5].
3. **Format/row complexity:** per-row cost rises with projected columns per row, not with csv tokens per row. This one is only descriptive (with n this small it can't be decided).
4. **Accuracy:** lookup ≥ 90%; count at 800 ≥ 60%.

Prediction 2 failing (R flat for scans) would mean parallel retrieval also works for in-vocabulary real values, and F3b would generalize.

## 2026-12-07 ~13:35 (reconstructed): HARNESS BUG. Every agent-llm run so far was invalid (found by the independent re-analysis)

- **Cause:** `harness2.run_python` runs `python -I step.py`. `-I` leaves the script's directory off `sys.path`, so the harness-written `llm.py` could never be imported.
- **Affected runs:**

  | Run | Imports of llm | ModuleNotFoundError |
  | --- | --- | --- |
  | `runs/oolong/agent-llm` | 24/30 | 24/30 |
  | `runs/p5/agent-llm` | 12/18 | 12/18 |
  | `runs/sem-smoke/agent-llm` | 2/4 | 2/4 |

  No sub-call ever ran.
- **Withdrawn:**
  - "offered sub-calls go unused" (13:10 entry; `OPTION_SPACE` S5; `FIRST_PRINCIPLES` §2; FINDINGS F7). The opposite is true: **the model tried to call `llm()` in 24/30 OOLONG runs.**
  - All 6 agent-llm semantic non-answers are runs that crashed on the import and then printed rows until the execution budget ran out.
  - No code+LLM hybrid has been measured yet.
- **Fix:** when `llm.py` is staged, `run_python` prepends `import sys; sys.path.insert(0, '.')`.
  - Smoke test: `ask` and `ask_many` return answers; 3 usage lines are logged as `sub` calls.
  - `check_prompts.py` passes (prompts unchanged; the harness fingerprint changes).
- **Rerun:** `runs/queue9.sh` runs agent-llm on all 30 OOLONG dev questions into `runs/oolong-llmfix/` after queue8. The old files are kept and marked invalid here.

**Other corrections from the independent re-analysis** (`research/VERIFY_queue6.md`; it reproduced every number exactly). These change interpretations, not numbers:

1. **Zero-reasoning majority.** Narrow margins are not "chance discrimination": the model says "yes" in 47/48 samples. It says "no" only at q = 0.10 (6/6 at N=200, 4/6 at N=800). It discriminates only at the wide margin, so "ensemble perception" is an interpretation, not a result.
2. **Zero-reasoning needle-ids at N ≥ 200.**
   - All samples: 2/9, 2/9 and 1/9 at N = 200, 800, 3,200.
   - Counting length-finished outputs that begin with the correct id list: 4/9, 6/9 and 3/9.
   - So "lists 5 pop-out ids in one pass" holds firmly only at N=50.
3. **"Sweeps buy no accuracy"** holds only at ceiling (k = 0, 1). The single needle error in 84 runs was a *no-sweep* recall error (row 358 instead of 558). For k=5: no-sweep 1/6 wrong vs sweep 0/30.
4. **Bimodal ranges** are 0.06–1.62 vs 3.19–15.2 tokens per row, with a partial-sweep mode.
5. **Recall-first vs scan-as-discovery.** At N=50, 7 of 12 traces find the targets *during* the scan. Recall-first dominates only at N ≥ 200 (19/24).
6. **TRUNC** has no forced-answer control at f = 1. "Load-bearing" needs that control: the forced-answer method itself produces length finishes. The ordering by operation holds.
7. **MAJ.** n=2 per cell with wide spreads. maj-count at N=200 is not an inverse-U. "Enumerating the rarer class" has no trace evidence. Only "cost scales with N" is supported.
8. **FORMAT** is a single run per side, and JSON also changes structure (repeated keys). It is a dev result for this manipulation only.
9. **CHOICE regret** against the choice arm's own runs: median output +136 tokens, total +1,095, wall 5.6 s vs 3.0 s. Over-coding is clear on total tokens; on output tokens code is cheaper for 5/24.

## 2026-12-07 ~13:37 (reconstructed): IV, the in-vocabulary needle (feature vs conjunction control); paired, dev

**Design.** The same base tables as P6 (k=5) and P6b (k=0, k=1). The pop-out marker (City99) is replaced by an ordinary vocabulary value (e.g. City09), which is removed from every other row (17/200 rows differ). There are 48 questions; read-csv; 3 workers.

**Sweep test.** A sweep is R/N > 2.5 tokens per row, which sits in the bimodal gap of 1.62–3.19.

| k | IV sweeps | pop-out sweeps | discordant (IV only / pop only) | median R ratio IV / pop |
| --- | --- | --- | --- | --- |
| 5 | 21/24 | 17/24 | 5 / 1 | 1.18 |
| 1 | 6/12 | 2/12 | 4 / 0 | 3.30 |
| 0 (absent) | **9/12** | **0/12** | 9 / 0 | **11.5** |
| pooled | 36/48 | 19/48 | 18 / 1 | exact McNemar one-sided p = 3.8e-5 |

- **Accuracy:** IV 48/48 (pop-out 47/48 on the paired items).
- **Zero reasoning (ZEROIV, N = 200 / 800, all samples):**

  | Op | IV | pop-out |
  | --- | --- | --- |
  | ids | 1/9, 0/9 | 2/9, 2/9 |
  | count | 1/9, 2/9 | 2/9, 1/9 |
  | max | 2/9, 0/9 | 0/9, 1/9 |

  The cells are too small to separate. The direction for ids favours pop-out.

**Reading.** Target salience controls whether the model *trusts* one-pass retrieval, i.e. the sweep probability π. It does not control whether the answer is right.
- The effect is largest for absence. For a pop-out target the model asserts "none" without scanning (0/12 sweeps). For an ordinary-looking target it mostly scans exhaustively (9/12).
- This is the visual-search signature: feature (pop-out) search has flat absent-trial costs, while inefficient (conjunction) search makes absent trials exhaustive (Treisman; Wolfe).
- So the query-complexity prediction "certifying no needs n" **holds for non-salient targets and fails for salient ones**. That revises the 13:10 entry, which said it was contradicted outright.
- **Caveat:** in-vocab k=1 exists at N=800 is 0/3 sweeps and correct, so some one-pass retrieval works for ordinary values too. Salience shifts π; it is not a switch.

## 2026-12-07 13:39 (from `date`): corrections and process notes

- **Timestamps.** The headers of the previous four entries were typed by hand and were ahead of the real clock. They are now marked "reconstructed", using `runs/queue7.log` times (SURGERY2 done 13:21:39; IV and ZEROIV done 13:33). Every entry from here on is stamped with `date`. The 13:10 entry was written at about 13:15.
- **IV significance at the cluster level.** The questions share tables, so the per-question McNemar p (3.8e-5) overstates the evidence. Using a table-level exact sign-flip on the per-table mean difference in sweep rate (in-vocab − pop-out):
  - all 18 tables: mean +0.42; 12 positive, 5 zero, 1 negative; one-sided p = 0.0004;
  - absent-target tables (k=0): 6/6 positive, p = 0.0156, the minimum attainable with 6 tables.
- **REALDEV gold types:** all 43 golds are int. Grading checked on samples, with no string-compare issue.
- **queue9 (LLMFIX)** was relaunched with 1 worker at 13:39. With 3 workers × 4 `ask_many` threads over up to 539 items, the 1,500 s execution timeout could be hit. Before reading accuracy, each run will be censused: sub-calls, items covered, `ERROR: timeout`, `TypeError` from the 2-argument `ask`.
- **TRUNC controls:** f=0 and f=1 forced answers at N = 50/400 started at about 13:37 with 1 worker, running concurrently.
- **Throughput:** the only clean 3-worker reading is the IV step, 48 runs from 13:21:39 to 13:33. The truncation controls started after it.

## 2026-12-07 13:50 (from `date`): AGENTFINAL and TRUNC controls

**AGENTFINAL** (OOLONG semantic, 12 questions; code arm plus a forced FINAL once the 6-execution budget is spent; 13:33–13:48):
- **Exact match:** 9/12 correct, 1 wrong (366 vs 347), 2 parse non-answers.
  - The 2 non-answers have 0 executions. The model opened its block with "```python code block", which the frozen `first_python_block` regex does not accept.
  - The budget note was used in 8/12 runs.
- **Official OOLONG metric** (numeric partial credit 0.75^|err|; non-answers score 0), semantic questions:

  | Arm | Score |
  | --- | --- |
  | read-csv | 8.13/12 |
  | slice-read | 8.99/12 |
  | agent | 4.44/12 |
  | agent-llm (bugged) | 3.82/12 |
  | **agent-final** | **9.00/12** |

  Structured: agent 6/6, read 5/6. Hybrid: read and slice 12/12, agent 11/12.
- **By answer type** (n = 4 each; read / slice / agent / agent-final):

  | Answer type | read | slice | agent | agent-final |
  | --- | --- | --- | --- | --- |
  | comparison | 3 | 3 | 2 | 3 |
  | label | 3 | 3 | 2 | 4 |
  | exact count | 1 | 2 | 0 | 2 |

  Reading's count errors are near misses (77 vs 75, 345 vs 347).
- **How agent-final answers** (read from the transcripts):
  - It prints raw rows. Each execution's output is capped at 3,000 characters by the frozen harness's `OUT_TRUNC`, so it sees only part of the window.
  - It then **judges the printed items itself and extrapolates.** For the 75 answer it labelled 31 visible messages (18 ham) and scaled up, 18/31 × 129 ≈ 75: right by luck.
  - It also uses regex candidate lists plus its own judgment (28, a genuine reading) and code features (366, a heuristic).
- **Reinterpretation of S4/F7 (dev, n = 12).** Code mode's semantic failure was mostly a harness interaction. Without a forced final answer it does not terminate (6/8 misses were non-answers). With one, it becomes a "read what you printed" hybrid that matches reading on the official metric, at higher cost (median 33.3k total tokens vs read 24.8k).
  - The output cap turns code mode into a *sampling estimator*. That is fine for comparisons and labels, and luck-dependent for exact counts.
  - The product implication is direct: code harnesses need a forced-final-answer rule. The truncation cap then sets the code arm's semantic accuracy.

**TRUNC controls** (f = 0 and f = 1 forced answers; 120 runs, 1 worker):

| Op | N=50, f = 0 / .25 / .5 / .75 / 1 | N=400, f = 0 / .25 / .5 / .75 / 1 |
| --- | --- | --- | --- |
| lookup | 6 6 6 6 6 | 6 6 6 6 6 |
| max | 5 5 6 6 6 | 6 4 5 6 6 |
| count | 4 3 4 2 6 | 0 0 1 0 6 |
| count2 | 0 0 3 4 6 | 0 0 0 1 5 |
| sum | 0 0 0 1 6 | 0 0 0 0 5 |

- The forced-answer method at f = 1 recovers the full answer (58/60 correct at N = 50 and 400), so the method is valid.
- **"Load-bearing for count and sum, decorative for lookup" now has its control.**
- Length finishes are mostly at f = 0 (11), where the model starts reasoning in the answer channel.

## 2026-12-07 14:05 (from `date`): REALDEV, external check of the cost law on real DataBench tables (dev)

43 read-csv runs, 13:48–14:03: 0 errors, 0 truncations; accuracy 41/43.

**Scoring the predictions logged before the run (~13:24 entry):**

| # | Prediction | Result |
| --- | --- | --- |
| 1 | lookup median < 200 at both N | **pass** (106, 185) |
| 1 | lookup R(800)/R(200) < 1.5 | **fail** (1.75) |
| 2a | ≥ 2/3 of scans have R/N in [3, 12] | **fail** (18/32). Sum costs 9–22 tokens per row on real tables (large numbers, an addition per match); 4/32 scans had no sweep |
| 2b | scan R(800)/R(200) in [2.5, 5] | count 4.26 **pass**; sum 4.33 **pass**; max 5.30 **fail** (just outside) |
| 3 | descriptive | per-row cost is not ordered by csv tokens per row. In sweep runs: 8 tok/row → 8.0 R/N; 21 → 6.9; 34.5 → 7.1; 36 → 9.0. Consistent with F4 |
| 4 | lookup ≥ 90%; count at 800 ≥ 60% | **pass** (11/11, 5/5) |

- **Sweep rate on real (in-vocabulary) predicates:** 28/32 scans (88%), consistent with F3b.

**v2-style out-of-sample test (v2 H2b design: the dev price list, no refit).**
- Per-op ρ comes from dev P3 at N=400: count 7.05, sum 10.43, max 7.34 reasoning tokens per row; lookup is a constant 115.
- Predicted median R vs observed:

  | Cell | Observed / predicted |
  | --- | --- |
  | count 200 | 0.98 |
  | count 800 | 1.04 |
  | lookup 200 | 0.92 |
  | lookup 800 | 1.61 |
  | max 200 | 0.50 |
  | max 800 | 0.67 |
  | sum 200 | 1.25 |
  | sum 800 | 1.35 |

- **8/8 cells fall within a factor of 2, and 6/8 (75%) within 1.5.** That passes the v2 H2b rule (within 1.5 in ≥ 70% of cells).
- Caveats:
  - the per-op form was v2's design, but it is applied here after seeing the data;
  - n per cell is 5–6;
  - max is over-predicted (real max questions sweep less).
- **Setting `[REALDEV]` in v3 H3c:** keep v2's rule, within a factor of 1.5 in ≥ 70% of cells. Dev passes at 75%, so this is a genuine risk.

## 2026-12-07 17:32 (from `date`): LLMFIX, agent-llm with working sub-calls (OOLONG dev, 30 questions, 1 worker, 14:04–15:19)

**Census (positive control passed):**
- `llm()` tried in 21/30 runs; sub-calls executed in 21/21 attempts (100%);
- 0 timeouts; 1 TypeError (2-argument `ask`), recovered within the run;
- 0 ModuleNotFoundError.

**Results by regime:**

| Regime | Exact | Official | Median tokens | Median sub-calls | Runs using sub-calls | Non-answers |
| --- | --- | --- | --- | --- | --- | --- |
| structured | 6/6 | 6.00 | 2.1k | 0 | 0/6 | 0 |
| hybrid | 10/12 | 10.75 | 7.5k | 7 | 10/12 | 0 |
| semantic | 5/12 | **5.56** | **97k** | 382 (max 2,156) | 11/12 | 3 |

The 3 semantic non-answers are 2 exhausted budgets and 1 parse failure.

**Semantic, official metric, all arms:**

| Arm | Score |
| --- | --- |
| agent-final | 9.00 |
| slice-read | 8.99 |
| read-csv | 8.13 |
| **agent-llm (fixed)** | **5.56** |
| agent | 4.44 |

- agent-llm costs about 4× read-csv's tokens (median 97k vs 24.8k; up to 409k).

**Mechanism (transcripts).** The model writes the natural design: one `ask_many` per item with a label instruction, then `Counter`.
- The errors are **systematic per-item label bias**, not noise. Spam 8K: per-item calls give spam 67 / ham 62; the gold is ham 75. Reading the whole window gave 77, a near miss.
- trec: 'entity' is over-assigned, which flips the comparison and the most-common label.
- Isolated items lose the window's context, i.e. the contrast between items and the header's label definitions, which the agent paraphrases.
- **Formal point.** n per-item judgments with bias b give an aggregate error of about b·n, which grows with n. Unbiased per-row slips in reading give about √n, and reading's misses were ±2. Dev only; n = 12.

**Contrast with the literature.** RLM reports sub-call gains for GPT-5 on OOLONG [R]. For this small model at minimal effort, per-item calls are worse and 4× costlier. The likely moderator is per-item calibration.

**Withdrawn:** "the model leaves sub-calls unused". When they work, it uses them in 11/12 semantic questions, i.e. it *over*-delegates relative to their value.

**`[LLMFIX]` for v3 H6d:** sub-calls executed in 100% of attempts, so H6d is a two-sided test of agent-llm vs read-csv on the official metric.

**Dev runs are now closed.** Everything further waits for the user to timestamp `PREREGISTRATION_v3.md`.

## 2026-12-07 17:36 (from `date`): advisor review fixes; dev still closed to new model runs

- **LLMFIX, read again:**
  - 3 of its 7 semantic misses are non-answers (no forced-final rule). Answered-only: agent-llm 5.56 vs read 6.56 vs agent-final 7.00 on the same 9 ids.
  - **Per-window label error** of the per-item tallies vs gold class counts (from the labelled OOLONG copy):
    - spam: 0.4–10%, varying across runs on the same window;
    - trec: 13–20% in all 4 tallies, systematic (abbreviation under-assigned 2.6–6×; entity over-assigned).
  - **The "error ∝ b·n" claim is withdrawn.** Spam 32K was off by 2 at 539 items. "Over-delegates" is softened to "uses sub-calls; costlier and somewhat less accurate".
- **AGENTFINAL census:** all 10 answered runs printed raw rows (2–6 of 6 executions). All 10 final traces mention estimating or sampling, though that is a keyword match only.
- **New harness arm `agent-llm-final`** (per-item calls plus the forced-final rule). Its first prompt is identical to agent-llm (offline check); `check_prompts.py` passes.
- **PREREGISTRATION_v3 fixes:**
  - H6a's `agent` arm added to Study E; H6d now uses `agent-llm-final`;
  - N=400 added to Study C, and Study B uses Study C's N = 50 and 400 tables;
  - the sweep test is defined for N ≥ 200 only;
  - sub-call arms run at 1 worker;
  - length-finish probe answers are scored incorrect (primary);
  - Study E is fixed at the first 4 windows per (dataset, length), 24 windows;
  - v2's spread criterion is replaced by a within-component criterion (dev: max/min ≤ 3 in 18/23 cells).
- **FINDINGS:**
  - §7 is replaced by a pointer to v3;
  - F1 ("near-flat") and F6 (a constant "yes" except at the widest margin) are reworded;
  - the verification report is copied into `research/VERIFY_queue6.md` (and its scripts).
- **Verification scope:** queue7–9 and the official-metric scorer have been self-checked only. A second independent pass is starting now.

## 2026-12-07 17:59 (from `date`): second independent re-analysis (queue7–9) and corrections

The report is in `research/VERIFY_queue7-9.md`, with scripts and the blind numbers in `research/verify_queue7-9_scripts/`. The verifier wrote its own numbers before opening any write-up and made no model calls.
- **Reproduced exactly:** TRUNC (all 50 cells; at f = 1, 58 both correct and 0 discordant item by item), SURGERY counts, IV sweep counts and the cluster tests, the AGENTFINAL scores, the LLMFIX census and scores, the REALDEV ratios, and the IV throughput (135.8 tok/s). My official-metric scorer matches an independent implementation to 2 decimals.

**Corrections. The entries above stand as written; these supersede them.**

1. **REALDEV:**
   - within ×1.5 is **5/8 (62.5%), not 6/8**. max@800 is at 1.502×, previously rounded inside. **The dev analogue of the v2-style 1.5/70% rule therefore failed.** Within ×2 is 8/8, with max@200 at 1.99×;
   - accuracy is **42/43, not 41/43** (the one miss is a WorldBank sum).
   - v3 H3c's primary rule is now **factor 2, ≥ 70% of cells**, with 1.5 as secondary. The change is stated in the pre-registration.
2. **Surgery:**
   - propagation has two competing explanations, the format of the planted line vs the trace's own match marks, and row count (all 4 yes-marked propagations are at N=400). 12 traces cannot separate them;
   - every recovery re-reads the specific CSV row;
   - one propagating trace ran a verification pass without re-checking the bad row, so "re-derives whenever a verification pass runs" is wrong;
   - the sweep-as-error-correction link is a hypothesis only.
3. **IV:**
   - the absent-target sweeps are count 6/6 and exists 3/6. At N=800 exists had 2/3 clear no-sweeps, so the "exhaustive absent trials" reading rests mainly on count;
   - the per-k cluster tests are significant only for k=0;
   - the "median R ratio" column (1.18 / 3.30 / 11.5) used an upper median of per-pair ratios and was not stated. Restated as median paired ratio (1.11 / 2.35 / 10.1) and geometric mean (1.63 / 3.32 / 11.7);
   - the session differs between arms (queue6 vs queue7).
4. **ZEROIV:** ids scored by the leading list give pop-out 10/18 vs in-vocab 3/18 (strict: 4/18 vs 1/18). So "too small to separate" is wrong for ids. Without reasoning, salience changes accuracy.
5. **LLMFIX:**
   - the spam label error is 0–10% (not 0.4–10%), and all 9 non-zero tallies over-assign spam. That is a consistent bias plus noise, and its size depends on the agent-written instruction;
   - the trec misses come from abbreviation under-assignment (LEAST) and description over-assignment (comparison), not from entity;
   - the "1 TypeError (2-argument ask)" line is wrong: the only TypeError was `data[""]` on a list;
   - the spam-8K 67/62 example was the one terse-prompt tally (the other 4 were within 1–2 of gold).
6. **AGENTFINAL:**
   - "sampling estimator" fits the spam windows only (coverage 4–84%). trec-8K printed 94–100% of rows, and one comparison was answered from a hand-typed list of 185 labels;
   - all 4 comparison golds are "more common than";
   - official numeric scores (/4): read 2.13 ≥ agent-final 2.00;
   - the keyword census is 8/10, not 10/10.
7. **Wording in FINDINGS §4 and §5:** "least accurate" and "over-delegates" are removed (plain agent scores lower). For whole-window semantic questions, hybrid was cheaper and scored higher than read on dev.
8. **Pre-registration:**
   - "empty gap" is removed: 7 dev runs at N ≥ 200 lie in 2.12–2.79, and H8 must hold at 1.5, 2.5 and 3.5;
   - the spread-criterion cells are defined (cells with ≥ 3 sweep runs);
   - **workers fixed at 2.** 3 workers gave no aggregate gain (136–139 vs about 157 tok/s) and about 40% lower per-stream decode; the planned clean A/B never happened;
   - a same-session rule is added for paired arms.

All corrections are applied to `FINDINGS.md` and `PREREGISTRATION_v3.md`.

## 2026-12-07 18:04 (from `date`): pre-registration readiness fixes (advisor review)

- **H3a can now fail.**
  - The earlier draft chose R's mixture component with the sweep label s, which is computed from R, so the mixture would beat a line by construction.
  - Now the mixture is latent: π comes from covariates (op, k, log N, salience, presence), fit by EM without s.
  - It is scored on held-out R, leave-one-N-out over 5 sizes. It must win on the summed log-likelihood and in ≥ 3 of 5 folds.
- **H1 ranges:** lookup N = 50–1,600 (Study C); exists on pop-out targets N = 50–3,200 (Study A).
- **Sizing from dev variance:**
  - **H6b:** per-question difference sd 0.56, so 24 windows give a 90% half-width of about 0.11, wider than the 0.10 margin, which would make the test unwinnable. Now 48 windows (8 per cell) and a 0.15 margin, expected half-width about 0.08.
  - **H4:** expected half-width 0.25–1.3 depending on the variance structure. An "inconclusive" outcome is now pre-stated.
  - **Compute:** total re-estimated at 75–120 machine-hours.
- **Forced-final arms** use `tolerant_python_block` (accepts "```python code block"); plain `agent` keeps the frozen parser. `code_as_final` uses the tolerant detector. `check_prompts.py` passes.
- **New `analysis_v3.py`:** the official OOLONG metric, non-answer detector and sweep indicator, with a self-check that reproduces the dev numbers (5 OOLONG arm scores, 36 IV sweeps). It is added to the `freeze.sh` list.
- **Positive control:** `runs/smoke-v3.sh` runs agent-final and agent-llm-final live on the 2 dev questions that hit the parse failure (started 18:02).
- **Docs:**
  - FINDINGS F5 is scoped to N=400 (count at f=0 is 4/6 at N=50);
  - F7's title and claims no longer name the output cap as a determinant. It was never varied, so it is a hypothesis;
  - OPTION_SPACE's queue6 table and the must-not-claim additions are marked superseded by FINDINGS.
- **Retractions owed to the user** (said in earlier status messages, since corrected):
  - "6 of 8 within 1.5×, passes the old rule" → 5/8, fails;
  - "spam error is noise rather than bias" → a consistent spam over-assignment plus noise;
  - "the full-table re-check is also what corrects mistakes" → recoveries are one-row re-reads, and the sweep link is a hypothesis;
  - "code mode depends on how much output it can see" → cap untested;
  - "all 10 forced-final traces estimate" → 8/10 by keyword;
  - "3 workers" → v3 fixes 2.

## 2026-12-07 18:36 (from `date`): positive-control smoke for v3 arms passed (18:02–18:36)

On the 2 dev questions that previously hit the "```python code block" parse failure (trec-16K: 14000016, numeric; 14000013, comparison):

| Arm | Executions | Sub-calls | Answer (gold) | Official score |
| --- | --- | --- | --- | --- |
| agent-final (tolerant parser) | 6 each | — | 50 (64); "more common than" (correct) | 0.018; 1.0 |
| agent-llm-final | 6 and 4 | 1,164 and 784 | 62 (64); "more common than" (correct) | 0.562; 1.0 |

- **agent-final:** both runs now execute code. The parser fix works.
- **agent-llm-final:** sub-calls execute and the run terminates with an answer.
- The budget note fired once.
- Both new arms pass the positive control. n=2, dev; not evidence about accuracy.

**Status.** The dev phase is complete. PREREGISTRATION_v3 is internally consistent as far as checked: hypothesis–study coverage, sizes, thresholds and positive controls. It waits for the user's review and timestamp. `scripts/freeze.sh` writes `prereg.lock` at that moment.

## 2026-12-07 18:44 EST — CLEANUP before commit
- Moved the superseded docs (PAPER_PLAN.md, PAPER_PLAN_v2.md, PREREGISTRATION_v2.md, FIRST_PRINCIPLES.md) to archive/, with a README.
- Moved the invalid agent-llm runs (llm.py import bug) from runs/{oolong,p5,sem-smoke}/ to runs/_invalid_llm_import_bug/, with a README. Valid rerun: runs/oolong-llmfix/.
- Added a status note to RESEARCH_SCAN.md's candidate claims (claim 2 refined, claim 5 withdrawn). Updated the README index and code table.
- Replaced hard-coded absolute paths in pilots/ and research/verify_queue6_scripts/common.py with paths relative to each file. Redacted the home-directory username in traceback strings inside runs/*.jsonl. This touched only the text of error messages, not results.
- Re-ran analysis_v3.py: self-check all OK. Re-ran scripts/check_prompts.py: ALL CHECKS PASS.
- 2026-12-07 18:46 EST follow-up: two more path forms were redacted the same way, the scratchpad paths and the dashed project-dir form. They were in pilots/out-db error text, research/VERIFIED_CLAIMS.md and two verify scripts. No gz trace contained the username (checked with zgrep). The quarantine README now lists where the old paths are still named.

## 2026-12-07 19:04 EST — DECISION: end the study on dev evidence (no confirmatory run)
- The user asked "if u think it's good proceed". A readiness review found that the v3 draft did not yet match the code, so readiness work came first:
  - extgen.py gained --per-cell and --pattern; with the defaults the dev rebuild is byte-identical;
  - truncate.py now uses repeat-0 traces only;
  - new tooling: runs/confirm.sh (with a DRY mode), scripts/{merge_sets,ids,smoke_check,fetch_oolong_test}.py and an updated freeze.sh;
  - new analysis: analysis_h3a.py, simulated on the confirmatory design (line-generated data 0/10 supported, mixture-generated 10/10, all folds valid), and analysis_tests.py, validated with --dev (H3c 8/8 within x2 and 5/8 within x1.5; H5 median regret 1094; H4 dev inconclusive);
  - smoke gate validated: it fails the import-bug agent-llm run and passes every valid run;
  - compute re-estimated at 70-90 h (Study A drops N=3200, which alone would have taken about 80 h).
- Mid-session, a message relayed through another T3 thread changed the plan for the user: do not freeze, do not download the OOLONG test split, make no confirmatory runs, and treat the dev findings as final.
  - The DRY run was stopped after BUILD and part of SMOKE. Its partial outputs were deleted; they can be regenerated.
  - No prereg.lock, no tag, no test data.
- FINDINGS.md is reframed as the final, exploratory findings: one model, small cells, post-hoc thresholds (sweep 2.5, price x2, H1 0.5), sequentially designed pilots.
- PREREGISTRATION_v3.md is marked "proposed future confirmatory test, not run". Its tooling is kept as is.

## 2026-12-07 20:01 EST — Public report published (`paper/REPORT.md`) and repo corrections
- Added `paper/scripts/report_numbers.py` (stdlib-only, offline) to recompute every number in `paper/REPORT.md` and `paper/FINDINGS.md` directly from `paper/runs/`.
- Applied six audit fixes and softened wording to `paper/FINDINGS.md`: F1 lookup sublinear slope ~0.3–0.4 (range 51–193), dropped §4 "hybrid cheaper 22.1k vs 24.8k" median-only claim, F3a k=5 split 1/7 vs 0/29 at R/N>2.5, F4 width 6.6–7.0 vs 9.0–9.7 with confound note, "several runs" in 2.12–2.79, ≈390 sub-calls; added F3b threshold sweep (1.0–3.5) and threshold-free table-level log-ratio test (16/18 tables, p≈4e-5), plus derived per-row price list and read-vs-code break-even (≈35–45 rows).
- Wrote `paper/REPORT.md` ("How a model reads a table") as the canonical public report, linked from `paper/README.md` and top-level `README.md`.
- Applied `paper/REVIEW.md` §5 corrections to top-level `README.md` and added a dated Corrections (2026-12-07) notice to `bench/REPORT.md`.
