# Option space: where should an agent think? (2026-12-07, NOT locked)

This document synthesizes eight research reports (`research/`), primary-source verification
(`research/VERIFIED_CLAIMS.md`), the first-principles memo (`archive/FIRST_PRINCIPLES.md`) and dev pilots
(`LAB_NOTEBOOK.md`). It maps programs, theory and probes so the choice can be made on evidence. It does not
choose. Nothing here is pre-registered.

**Evidence tiers** are used on every claim:
- **[M]** measured by us (dev data; pilot and n given);
- **[V]** verified in a primary source;
- **[R]** reported by a research agent from an abstract or snippet, unverified;
- **[D]** a derivation (ours or an agent's), checked where noted;
- **[C]** a conjecture.

## 0. The value proposition in plain words

Every AI agent silently decides, thousands of times a day, whether to *think through* data (read it into the
model and reason over it) or *hand it to code*. Today that decision is made by habit, by truncation limits nobody
measured, or by the model's own guess. We measure the price of thinking per row of data: tokens, seconds and
errors. We give the law that tells you when reading, code or a code-then-read hybrid wins, and we test whether
models know their own prices.

| Audience | What they get |
| --- | --- |
| Frontier labs | The first per-unit cost law for in-context computation from fully visible traces; a test of when chain-of-thought is load-bearing (monitorability); a concrete training target (cost-aware offloading) |
| Harness and product teams | A break-even rule with real 2026 prices (cached vs uncached input vs reasoning output), replacing magic truncation constants (10k/25k) |
| Database and systems researchers | In-context reading as a costed physical operator with an accuracy curve, which no semantic-operator optimizer models [R: wave2_semops] |
| Theorists and cognitive scientists | The first measured constants behind BAPO-CoT bounds; serial/parallel identification methods (SFT) applied to LLMs for the first time [R] |

## 0b. Code mode is becoming the default, so the question moves

Harnesses are moving to *code mode*: the model writes code that calls tools, and only what the code prints
returns to context.

**Verified 2026-12-07 from primary docs: no harness ships it on by default yet.**
- Claude Code Code Mode is "experimental and off by default" (v2.1.323+, `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1`).
- Anthropic programmatic tool calling is stable but opt-in per tool (`allowed_callers`): "intermediate results are
  not loaded into Claude's context window".
- Cloudflare Code Mode is an opt-in Agents SDK helper.
- OpenAI's hosted shell is the default status unverified.

The direction is clear, and coding agents already reach data mostly through shell and scripts (grep, jq,
python). So we design for **code-first as the default**, and state the verified status precisely in the paper.

Under code mode, "read the file into context" stops being the default. **The decision moves inside the code: what
to print.** There are three things code can return:
1. **A computed answer.** Exact and cheap, but blind to meaning.
2. **A slice of rows for the model to read.** This is the hybrid; its price is ρ × rows printed, plus error ε.
3. **Per-item `llm()` sub-calls.** These cover meaning at a per-call price.

**How each program changes:**
- **Program A becomes the price list for the read-back.** Every row code prints is priced at ρ and ε.
- **Program C becomes a "print policy" for code mode.** When should code return an answer, a slice of how many
  rows, or sub-calls?
- **Program D flips direction.** In a code-mode harness the default failure is not under-use of code. It is
  **over-coding**:
  - silent wrong answers from lexical proxies on meaning-dependent data;
  - paying code overhead on tiny data (decode-basis n\* ≈ 25 rows [M]);
  - never using sub-calls when they would help (Inkling never used `ask()` [M]).

**Value proposition, sharpened.** Code mode is the right default for structured data. This research tells
code-mode harnesses **when to break the rule**: when to send rows back to the model, how many, and when to call
the model per item. It also puts a number on the silent-error cost of code mode on data that needs
understanding.

**Evidence so far:**
- [M, U1 small-777 agent arm, n=717] On structured questions, code mode reaches **98.2%** accuracy while returning
  a median of **110 characters** (p90 415) to context:
  - aggregation 0.97, median 29 characters;
  - filtering 1.00, median 30.
- [M, sem-smoke, n=4 per arm, anecdotal] On semantic questions:

  | Arm | Accuracy | Behaviour |
  | --- | --- | --- |
  | Code mode | 0.50 | Keyword proxies in 3/4; dumped more than 2k characters back to context in 4/4, so the hybrid emerges by itself, but unpriced |
  | Code + `llm()` | 0.75 | |
  | Hybrid | 0.75 | |
  | Reading | 1.00 | |

**Probes added for this question:**
- **P5** now includes the `agent-llm` arm, so it compares code mode, code mode with sub-calls, the hybrid and
  reading on semantic tables at N ∈ {200, 800, 2400}.
- New metrics for every code-mode arm:
  - characters and rows printed back to context;
  - the rate of lexical-proxy code;
  - the silent-error rate (a wrong answer with no hedge);
  - the sub-call rate.

**Repo implication, not paper.** In code mode, file reads happen inside code, so `hook.py`'s rewrite of a Bash
`cat` never sees them. What enters context is the code's stdout. A context-compression layer for code-mode
harnesses belongs on execution output (PostToolUse). Verified for Claude Code Code Mode:
- `PreToolUse` hooks fire for each call made from code "under the tool's usual name, such as `Bash`", so `hook.py`
  still sees those calls, but not `open()` inside the code;
- the `PostToolUse` hook on `REPL` sees `result`, `stdout`, `stderr` and `toolsUsed`, i.e. exactly what reaches
  the model. That is the natural place for the selector.

## 0c. What we must actually prove and show (2026-12-07 rethink; drives the run queue)

**The thesis in one line.** In a code-first agent, every row printed back to the model is read by a slow, noisy,
meaning-aware processor whose price we can write down; the optimal print policy follows from that price, and models
do not follow it.

Each claim names the result it rests on in our research (`research/`), what would falsify it, and the run that
tests it. Claims are listed in order of what the paper cannot do without.

| # | Claim we must show | Theory it rests on | Falsifier | Evidence now | Run |
| --- | --- | --- | --- | --- | --- |
| S4 | **Code mode fails silently where meaning matters.** Reading succeeds but degrades with rows read. The hybrid (structured filter, then read) and per-item calls trade cost for accuracy | Predicate rank rule (DB); Amdahl-style σ ceiling (systems); VOC choice (applied math) | Code mode matches reading on S2 semantics; code-mode accuracy does not fall from S0 → S1 → S2; or reading does not degrade by N=2,400 | [M] n=4 smoke only | **P5** (S2, N 200–2,400), **SEMLVL** (S0/S1/S2 at 400 rows, all 4 arms: the semantic-level control), **SEMMAP** |
| S1 | **Read-back price law.** Reasoning ≈ c₀ + (a + b·tokens/row)·rows for scan ops; constant for keyed lookup | BAPO-CoT Ω(n) for Majority-type ops [V]; Index is BAPO-easy [V] | Per-row cost drifts with N beyond tokenization; the format effect ≠ the width effect | [M] P3 widths give **a ≈ 4.7, b ≈ 0.14** (16→32 csv tok/row raises 7.0→9.3 reasoning tok/row); P1 at 1,600 | **P6** (N range), **FORMAT** (out-of-sample test of b: json-compact doubles tok/row → predicts about +2.3 tok/row) |
| S2 | **Which operations need serial reasoning at all.** Lookup (and max, in idealized models) answers with zero reasoning; count and sum do not; answers degrade as truncation increases, by operation | UHAT separation (count reduces to Parity, Ω(n); lookup/max O(1)) [D]; prefix certificates [D]; approximate counting in parallel predicts Weber-like error (sd ∝ k) [C] | Count is answerable at zero reasoning, or max is not | [M] 50-row lookups 30/30 at f=0 | **ZERO** (P3, needle to 3,200 rows, majority), **TRUNC** |
| S5 | **Models do not follow the optimal policy.** They over-code on tiny tables and on semantics, and leave sub-calls unused (WITHDRAWN: import bug) | VOC / resource-rational metareasoning; offloading-miscalibration literature (cog sci) | Choices match the oracle computed from S1/S4 prices | [M] code 8/8; ~~`ask()` never used~~ (harness bug). **Paired P3 costs show code is cheaper or tied at 50 rows for every op except lookup** (output tokens: read 396–652 vs agent 217–369; lookup 67 vs 213). Choosing code there is rational, so the test needs smaller tables | **CHOICE** on 16/24-row tables (paired read-csv and agent arms give the oracle) plus 50-row lookups; choice on semantic tables, scored against the SEMLVL arms |
| S6 | **Reading cost follows the question's information demand, not just the rows.** Majority with a wide margin should be cheap (a property tester needs O(1/margin²) rows, independent of N); existence should stop early when the target is present | Property testing / sublinear algorithms; noisy threshold query complexity ∝ log min(k, n−k) (Gu–Li–Xu) [R]; certificate size: OR "yes" = 1, "no" = n [D]; serial self-terminating search (psychophysics) | Tokens are ∝ N regardless of margin or presence | none yet | **MAJ** (6 margins × N ∈ {200, 800}, same base tables), **EXIST** |
| S3 | **Error law** (DEMOTED to descriptive; unpowered on this model at dev scale) | Skellam / local CLT [D]; Zhao [R] | — | [M] P1 at 1,600 rows: the aligner finds **qualifying recall 1.00 in all 9 traces** (about 14,400 row judgments). The one wrong answer (72 vs 71) came from a second chunked pass that reconciled a first pass of 57, so a false inclusion or a tally error, not a miss. Row-level errors are below about 1/1,000 rows with thinking on. The model spontaneously recounts (von Neumann-style redundancy). Powering p₊/p₋ or row-specific vs i.i.d. errors would need N ≫ 1,600 or many repeats, which is not decision-relevant because code wins structured questions on cost long before that | Offline only: report error locations and the self-correction rate from traces |
| S7 | **The trace carries the computation for counting** (a corrupted row propagates as +1 unless verified) | CoT-as-computation [V]; monitorability | No propagation and no difference from control | [M] one banana probe | **SURGERY** (12 traces × control/corrupt) |
| S8 | **Cost vs matches at fixed rows** (DEFERRED) | Certificates vs filtering | — | P3 regression only | KSWEEP dropped from the queue to fund SEMLVL; the tables are built (`dev-needle-ksweep`) |

> **SUPERSEDED (2026-12-07 evening):** the table below is the 13:10 snapshot. It contains claims later corrected by two independent re-analyses and queue7–9: the bimodal ranges, "chance" majority, "sweeps bought no accuracy", "retrieval is parallel", the surgery mechanism, and S4/S5. **`FINDINGS.md` is the current statement of every claim; where they differ, FINDINGS wins.**

**Queue6 dev results (2026-12-07 13:10; details and caveats in `LAB_NOTEBOOK.md`).** These supersede the
"Evidence now" column above where they conflict.

| # | Status after queue6 | Key numbers |
| --- | --- | --- |
| S4 | **REFRAMED after AGENTFINAL (see FINDINGS F7):** with a forced final answer, code mode matches reading on semantic questions under the official metric (9.00 vs 8.13/12) by reading what it prints and extrapolating under the 3k output cap. 'Fails on meaning' is not supported; what is supported is that termination and output-cap parameters set code-mode semantic accuracy. Earlier text: **Supported on OOLONG** for structured and hybrid. For semantic questions, report correct / wrong / no-answer. **The "reading degrades with N" clause is unsupported** | OOLONG semantic: read 7/12, slice-read 8/12, agent 4/12. Agent misses split into 2 wrong and **6 no-answers** (the exec budget is exhausted and code is taken as FINAL). Structured: code is exact at about 1/12 of read's tokens. Hybrid: slice-read 12/12 at 2.0k vs read 9.9k. P5 (our bank): 6/6, 5/6, 5/6 at N = 200 / 800 / 2,400 |
| S1 | **The b (tokens/row) term is falsified. Per-row cost is bimodal and drifts with N.** Needs a matches/sweep term | FORMAT, paired json − csv: mean ≈ −0.6 reasoning tokens per row (SE ≈ 1) vs a prediction of +2.3 to +6, on 2.8× the input. Needle per-row cost is 0.1–0.5 (no sweep) vs 4–7 (sweep) |
| S2 | **Supported as an ordering.** The max part is confounded | TRUNC at f=.25, N=400: lookup 6/6, max 4/6, count 0/6, sum 0/6. ZERO: lookup 24/24 and count 2/23. The model lists 5 pop-out ids in one pass (9/9 at N=50) but cannot count them (3/9). P3 max at 19/24 is confounded, because the gold sits in the global top 5. Needle-max collapses at N≥200 |
| S5 | **Supported (tiny tables)** | Chose code 23/24 (20/24 with the price note); the oracle picks read on 19/24 (output basis) and 24/24 (total basis). Choice-arm regret: median +1,095 total tokens and +136 output tokens; 5.6 s vs 3.0 s, at equal accuracy. ~~`llm()` used 0/30~~: a harness import bug. LLMFIX rerun: sub-calls used on 11/12 semantic questions, semantic official score 5.56 vs read 8.13 at 4× tokens. The model **over**-delegates, and per-item label bias accumulates (FINDINGS F7) |
| S6 | **Margin early stopping refuted.** The zero-reasoning margin threshold and flat existence cost are supported | MAJ tokens show an inverse-U in q for majority *and* count, scaling with N. Zero-reasoning majority: 12/12 and 10/12 at margin 0.4; chance at 0.03 and 0.15. Exists costs about 60 tokens flat (0/24 sweeps). Absent targets cost about 130 tokens at N=800, contradicting "no-certificate = n" |
| S7 | **Weak; recovery dominates** | Corrupt 9/12 correct (3 propagated +1) vs control 12/12. Continuation text was not saved, so a rerun is needed before any mechanism claim |
| S8 | **Promoted** (matches and salience drive cost) | Out-of-vocabulary targets are retrieved in parallel ("I see SKU-199 … row 230"), then an *optional* serial sweep follows. Sweep rate: exists 0/24, k0 count 1/12, k1 count 8/12, k5 count 5/6. Sweeps bought no accuracy (48/48). Scope: pop-out targets only; the next control is a rare in-vocabulary value |

**Derived without new runs.** These come from the measured prices:
- the break-even n\* on decode, uncached and dollar bases (with 2026 cache multipliers);
- ski rental for q reuses, n\*(q) ∝ 1/q;
- the dimensionless Π-plane figure.

**Out of scope for dev pilots; must be stated as limits:**
- a second model (functional forms only, not constants);
- real tables (Study 3, confirmatory);
- multi-question reuse sessions.

**What we stopped running and why:**
- **KSWEEP k=5/12 and repeats.** S3 is identified from per-row trace data, which is far more efficient than
  repeating runs. Final answers are a coarsening of the trace.
- **SURGERY repeats.**
- **TRUNC at f=0 and f=1.** f=0 is covered by ZERO, with samples; f=1 is the original answer.
- **Choice-price on semantic tables.** The price note changed nothing in 8/8. (On tiny tables it moved reads from 1/24 to 4/24, which is within noise. "Changed nothing" is retracted as a general claim.)
- **P1 above 1,600 rows and P6 at 3,200 rows.** For structured questions, code wins on cost above roughly 25–200
  rows anyway, so large-N structured accuracy is not decision-relevant. Large N matters for semantics (P5 at 2,400).

## 0d. Data provenance and skew risk (2026-12-07; user direction: established benchmarks wherever possible)

**Principle.** Any claim about *what agents should do* (S4, S5) must be shown on **externally built, established
benchmarks**. Generated stimuli are allowed only for *mechanism* claims that need N, k and margin varied
independently, which no established benchmark can do. That practice is standard in psychophysics and physics.
Every mechanism claim then gets an **out-of-sample external-validity check on established tables**.

| Claim | Data source now | Skew risk | Mitigation |
| --- | --- | --- | --- |
| S4 code mode fails on meaning | **Primary: OOLONG-synth** (established; MIT; pinned @81d2f8d). Secondary: SemBench Movie (planned). Controlled manipulation only: our note bank | Low for OOLONG: it was built externally for long-context aggregation, not to make code fail. The remaining risks are pretraining contamination of the source datasets and label noise | Native windows plus native questions plus released gold. Only the answer-format sentence is rewritten (`extgen.py`). **Dev = OOLONG validation split (spam, trec_coarse); confirmatory = OOLONG test split (not downloaded; datasets fixed in the pre-registration).** The note bank stays a labelled S0/S1/S2 manipulation |
| S5 policy gap | Generated tiny tables (structured); semantic choice deferred | Medium | The structured part uses a paired oracle on the same tables. Semantic choice moves to the established benchmark. Add DataBench's own questions (real tables, subsampled) as the external check |
| S1 price law | `gen.py` tables (P3, P1, needle, format) | Medium (synthetic regularity could flatter a linear law) | Frozen seeds; pre-registered generator parameters; 3 families × 2 widths; held-out test split (`SPLIT_BASE` 2e6); the generator is published. **External check: the law fit on gen data must predict reasoning tokens for reading established tables (DataBench real tables subsampled to 50–1,600 rows; TOON-suite sets), out of sample, with a stated error tolerance** |
| S2 zero/truncated reasoning | `gen.py` (P3, needle, majority) | Low to medium | The same mechanism tests on DataBench-derived questions (lookup vs count) as a replication |
| S6 margin/existence | `gen.py` (majority, needle-exists) | Low (the manipulation *is* the variable) | Same safeguards. Note that the margins and positions were chosen in advance and not tuned after looking at results |
| S7 trace surgery | Our P3 traces | Low | Corruption rule fixed in code before any run (first-pass line nearest 40%). Report every trace, with no selection |
| S3 descriptive error | P1/P3 traces | Low | Descriptive only |

**Benchmark choice (verified 2026-12-07, `research/benchmarks.md`):**
- **Semantic core (S4, S5): OOLONG-synth**, primary.
  - Externally built and MIT-licensed.
  - Each item renders as a table row (date, user, text).
  - Gold labels ship with the data.
  - Its native questions already contain all three regimes: **semantic** (whole-window label counts), **hybrid**
    (user- or date-filtered label counts) and **structured** (user/date only, exact in code). That is the read /
    code / hybrid contrast on data we did not write.
  - Native windows of 8K–64K tokens hold 129–1,085 items in dev.
- **SemBench Movie** (Lao et al., PVLDB 19; Apache-2.0 repo; used by OCTOPUS and UniBays), secondary, planned.
  - A relational schema with gold defined as SQL over labels.
  - `reviewState`, `scoreSentiment` and `originalScore` must be dropped, because they leak the label.
- **Rejected:**
  - TAG-Bench: 80 queries, aggregation gold empty.
  - KramaBench: no license.
  - TableBench: ROUGE-L, not exact match.
  - The LOTUS/Abacus datasets: no exact-count evaluation.
  - TallyMem: data unreleased.
- **Structured external validity (S1, S2, S5):** DataBench (in hand, real tables), plus WikiTableQuestions and
  TabFact at native size.

**Already in hand and established:**
- **The TOON suite** (pinned `toon@22caca3` plus the seed patch).
- **DataBench** (SemEval-2025 Task 8, `cardiffnlp/databench@e75d53a`, sha256 in `inputs.lock`).
  - Checked locally: DataBench questions are **structured** (ratings, counts, max ids, booleans over columns). Its text
    columns (amenities, keywords, abstracts) are not what its questions ask about.
  - So DataBench is the right **structured external-validity** source (S1, S2, S5), not a semantic one.
  - Use its own questions, not only `realgen` templates.

## 1. What we know

**Measured by us (exploratory, one model: Inkling-2-Mini, effort=minimal):**
- [M, P3 interim, n≈100] count, sum, max, count2 and top3 cost **about 7–10 reasoning tokens per row**, and argmax
  11–13. Range ops (which allow skipping) cost **3.3–5.6 per scanned row**, so cost is not purely ∝ N. Keyed
  lookup is flat at **59–96 tokens** at both 50 and 400 rows.
- [M, U1 small-777, n=717] The code agent's median overhead is 1,287 total tokens, 468 uncached, 179 output and 80
  reasoning, over 2 turns. **The break-even depends on the accounting basis:** decode-only gives n\* ≈ 25 rows.
- [M, P3 interim] The **cost** claim failed: max and count2 cost per row the same as count. **Trace content is
  unresolved.** The aligner labels some max/count2/sum/top3 traces selective and others enumerate within the same
  op. Selective traces are cheaper (e.g. max at N=50: 363 vs 497) but still cost about 5–7 tokens per row. The
  mid-trace switch to listing every row is one excerpt (n=1).
- [M, earlier pilots] Accuracy falls beyond about 800 rows. Code-only agents fail keyword-free paraphrase (best
  lexical classifier 60%) where reading succeeds. Given free choice, Inkling chose code 8 of 8 times. Given
  `ask()` inside code, it never used it (WITHDRAWN 2026-12-07: `python -I` import bug; the model tried it in 24/30 OOLONG runs).
- [M] Raw-completion prefill works, so trace surgery (corrupt, truncate, force an answer) is feasible.

**Verified in primary sources:**
- [V] BAPO-CoT proves Ω(n) CoT tokens for Majority and Match3 *for constant-bandwidth BAPO-CoTs* (a model of an
  LLM, not a real LLM). It gives plots only, with no per-n tables and no fitted slopes. It names externalized
  computation as future work.
- [V] TableRoute's capability-aware routing beats length-only routing by only +0.8/+1.1 points.
- [V] Kate et al. measured no tokens or cost.
- [V] Anthropic says programmatic tool calling is "less beneficial when" Claude must reason about all
  intermediate results.
- [V] OpenAI calls packing all input into context "a common anti-pattern".

## 2. Conflicts we must not smooth over

| Topic | Side A | Side B | Resolving probe |
| --- | --- | --- | --- |
| Max | AC0, O(1) CoT in theory [D]; "plateaus" in one GPT-5.2 plot [V] | About 7–8 tokens per row in our data [M] | Forced answer at B≈0 for max vs count; needle with k fixed |
| Why traces cover all rows | Parallel filter, so cost should be ∝ matches | Certificate complexity: a checkable max or count trace must cover all n rows [D, T3] | Needle: does cost track N or k? Does listing compress non-matches? |
| Error shape | A sharp knee near 800 rows [M, weak] | Constant hazard (smooth) [D] vs a Skellam random walk (power-law tail) [D] | Signed-error distribution plus the sharpness ratio R = N₁₀/N₉₀ (21.9 exponential, ≈149 unbiased walk) |
| Offload direction | Under-use of code is the costly failure in our setting [R: semops] | Inkling chose code 8/8 [M] | Choice arms on small tables (≤100 rows) and on semantic tables, scored against the measured oracle |
| Cost driver | Scan ops ≈ 7–10 tokens per row ∝ N [M] | Range ops ≈ 3.3–5.6 per scanned row, so skipping helps [M] | Needle and range designs that vary N, touched and k independently |
| Break-even basis | Decode-only: n\* ≈ 25 rows [M] | Total or dollar basis with file tokens and cache prices | Fix the accounting basis in the pre-registration |
| n log n | Majority upper bound O(n log n) [V] | Count tokens per row fall from 50 to 400 rows [M], so fit an intercept first | P1 and P3 full range with an intercept-plus-slope fit; test the log term |
| Novelty | White space per wave-2 scan [R] | Net-Reason, TableRouter, TallyMem and Wick have not had a primary-source pass | Verify those four before any novelty claim |

## 3. Theory toolbox (what transfers, rigorously)

**Cost law.** C(N) = c₀ + ρ·S(op, N, k), where S counts the serial steps the operation forces. Lookup costs
about c₀. For scans, ρ is about 7–10 tokens per row [M]. Open question: is S ∝ N for max, as certificates
predict, or ∝ k, as filtering predicts?

**Signed-error model** [D; formula independently checked to ±0.002 against exact binomial convolution].
- False inclusions occur at rate p₊ per non-match and omissions at rate p₋ per match. The signed error is then
  approximately Skellam.
- Exact-match accuracy is A = e^{−(μ₊+μ₋)} I₀(2√(μ₊μ₋)), with μ₊ = p₊(N−k) and μ₋ = p₋k.
- The mean and variance of the error across N and k identify p₊ and p₋. **That makes A(N, k) a zero-parameter
  out-of-sample prediction.** Unbiased slips decay as a power law, A ~ (2πλ)^−½; biased slips and omissions decay
  exponentially.
- For max under pure omission, the error is always ≤ 0, with mean −βR/(k+1).
- For sum, the errors take the values of specific rows or powers of ten (carry errors).

**Noisy query complexity** [R; Gu–Li–Xu 2025 marked read by the agent].
- OR and MAX need n·log(1/δ)/D noisy queries. Exact count needs n·log((min(k, n−k)+1)/δ)/D.
- So at a fixed per-row budget, count should degrade faster than max. The dependence on k is a [C] inversion of
  the theorem.

**Certificates** [D]. A checkable trace must contain a certificate:
- count: n;
- max: n;
- threshold: k for "yes", n−k+1 for "no";
- lookup: 1.

Classical certificates do not separate count from max. That fits the P3 finding that both cover every row.

**Expressivity** [D/C]. A theorem we might prove:
- lookup and max have O(1) UHAT-CoT;
- count needs Ω(n), by reduction to Parity (Amiri Bavandpour Thm 4.2).

This would make max's per-row enumeration measurable *behavioral overhead*. Caveat: real models are not UHAT.
Call it a theorem only once proved, and only about the idealized model.

**Decision theory** [D].
- **Value of computation:** choose x ∈ {read, code, hybrid} to maximize V·A_x − λ·C_x.
- **Dimensionless groups:**
  - Π₁ = ρn/C₀
  - Π₂ = εn
  - Π₃ = k/N
  - plus s (semantic fraction), q (reuses) and the price ratio.
- **Break-even:** on cost alone it is Π₁ = 1, so n\* ≈ C₀/ρ. With measured C₀ (decode-only, 179) that is about 25
  rows. The total-token basis must add reading's file tokens. The earlier 155–270 figure used an unmeasured 1.5k
  overhead and is withdrawn. With errors the break-even is lower (Π₁e^{Π₂} = 1 when retries are verifiable).
- **Hybrid:** it is the predicate rank rule (exact filter first, semantic predicate on the survivors). With q
  reuses, n\* scales as 1/q (ski rental). Under prompt caching, per-row cost is reasoning *output*, which caching
  does not discount, so caching should barely move n\* [D].

**Psychophysics** [R].
- Linear slopes do not prove seriality (Townsend mimicry), and the absent/present 2:1 ratio is not diagnostic
  (Wolfe 1998, read).
- SFT (survivor interaction contrast, capacity coefficient) identifies the architecture under selective influence.
  It has never been applied to LLMs.
- Wick 2026 used reasoning tokens as reaction time in VLM visual search but did not analyse trace content.

**Physics methodology** [D].
- Data collapse alone does not show a phase transition. A transition needs a second size variable that sharpens
  the curve.
- Candidate law: A(N, B) = 𝒜(εN)·Φ(B/ρN). It is testable across widths, operators and effort levels on one model.
  It is *not* testable as "universal across models" until a second model exists.

## 4. Programs (not mutually exclusive; ordered by readiness, not preference)

| Program | Claim | Decisive probe | Killed by | Nearest competitor → our difference | Theorem-shaped piece |
| --- | --- | --- | --- | --- | --- |
| **A. Price list of thought** | In-context computation has measurable per-row costs ρ_op and error rates ε_op that predict accuracy and cost out of sample | P1+P3+P6 fits; zero-parameter Skellam prediction on held-out N | ρ unstable across widths or tables; Skellam prediction off by more than its CI | BAPO-CoT (plots, no constants) [V]; Net-Reason (14-row tables) [R] → constants plus scaling plus a trace-level error model | Identifiability of p₊/p₋; accuracy asymptotics [D, provable] |
| **B. When is the trace load-bearing?** | Faithfulness is predictable from computational structure: corrupting a count trace shifts the answer by exactly the corrupted row's contribution, while lookup answers survive truncation | Trace surgery with raw completions; early-answer curves P(correct \| B) | No delta-propagation for count, or max behaving like count under truncation | Lanham 2023; Emmons 2025 [V]; Reasoning Theater [V] → hardness-indexed, delta-exact test with visible traces | Prefix-certificate truncation curves: count E ≈ −q(n − B/c), max anytime [D] |
| **C. Agents need a query optimizer** | A cost-based planner using A's prices beats fixed harness policies and the model's own choice across a compute × comprehension phase diagram | Read vs code vs hybrid across N × s; dollar accounting with 2026 cache prices | No regime where the planner beats "always code" or "always hybrid" by a margin that matters | TableRoute/TableRouter (routing with no LLM-written code) [V/R]; Abacus/LOTUS (no in-context operator) [R] → in-context reading as a costed operator | Rank-rule optimality of the hybrid under independence; ski-rental bound for unknown q [D] |
| **D. Do models know their prices?** | Offload choices do not track the model's own cost and error profile, and a price note does not fix it | Choice arms on small and semantic tables vs the oracle from A | Choices match the oracle (Inkling's code bias could be near-optimal on large tables) | When2Tool/OTC (tool calls as the cost) [R]; Chen ICLR'25 → the opposite cost direction, scored against measured oracles | VOC-optimal policy as a reference [D] |
| **E. Audit of real trajectories** | A large share of real coding-agent tokens is "slow-CPU" work an interpreter could do | Offline audit of public SWE-agent/OpenHands trajectories priced with A | No operational definition of "offloadable" with inter-rater κ ≥ 0.7 | Contexture (64% superseded tool outputs) [R] → priced by measured ρ, not token share | n/a (empirical) |
| **F. Psychophysics of in-context search** (new) | Serial vs parallel processing over context is identifiable with SFT and target-position designs, plus trace content | Target-position sweep; existence queries (present/absent); double-factorial OR/AND | Selective influence fails (easy/hard does not order survivor functions) | Wick 2026 (images, token counts only) [R] → text tables, SFT, scan order from traces | SIC/MIC shapes per architecture [R, Houpt–Townsend read] |

