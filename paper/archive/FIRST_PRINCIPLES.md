# First principles: where should an agent think? (working memo, NOT a locked plan)

2026-12-07. Superseded as the synthesis by `OPTION_SPACE.md`; kept as the first-principles framing. This memo maps candidate research programs. Choosing among them waits for the probes listed in §4 and
for the second research wave (late-2026 developments, theory, semantic operators).

## 1. The object of study, stated from first principles

An LLM agent is a **heterogeneous computer** with two processors and one expensive bus.

| | The model ("M") | The interpreter ("I") |
| --- | --- | --- |
| Cost per elementary step | One serial forward pass per reasoning token. About 7 tokens and 0.2 s per table row touched (Inkling, measured) | About 1 ns |
| Reliability | Noisy: per-step slips; filtering misses that grow with context length | Exact |
| Semantics | Understands meaning, paraphrase and world knowledge | None, beyond what code spells out |
| Memory | Context window: small, priced per token, degrades with length | Files and databases: effectively unbounded, free |

**The context window is the bus.** Every harness decision moves data or work across it:
- reading a file whole;
- truncating at 10k or 25k tokens;
- writing tool output to a file and returning a pointer;
- code mode and programmatic tool calling;
- sub-agents;
- `llm()` calls from inside code;
- an LLM operator inside SQL.

Inside M there are two more modes:
- **parallel**, within one forward pass: attention can retrieve and perhaps filter in parallel, with bounded
  capacity;
- **serial**, across reasoning tokens: unbounded but paid per step.

BAPO-CoT theory proves Ω(n) CoT tokens for Majority and Match3 for constant-bandwidth BAPO-CoTs, which model an
LLM rather than describe a real one. Retrieval (Index) is BAPO-easy. Max is easy only under score-BAPO. Its token
use "plateaus" in one GPT-5.2 plot (see `research/VERIFIED_CLAIMS.md`).

**So the fundamental question is not "read or query". It is the scheduling problem of a two-processor machine
whose fast processor is blind to meaning and whose smart processor is slow and noisy.** No one has measured the
instruction costs of the smart processor, which means no harness can schedule rationally today.

## 2. Measured so far (exploratory, single model)

- **Linear cost per row:** reading costs about 5.6–9.7 reasoning tokens per row for full scans. Keyed lookups cost
  about 50 tokens flat.
- **Trace structure varies by operator?** DOWNGRADED after the P3 check (`LAB_NOTEBOOK.md`):
  - every scan operator costs about 7–10 tokens per row;
  - max and count2 traces often switch mid-trace to listing every row, with non-matches abbreviated.
  - Open question for P6.
- **Code fails on comprehension; reading doesn't:** code-only agents fail on keyword-free paraphrase (60% for the
  best lexical classifier), while reading gets it right.
- ~~**Offered sub-calls go unused**~~ WITHDRAWN 2026-12-07. This was a harness bug (`python -I` blocked importing `llm.py`); the model tried `llm()` in 24/30 OOLONG runs. See `LAB_NOTEBOOK.md` 13:45.
- **The model always picks code:** given a free choice between reading and code, Inkling chose code 8 of 8 times.
- **The trace can be edited:** reasoning can be prefixed and corrupted (raw completions). A corrupted step
  propagates, then often gets self-corrected.

## 3. Candidate research programs (in increasing ambition; not mutually exclusive)

### A. The instruction set of thought (mechanism plus price list)
- **Claim:** In-context computation has a small set of measurable instruction costs that follow from transformer
  mechanics:
  - parallel filtering is nearly free;
  - serial aggregation costs ρ_op tokens per item;
  - each serial step carries an error hazard ε;
  - cost depends on rows, not tokens.
- **The decisive experiment** is the needle test: k=5 matches planted in N = 50 … 3,200 rows. Flat reasoning means
  parallel filtering; linear means a serial scan. Add width invariance, and an out-of-sample fit on real tables.
- **Why world-class:** it would be the first empirical bridge between expressivity theory (BAPO/TC0) and real
  reasoning traces, producing a "latency numbers every agent engineer should know" table.
- **Risk:** one model. Coefficients are per model; only the functional form generalizes.

### B. The trace is the computation (faithfulness by hardness)
- **Claim:** Whether a chain of thought causally carries the computation is predictable from the operation's
  computational hardness:
  - **BAPO-hard** (counting, sums): corrupting one enumerated row shifts the answer by exactly that row's
    contribution, so the trace is load-bearing.
  - **BAPO-easy** (lookup, max): the answer is robust, because the trace is decorative.
- **Test:** trace surgery via raw completions; early-answer curves, i.e. P(correct | truncated at B tokens).
- **Why world-class:** chain-of-thought *monitorability* is a frontier-lab safety priority. A predictive theory of
  when traces can be trusted, tested on a model whose traces are fully visible, is directly actionable for them.
- **Risk:** the self-correction we saw complicates the delta test, so the design must measure both propagation
  and recovery.

### C. Agents need a query optimizer (systems framing)
- **Claim:** An agent's data handling is a query plan over three operators:
  - in-context read, costed ρ × rows plus file tokens, with error ε;
  - per-item LLM calls, costed per item;
  - interpreter operations, costed at about 0.
- A cost-based planner using A's price list beats the model's own planning and every fixed harness policy across
  a compute × comprehension phase diagram.
- **Why world-class:** it unifies the database community's semantic-operator optimizers (LOTUS, Palimpzest,
  Snowflake AISQL) with agent harness design. **None of those systems price the agent's own in-context reading.**
- **Risk:** reviewers may see it as engineering unless the cost model (A) is the scientific core.

### D. Models don't know their own costs (metacognitive scheduling)
- **Claim:** Models' offloading choices do not track their own cost and error profile. Telling them the profile
  does not fix it; it is a training target.
- **Test:** choice arms across small to large tables and structured to semantic questions. Score each choice
  against the oracle computed from A's measurements; then run a price-note intervention.
- **Why world-class:** it explains TableRoute's self-routing gap and RLM's uneven sub-call use, and gives labs a
  concrete objective for cost-aware RL.
- **Risk:** Inkling's code bias may be rational for token cost on most tables. Small tables and semantic tasks are
  where a wrong choice would show up.

### E. How much of real agent compute is spent being a slow CPU? (ecosystem audit)
- **Claim:** A large share of real coding-agent context is tool output that the model processes in its head
  (scanning logs, counting, searching) when an interpreter could do it.
- **Method:** audit public trajectories (SWE-agent, OpenHands, SWE-smith) offline, then price them with A.
- **Why world-class:** a headline that changes defaults, e.g. "X% of agent tokens buy nothing an interpreter
  couldn't." Cheap, because it needs no model calls.
- **Risk:** deciding what "could be offloaded" means needs a careful operational definition.

## 4. Probes that decide among programs (dev data only)

| Probe | Decides | Status |
| --- | --- | --- |
| P6 needle (k=5, N 50–3,200) | A's mechanism claim: parallel filtering vs serial scanning | queued |
| P1 errors at 1,600–3,200 rows | whether ε (half-life) exists to model | running |
| P3 dry run at 50/400 rows | generator sanity; early slopes | running |
| P5 semantic N 200–2,400 | C's phase diagram: does reading degrade where the hybrid holds? | queued |
| Trace-surgery pilot | B: does corrupting a row shift the answer by its delta? | feasible (raw completions) |
| Choice arms on small and semantic tables | D: does the choice track cost? | built |
| Trajectory sample audit | E: is "offloadable" operationally definable? | datasets located |
