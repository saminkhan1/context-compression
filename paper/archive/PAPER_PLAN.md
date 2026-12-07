# Paper plan: "Read, Reason, or Run"

Goal: turn the context-compression study into a paper a strong venue accepts, using only the local
Inkling-2-Mini for new runs, plus the frozen claude-haiku-4-5 results.

Written 2026-12-07. Each number carries a label: measured (from a run named here), inferred, or guess.

## 1. What the paper is for

Every agent harness makes the same decision whenever a tool returns JSON or the agent opens a CSV. It either
puts the data in context, or makes the model write code against it. Harness defaults today are rules of thumb:
- Claude Code's Read tool reads files whole, up to a limit.
- Anthropic's code-execution-with-MCP post says to filter data in code.
- Notations such as TOON sell cheaper reading.

None of these rules predicts what each choice costs once the model reasons.

The paper gives harness builders one decision rule they can compute before the call:
- the expected token cost and accuracy of reading, reading with reasoning, and querying;
- as a function of file size, rows the question must scan, the operation, and the model's reasoning.

The rule ships with an open harness and a fully reproducible open-weight pipeline.

## 2. What is already taken, verified

| Prior work | What it covers | What it leaves open |
| --- | --- | --- |
| Osés Grijalba et al., LREC-COLING 2024, Table 5 (read in full) | Code 63.0% vs CSV in prompt 32.7–33.4%, ChatGPT-3.5, DataBench Lite | No cost, no reasoning models, no agents |
| Kate et al., EACL 2026, "How Good Are LLMs at Processing Tool Outputs?" (abstract) | 15 models, JSON tool outputs; the best strategy depends on output size and reasoning complexity | Accuracy only; no token-cost study (per the abstract) |
| BAPO bounds, ICML 2026 (abstract) | Proves Ω(n) reasoning tokens for majority and other tasks; about linear scaling on frontier models | Synthetic tasks with no tool alternative; models with hidden reasoning |
| TableRoute, arXiv Nov 2026 (abstract) | Routes read / reduce / execute by table length plus calibrated capability; reduces token cost | No reasoning effort, no cost model, no predicted crossover |
| SemEval-2025 Task 8 (read in full) | Code agents with schema prompts top the DataBench leaderboard (95.02) | Leaderboard numbers, not mechanisms |
| AI Agents That Matter (TMLR 2025), HAL (ICLR 2026) | Cost-aware agent evaluation | General lessons, not this decision |

**What is still open:** a predictive cost model for read vs reason vs query, with reasoning tokens as a
variable, fit under control and validated on real tables, plus a router derived from it. The verified items
above came from a scan of accepted 2025–2026 papers, and that scan found nothing that does this.

## 3. Thesis and contributions

**Thesis.** Reading a structured file costs file tokens plus reasoning tokens that grow with the rows the
question scans. Querying costs a roughly constant number of tokens. Both are predictable, so a harness can choose
per observation.

**Contributions, in order of weight:**

1. **The cost law.**
   - Reading tokens = file tokens + r(op) × rows scanned.
   - Query tokens = c + k × turns.
   - From these, a predicted crossover and an accuracy ceiling when the reasoning budget runs short.
   - Fit on a controlled generator (rows, operation, format, effort). Validated on DataBench, DataBench Lite and
     real API JSON.
   - It is the first test of BAPO's linear bound on a model whose reasoning tokens are visible, with code as the
     alternative.
2. **A router derived from the law,** evaluated on the cost-accuracy Pareto frontier. Baselines:
   always-read, always-query, and a TableRoute-style length threshold. Evaluated end to end in an agent loop.
3. **Why a schema preview helps.**
   - It saves the exploration turn on both models (measured).
   - It suppresses answering from memory on Haiku but not on Inkling (measured).
   - The finding: the preview's accuracy value depends on the model's tool-use compliance.
4. **Measurement traps, with numbers.** Each one alone moved a headline by 2x or more:
   - per-turn harness overhead: identical prompts cost 3,276 tokens per question through the Claude Code CLI
     and 1,495 on a bare API (measured);
   - subsampled baselines;
   - billing artifacts;
   - thinking-off baselines;
   - seeds whose items are duplicated.

