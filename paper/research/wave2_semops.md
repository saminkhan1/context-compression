# Wave 2: semantic operators, systems, cognitive offloading (research agent output, 2026-12-07; unverified unless marked read)

I found nothing in cs.DB or ML that treats an agent's own reading of rows in its context as a costed plan operator. The closest work hands that choice to the agent and gives it no cost model. Of the sources below, I read four in full or in part and know the rest only from search summaries. Word count is about 1,290.

## Sources

| # | Title | Venue/date | URL | Status | One line |
|---|---|---|---|---|---|
| 1 | LOTUS / Semantic Operators (Patel et al.) | PVLDB 18(11), 2025 | arxiv.org/abs/2407.11418 | read (v3, partial) | Measures cost as LM calls and runtime, with no token or dollar model. Cascades guarantee a precision/recall target γ with probability 1−δ, measured against a per-row "gold" plan. Operators run "up to 1,000×" faster. |
| 2 | Abacus, Palimpzest's optimizer (Russo et al.) | PVLDB 19(5), 2026 | arxiv.org/abs/2505.14661 | read (v2) | Plan cost is the sum of operator costs, latency is the slowest path, quality is a product. Uses sampling, priors and Pareto-Cascades. Its about 3,000 implementations are all LLM-based. The v3 abstract reports 6.7–39.4% better quality, 10.8× cheaper, 3.4× faster. |
| 3 | DocETL | PVLDB 18, 2025 | arxiv.org/abs/2410.12189 | search-summary | An agent rewrites the pipeline and LLM validators check it. Optimizes for accuracy: 21–80% better than baselines. |
| 4 | ZenDB | arXiv 2024 | arxiv.org/abs/2405.04674 | search-summary | A tree index lets the LLM read only relevant sections. Up to 30× cost savings. |
| 5 | ThalamusDB | PACMMOD 2(3), 2024 | github.com/itrummer/thalamusdb | search-summary | Approximate processing of natural-language predicates. Stops on limits for error, time, tokens or LLM calls. |
| 6 | CAESURA | CIDR 2024 | arxiv.org/abs/2308.03424 | search-summary | The LLM acts as the query planner. No cost model surfaced. |
| 7 | SUQL | NAACL Findings 2024 | aclanthology.org/2024.findings-naacl.283 | search-summary | Adds free-text primitives to SQL. No cost model surfaced. |
| 8 | Cortex AISQL (Snowflake) | arXiv 2511.07663 v3, 2026 | arxiv.org/html/2511.07663v3 | read | Estimates per-row cost from average tokens. Explicitly adapts Hellerstein–Stonebraker predicate placement, with runtime reordering because selectivity is unknown. Cascade uses an 8B proxy, a 70B oracle and SUPG-IT thresholds. Cascade abstract: 2–6×; Table 2 mean: 2.9×. |
| 9 | BigQuery AI function docs | Google docs, 2025–26 | docs.cloud.google.com/bigquery/docs/optimize-ai-functions | search-summary | Calls the LLM once per row by default. "Optimized mode" distills a small model. AI.COUNT_TOKENS excludes reasoning tokens. |
| 10 | Chung et al., AI query approximation with proxies (Google) | PACMMOD 4(3), 2026 | doi.org/10.1145/3802002 | search-summary | Production study of proxy models. Found only as a citation in #12. |
| 11 | Optimizing LLM Queries in Relational Workloads | MLSys 2025 | arxiv.org/abs/2403.05821 | search-summary | Reorders rows and fields so prompts share cached prefixes. Up to 3.4× lower latency, about 32% lower cost. |
| 12 | Qu, Madden & Li, Optimal Prompt-Level Batching | VLDB'26 NOVAS workshop | vldb.org/2026/Workshops/VLDB-Workshops-2026/NOVAS/NOVAS26_23.pdf | read (main sections) | Fits latency ≈ β₀ + β₁N_in + β₂N_out with β₁ ≈ 0, so per-call overhead dominates. Optimal batch b* ≈ √(β₀/τ), about 8. Up to 14× lower latency. |
| 13 | SUPG; BARGAIN; FrugalGPT | PVLDB 2020; SIGMOD'26; TMLR 2024 | arxiv.org/abs/2004.00827 · arxiv.org/abs/2509.02896 · arxiv.org/abs/2305.05176 | search-summary | Proxy-and-oracle cascades with guarantees on recall, precision or accuracy. |
| 14 | Russo & Kraska, "Deep Research is the New Analytics System" | arXiv 2509.02751 (CIDR'26 submission) | arxiv.org/html/2509.02751 | read | The agent picks between its own reading and semantic operators with no described cost model. On one Kramabench query: CodeAgent $0.03 at 27.56% error, the optimized semantic-operator plan $1.17 at 0.02% error. |
| 15 | Supporting Our AI Overlords | CIDR 2026 | arxiv.org/abs/2509.00997 | search-summary | Argues agents' speculative queries will become the main database workload. |
| 16 | TAG | CIDR 2025 | arxiv.org/abs/2408.14717 | search-summary | Treats Text2SQL and RAG as special cases. Hand-written hybrid pipelines beat both. |
| 17 | Recursive Language Models; Chain of Code | arXiv 2512.24601; ICML 2024 | arxiv.org/abs/2512.24601 · arxiv.org/abs/2312.04474 | search-summary | Hybrid interpreter and LLM execution at the agent level, with no cost model. |
| 18 | Predicate Migration (Hellerstein & Stonebraker); Hellerstein TODS'98 | SIGMOD 1993; TODS 1998 | doi.org/10.1145/170035.170078 · doi.org/10.1145/292481.277627 | search-summary | Optimal placement of expensive predicates among joins. |
| 19 | Adaptive Ordering of Pipelined Stream Filters (Babu et al.) | SIGMOD 2004 | doi.org/10.1145/1007568.1007615 | search-summary | Adaptive filter ordering within a constant factor of optimal. |
| 20 | HEFT; scheduling on two resource types survey | TPDS 2002; arXiv 2019 | doi.org/10.1109/71.993206 · arxiv.org/abs/1909.11365 | search-summary | Scheduling over heterogeneous processors, including the CPU+GPU two-processor case. |
| 21 | Splitwise; MemGPT | ISCA 2024; arXiv 2023 | arxiv.org/abs/2311.18677 · arxiv.org/abs/2310.08560 | search-summary | Prefill is compute-heavy and decode is memory-heavy. MemGPT treats the context window as main memory. |
| 22 | Cognitive Offloading (Risko & Gilbert) | TiCS 20(9), 2016 | pubmed.ncbi.nlm.nih.gov/27542527 | search-summary | People offload when they believe it beats doing it internally, and that belief can be miscalibrated. |
| 23 | Optimal use of reminders (Gilbert, …, Tsai); intention-offloading review | JEP:General 2020; PBR 2023 | pubmed.ncbi.nlm.nih.gov/31448938 · pmc.ncbi.nlm.nih.gov/articles/PMC9971128 | search-summary | People set more reminders than optimal, driven by underconfidence in their memory. Metacognitive interventions shift the bias. |
| 24 | OTC ("Acting Less is Reasoning More") | NeurIPS 2025 | arxiv.org/abs/2504.14870 | search-summary | Calls tool overreliance "cognitive offloading". Up to 68.3% fewer tool calls. |
| 25 | SMART; When2Call | ACL Findings 2025; NAACL 2025 | arxiv.org/abs/2502.11435 · arxiv.org/abs/2504.18851 | search-summary | Tool overuse, and deciding when to call, ask or abstain. |
| 26 | When2Tool / Probe&Prefill | NeurIPS 2026 | arxiv.org/abs/2605.09252 | search-summary (abstract) | Whether a tool is needed is linearly decodable before generation (AUROC 0.89–0.96), and one benchmark axis is computational scale. 38% fewer calls for 1.7% accuracy loss. |
| 27 | SelfBudgeter | ICLR 2026 | arxiv.org/abs/2505.11274 | search-summary | The model predicts its own token budget before solving. |

## How the semantic-operator/DB community already frames this, and what they have NOT done

**How they frame it.** An LLM call is an expensive user-defined predicate. Cortex AISQL says outright that it adapts expensive-predicate placement: it orders by cost, decides whether to pull AI_FILTER above or push it below joins, and reorders at runtime because selectivity is unknown. Cascades with statistical guarantees are standard: LOTUS, AISQL, BARGAIN and BigQuery's distillation mode all use a cheap proxy and escalate uncertain rows. Abacus treats it as constrained multi-objective search over physical LLM implementations. The unit of cost varies:
- LLM-call count (LOTUS)
- average tokens per row (AISQL)
- sampled dollars and latency per operator (Abacus)
- a fitted latency model split into per-call overhead, prefill and decode (NOVAS)

**What they have not done:**
1. **In-context reading is never a costed alternative.** Per-row calls are the reference "gold" plan. Packing many rows into one prompt shows up only inside aggregation, top-k and join, or as a latency knob (NOVAS, DocETL, SEMA). Its accuracy cost is cited qualitatively ("lost in the middle"), and no optimizer models accuracy as a function of rows read. Russo & Kraska are closest, and their agent picks access paths with "no described cost model."
2. **Code is never an implementation of a semantic operator.** Abacus's search space is all LLM variants. The interpreter only appears as relational operators.
3. **Reasoning tokens are absent.** Neither cost model I read in full (AISQL, Abacus) models hidden reasoning tokens, and BigQuery's counter excludes them. NOVAS assumes output is short, which does not hold for reasoning models.
4. **Guarantees are relative to an LLM plan, not ground truth.** Nothing covers the in-context path.
5. **The optimizer is never the expensive processor.** In these systems the planner is cheap and separate. In an agent, the planner is the LLM, so its self-knowledge sets the plan.
6. **The ML papers have the cost backwards for this setting.** OTC, SMART and When2Tool count tool calls as the cost and treat internal reasoning as free, and they find overuse. Human reminder studies also find over-offloading. In your setting, reading in context is the expensive side, so the failure to look for is *under*-use of code. I found no source that measures it.

## The strongest unifying framing a paper could claim

Agent data processing is cost-based query optimization over two heterogeneous processors, where the planner is one of the processors. Each logical operator has up to three implementations:
- **Interpreter:** near-zero cost, exact on syntactic predicates, cannot evaluate semantic ones.
- **Per-item LLM:** latency ≈ β₀ + β₁N_in + β₂N_out per call (NOVAS), with cascades that come with guarantees.
- **In-context LLM:** one pass over n rows, with cost driven by n plus reasoning tokens, and accuracy a(n) that falls as n grows.

The objective is minimum expected cost subject to an accuracy floor, which is Abacus's constrained objective. From there:
- Predicate migration says to push exact interpreter filters below LLM operators.
- Cascade theory says when to escalate.
- HEFT and the two-resource scheduling literature give the scheduling theory.
- Splitwise and MemGPT motivate treating context as fast but expensive memory.

The new parts are in-context reading as an operator with an accuracy-decay curve, and the planner's calibration about its own a(n) and cost as a model parameter. That parameter maps directly onto Risko & Gilbert's metacognitive account of offloading, so miscalibration predicts a measurable, directional bias. Whether agents err the opposite way from humans is a hypothesis for you to test, not a finding.

## What would make database, systems and ML audiences all care

- **Database:** an operator-level cost and accuracy model for in-context reading, plugged into an Abacus- or LOTUS-style optimizer. Add a placement result in the spirit of predicate migration, and extend SUPG-style guarantees to the in-context and hybrid paths.
- **Systems:** fitted β₀/β₁/β₂ plus reasoning-token terms. Show how prefix caching and batching move the crossover point. Report latency, not just dollars.
- **ML:** show whether models can predict their own a(n) and cost before choosing a processor. Probes (When2Tool) and self-budgeting (SelfBudgeter) suggest the signal exists. Then measure which way miscalibration runs and train a policy to close the gap.
- **For all three:** accuracy-versus-cost crossover curves as data size grows, for in-context, code and hybrid, plus a predictive model that picks the processor correctly.

**Gaps in this search:**
- No source found for Amdahl's law.
- The compute-bound/memory-bound roofline labels are attributed to Splitwise and NOVAS, because I could not confirm them in Yuan et al.
- I did not search Kadavath-style "can I do this in my head" calibration.
- I dropped figures I could not confirm: a factor of 4 for Babu et al., 20× for SUPG, and 10M tokens for Recursive Language Models.