**Our current read (not a lock):** A is the scientific core that B, C and D depend on. B and F are the most novel
for labs and cognitive science. C is the most actionable for product teams. A paper "A+B" or "A+C" is coherent;
"A+B+C+D" is the ambitious version.

## 5. Probes

**On existing data (no model calls):**
1. Signed-error distributions and the Skellam fit on all graded count/sum records (P3, P1, U1, earlier pilots,
   plus the KSWEEP repeats when done).
2. A trace-strategy census with a better aligner. Per op and N: the share of rows listed, the share of non-matches
   abbreviated, and where the mid-trace switch happens.
3. The first-divergence row (the trace's running count against the gold running count) → Kaplan–Meier → hazard
   shape β. β > 1 means chunking helps.
4. An intercept-plus-slope fit, then the log N term test (n log n).
5. The code-mode print census on U1, P3 and P5 agent arms. Per run:
   - characters and rows printed back to context;
   - whether the code used a lexical proxy;
   - silent errors (wrong with no hedge);
   - the sub-call rate.

**Dev queue `runs/queue6.sh`** (09:25; log `runs/queue6.log`; resumable):

| # | Step | Claim | Size | Est. |
| --- | --- | --- | --- | --- |
| 1 | P5 read-csv (finishing; controlled manipulation of N on our note bank; agent arms done) | S4 (controlled) | 18 runs | 30 min |
| 2 | **OOLONG dev**: read-csv, agent, agent-llm, slice-read on 4 native validation windows (spam 129/539 items, trec_coarse 188/388) × 30 native questions (12 semantic, 11 hybrid, 7 structured) | **S4, S5 on established data** | 120 runs | 50 min |
| 3 | ZERO | S2, S6 | ≈ 600 short calls | 20 min |
| 4 | TRUNC | S2, S7 | 180 short calls | 18 min |
| 5 | MAJ | S6 | 48 runs | 24 min |
| 6 | CHOICE (tiny + lookup50) | S5 (structured) | ≈ 110 runs | 30 min |
| 7 | FORMAT | S1 | 24 runs | 12 min |
| 8 | P6 | S1 | 36 runs | 15 min |
| 9 | EXIST | S6 | 48 runs | 25 min |
| 10 | SURGERY | S7 | 24 continuations | 15 min |

**Next to build, not yet queued:**
- DataBench external-validity runs (the cost law predicting reading cost on real tables, out of sample);
- SemBench Movie;
- OOLONG choice arm.

**Analysis notes fixed in advance:**
- For P5 at 2,400 rows, separate truncated runs from wrong ones, and score Kw by signed error as well as exact
  match.
- ZERO records `finish`, so cut-off answers can be filtered out.

**Dropped or deferred:**
- **P1 at 2,400 and 3,200 rows.** Each cell had one run, k ∝ N made p₊ and p₋ inseparable, and width was confounded
  with N. KSWEEP and repeats answer the error-shape question better.
- **The P6 3,200-row cells.** About 40% of P6's cost, for little mechanism information.
- **EXIST at N=1,600.**
- **A padding control** (N vs context length): deferred, since it needs a generator change. Width variation in P3
  partly covers it.

**Raw-completion template verified** (`probes/raw.py`):
- The raw prompt is: system message, then the effort message, then the user message. There is no generation
  prompt; the model emits `<|message_model|>` itself.
- Prompt tokens equal chat (910 = 910). Greedy raw vs chat output diverges at character 769, the same point where
  chat vs chat diverges, so the divergence is server nondeterminism, not template mismatch.
- Special tokens are stripped from output text, so surgery forces the answer in a second short call.

## 6. Claims we must not make (extends `research/VERIFIED_CLAIMS.md`)

> Several "(queue6)" items at the end of this list were refined later (e.g. "linear cost = serial filtering": the retrieval-first account is itself an inference). See `FINDINGS.md` §5 for the current list.


- "Phase transition" without the size-sharpening test. Use "crossover".
- "Serial" inferred from a linear slope.
- Anything thermodynamic (Landauer) beyond an explicitly labelled analogy.
- "Theorem" for the UHAT separation before it is proved, or applied to real models.
- "Universal across models" with one model. Only collapse across width, operator and effort is testable.
- "Max/count2 traces list only matches" (downgraded by the P3 check).
- "Token savings = cost savings". Price cached input, uncached input and output separately, and count extra steps
  (Context Has a Price [R]).
- Any white-space or novelty claim until probe 9 is done.
- (queue6) "Reading cost scales with input tokens per row". FORMAT falsified the b term.
- (queue6) "Max needs no reasoning". The P3 zero-reasoning max result is confounded by gold ∈ global top 5, and needle-max collapses.
- (queue6) "Code mode fails silently on semantics" without the no-answer split. 6 of 8 agent misses were exec-budget non-answers.
- (queue6) "Reading degrades by 2,400 rows". P5 shows 5/6 at 2,400.
- (queue6) "Majority stops early in proportion to 1/margin²". Tokens scale with N, and count shows the same shape.
- (queue6) "Linear cost = serial filtering" for pop-out targets. Retrieval there is parallel, and the linear part is an optional sweep.