**What to drop:** the selector and ctab (Subtract Before You Add). They have no confirmatory evidence, and
"lossless is not answer-preserving" is one sentence in related work, not a contribution.

## 4. Evidence already in hand

**Haiku, frozen and pre-registered** (re-analysed in REVIEW.md):
- agent 97.6% at 3,150 tokens per question vs no preview 96.4% at 6,156, on synthetic data;
- DataBench: 86.8% with preview vs 81.0% without;
- thinking-off TOON reading: 63.6% small, 61.9% large;
- thinking-on reading: 95.0% small.

**Inkling pilots** (exploratory, one run, measured). Output is in this directory.

| Pilot | Result |
| --- | --- |
| small-9001, 239 Q | agent 98.3% at 1,495 tokens/Q; no preview 95.4% at 3,032; TOON reading 97.1% at 5,269 |
| large-9001, 16 Q | agent 16/16 at 1,465 tokens; reading 15/16 at 44,232 tokens (up to 20.7k reasoning tokens) |
| rows probe, synthetic CSV, exact counts | median reasoning tokens: 483 at 50 rows, 1,119 at 200, 6,003 at 800, 20,598 at 3,200 (6.4–9.7 tokens per row); accuracy 15/15 up to 800 rows, 3/5 at 3,200 (one hit the 32k cap); median latency 568 s at 3,200 rows |
| effort sweep, 24 hard counting/filter Q | minimal 23/24 at 1.5k mean reasoning tokens; low 24/24 at 1.5k; medium 24/24 at 2.2k; high 24/24 at 2.5k (97 s mean latency) |
| DataBench, 140 Q over 70 tables | preview 84.3% at 4,397 tokens/Q vs no preview 81.4% at 3,635; +2.8 pp [-0.7, +6.4]; preview cuts executions 2.56 to 1.55 but costs 16% more tokens; zero answers without code in either arm (Haiku: 109 of 1,613) |
| controls | reasoning cannot be disabled (8 variants tried); temperature 0 and a fixed seed do not repeat; native tool calls work |

**What the pilots change in the design:**
- **Reasoning is always on for Inkling,** so the thinking-off condition exists only in the Haiku data.
- **The effort knob barely moves cost on small files,** and rows dominate. So the law is written in rows scanned
  and realized reasoning tokens, and effort is a covariate.
- **Runs do not repeat,** so every confirmatory cell needs repeats. They are free locally.

## 5. Why one open model is defensible, and what it cannot claim

- **Precedent.** BAPO (ICML 2026) used two models and "The Illusion of Thinking" (NeurIPS 2025) about three
  pairs. Both justified the choice by access to reasoning traces.
- **Reviewer guidelines.** ARR M4 accepts a limited model set when it is motivated and matches the claims. H14
  calls demands for closed models lazy unless they bear on the claim.
- **Your justification.**
  - Inkling exposes every reasoning token, so the law can be fit to it at all.
  - Haiku is a second, closed, thinking-toggleable point.
  - Claim the functional form, with coefficients per model. Do not claim universal coefficients.
- **What it cannot claim:**
  - that frontier models share the coefficients;
  - thinking-off results for open models;
  - any vendor's production harness.
- **Where reviewers will still push:** generality. The answer is more data axes, since local runs are free:
  - more seeds;
  - all 80 DataBench tables;
  - DataBench Lite;
  - real API JSON;
  - three formats.

## 6. Work plan

Each unit ends in a check, and no unit starts until the previous check passes (Sequence Work into Verifiable
Units).

Machine-hours come from measured pilot throughput on this Mac with 2–3 concurrent requests:
- agent, small file: about 2.5 s per question;
- no-preview agent: about 5 s;
- reading, small file: about 4 s;
- reading, about 57k-token file: 70–335 s;
- DataBench agent under contention: about 60 s.

### U0. Subtract and fix the base (offline, 2–3 days of work)

- [ ] Drop the selector, ctab and token-only `benchmark.py` claims from the paper scope. Keep the code in the
      repo. Update the README to match REVIEW.md §1 (Subtract Before You Add).
- [ ] **New stats module.**
  - Duplicate-aware clusters.
  - Holm with stated sidedness.
  - Wild-cluster bootstrap, or exact permutation when there are fewer than 12 clusters.
  - Log-log scaling fits with cluster CIs.
  - **Verify:** it reproduces FINAL_STATS.txt when the old options are set, and it reproduces the corrected
    numbers in REVIEW.md §1.2–1.3.
- [ ] **Pin the inputs.**
  - TOON at commit `22caca3`, with a seed export script that replaces the `sed` patch.
  - The DataBench HF revision.
  - Hashes of every exported set, committed.
  - **Verify:** regenerated seeds 9001–9003 match `results2` ids and gold answers. Seed 9001 already does.
- [ ] **One harness with two backends:** `claude` CLI (frozen) and OpenAI-compatible (Splash).
  - Log reasoning tokens separately.
  - Add arms: native tool-calling agent, `agent-forced`, reading with effort and budget caps, `table-lite`.
  - Keep the frozen `harness.py` untouched. The new file gets its own hash.
  - **Verify:** on 20 questions the new harness reproduces the pilot's prompts byte for byte.
- [ ] **Pre-register on OSF** before U2. Include:
  - hypotheses H1–H5 below;
  - the law's functional form and fit procedure;
  - held-out validation sets;
  - claim language;
  - sidedness and the Holm family;
  - kill criteria (§8).
  - **Verify:** the OSF timestamp predates the first U2 run.

### U1. Calibration on dev data only (about 8 machine-hours)

- [ ] **Noise floor:** agent and reading, 3 repeats on dev seed 777 (small and large subsets). Record per-item
      flip rates (Explain the Number: noise before effect).
- [ ] **Settings:** max_tokens, timeouts and concurrency, chosen so that truncation and infrastructure errors
      each stay under 1%.
- [ ] **Verify:** the spread between repeats is smaller than the smallest effect the law needs to resolve.
      Otherwise raise the repeat count.

### U2. Fit the cost law on the controlled generator (about 40 machine-hours)

- [ ] **Generator.** Tables and nested JSON with rows ∈ {25, 50, 100, 200, 400, 800, 1600, 3200, 6400}, the last
      capped by the 131k window. Operations: lookup, count, filter-count, sum, top-k, group-by. Formats: CSV,
      compact JSON, TOON. Gold answers computed by code.
- [ ] **Arms:**
  - reading at efforts minimal, medium and high;
  - reading with hard budget caps B ∈ {1k, 4k, 16k}, to measure P(answer | budget);
  - agent with preview;
  - native tool-calling agent;
  - 3 repeats each.
- [ ] **Fit.** Reading tokens on file tokens and rows × operation. Agent tokens on turns. Predict the crossover.
- [ ] **Verify:** the law's prediction error on held-out sizes and operations (not seen in the fit) is under a
      pre-registered bound. The bound is my guess: median absolute error at most 25% on tokens, and at most 5 pp
      on accuracy.

### U3. Validate the law on real data (about 60 machine-hours)

- [ ] **DataBench, all 80 tables** (dev tables flagged): agent, `agent-nopreview`, `agent-forced`, code, and a
      native-tool agent.
- [ ] **DataBench Lite**, all 1,830 Q: reading at minimal and medium effort vs agent on `sample.parquet`.
- [ ] **Real API JSON:** the two Kate et al. endpoints, which are public on GitHub with no license file. Ask the
      authors before use. Add 2–3 public JSON dumps you collect yourselves, with code-computed gold answers.
- [ ] **Official SemEval protocol:** 066–080, no type hints, official evaluator. This is the leaderboard
      comparison.
- [ ] **Verify:** the law, fit only on U2, predicts per-table reading cost and the read/query choice with
      pre-registered accuracy. Report the miss rate honestly.

### U4. The router (about 15 machine-hours)

- [ ] **Policy from the law.** Inputs: estimated file tokens, schema shape, and the operation class of the
      question (a cheap classifier or keywords). It chooses read, read with effort e, or query with preview.
- [ ] **Pareto evaluation** on U3 data against always-read, always-query, a TableRoute-style length threshold,
      and an oracle.
- [ ] **End to end:** an agent loop over multi-step tasks that hit several tool outputs per episode.
- [ ] **Verify:** the router is on or above the Pareto frontier of the baselines, with cluster CIs. If it only
      ties the length threshold, report it as a corollary, not a contribution.

### U5. Preview mechanism (about 20 machine-hours)

- [ ] **Preview content ablation** with the agent on DataBench: names, names+types, full, full+value ranges.
- [ ] **`agent-forced` vs `agent-nopreview` vs `agent`** separates the compliance effect from the information
      effect. Compare Inkling's U3 runs with Haiku's frozen runs.
- [ ] **Verify:** the effects carry cluster CIs over at least 70 tables.

### U6. Measurement-traps section (offline, 2 days)

- [ ] Re-analyse the Haiku runs with the U0 stats module.
- [ ] Quantify each trap: harness overhead (Haiku CLI vs Inkling API on identical prompts), subsample drift,
      cache billing, thinking-off, duplicated items.
- [ ] **Verify:** each trap has one table row of measured size and a script that regenerates it (Build the
      Lever).

### U7. Write and release (about 2 weeks)

- [ ] **Four figures:**
  - cost vs rows, both models, with the crossover;
  - reasoning tokens vs rows scanned, with the BAPO line;
  - the Pareto frontier with the router;
  - preview decomposition bars.
- [ ] Release: code, the generator, raw transcripts, the OSF link, and the pinned inputs.
- [ ] **Verify:** a fresh clone regenerates every number in the paper without model calls.

**Total:** about 145 machine-hours, roughly 6–7 days of continuous local compute, and about 4–5 weeks of
calendar time including writing (inferred from the pilot rates).

## 7. Hypotheses for the OSF pre-registration

- **H1:** Reading tokens are linear in file tokens plus rows scanned for counting operations. The slope CI
  excludes 0. Agent tokens do not grow with file size: the slope CI includes 0, or its upper bound is below a
  pre-set small value.
- **H2:** Predicted and measured read/query crossovers agree within the pre-registered bound on held-out real
  tables.
- **H3:** Reasoning tokens for counting grow at least linearly in rows scanned (BAPO). Accuracy under budget cap B
  collapses once B falls below the law's predicted need.
- **H4:** The router dominates always-read and always-query on the Pareto frontier.
- **H5:** The preview reduces agent turns on both models. Its accuracy effect beyond `agent-forced` is small. The
  compliance effect is model-dependent.

## 8. Kill criteria (decide before running)

| If | Then |
| --- | --- |
| U2 law error exceeds the bound on held-out sizes | Drop the "law" framing. Publish the measurement study (crossover curves, preview, traps) at TMLR or a workshop |
| Reasoning tokens do not scale with rows on real tables (U3) | The cost story reduces to file tokens. Lead with window feasibility and traps |
| Router ties the length threshold | Router becomes a corollary section |
| Repeat spread exceeds the effect sizes (U1) | Raise repeats before any confirmatory run |

## 9. Venue and timeline

- **ICML 2027 (abstract Jan 14, paper Jan 22; verified dates).** Too soon for U2–U4 with pre-registration.
  Skip it.
- **ARR January (Jan 4; verified).** Too soon. Skip it.
- **COLM 2027 (projected late March; unverified) or NeurIPS 2027 main (projected mid-May; unverified).** The
  realistic targets for the full paper with contributions 1–4. Plan for COLM and keep NeurIPS as the second shot.
- **TMLR (reopens Jan 4; verified).** The fallback if reviewers will not accept the model count. It judges claims
  against evidence, not breadth.
- **Optional early stake:** a 4-page workshop version of contributions 3–4 from data already in hand.

## 10. What stays unproven

- **Whether the coefficients transfer to frontier models.** Not testable under the lab restriction.
- **Whether Inkling's lack of a thinking-off mode biases the reading results upward** relative to models that
  default to no reasoning. Haiku is the only counterpoint.
- **End-to-end value in a production harness.** U4's agent loop is a proxy.
