# Research scan: where should an agent's computation live? (2026-12-07)

> Corrected against primary sources on 2026-12-07. `research/VERIFIED_CLAIMS.md` is binding for any paper text.

Three independent web-research passes cover frontier labs, product and harness companies, and academia. The
sources below are as the agents reported them. "read" means the agent fetched the page. Anything marked
search-summary must be re-verified before it is cited. This file records the field; it does not lock any design
choice.

## Convergent finding (all three passes)

**No one publishes a per-unit cost of in-context computation**: reasoning tokens or seconds per row or record
read. No one measures the read-vs-query crossover with accuracy, and no one measures whether models choose to
offload in line with their costs.
- **Labs** state principles and token totals.
- **Practitioners** report single-vendor token savings, mostly without accuracy.
- **Academia** has asymptotic bounds (BAPO-CoT) and black-box routers (TableRoute), with nothing connecting them.

## Frontier labs (principles shipped, numbers missing)

**Anthropic**
- Context should hold the "smallest set of high-signal tokens" (Effective context engineering, 2025-09-29).
- With code execution, "intermediate results stay in the execution environment by default." The headline is
  150k→2k tokens, 98.7%, a worked-example figure with no stated method (Code execution with MCP, 2025-11-04).
- Programmatic tool calling: −37% tokens; GAIA 46.5→51.2%. It is "less beneficial when" Claude "should see and reason about all
  intermediate results", which is the comprehension boundary, with no numbers (Advanced tool use, 2025-11-24).
- "Sorting a list via token generation is far more expensive than running a sorting algorithm" (Agent Skills,
  2025-10-16).
- Claude Code moved from RAG to grep (Seeing like an agent, 2026-04-10).
- Context cookbook: 96.3% of final context was file-read results (2026-03-20).

**OpenAI**
- "A common anti-pattern is packing all input directly into prompt context"; put spreadsheets in SQLite and query
  slices. This is the hybrid, as shipped, with no evaluation (Responses API computer environment, 2026-03-11).
- Codex truncates every tool output at 10,000 tokens: a config choice with no published evidence.
- o3 was trained with RL on "when to use tools", with no breakdown published.

**Google**
- Long-context docs recommend putting everything in up front and caching it (95% cache discount on Gemini 4).
  That is the opposite default to Anthropic and OpenAI.
- ADK treats large data as artifacts behind references (2025-12-04).
- Gemini 2.5 report: the Pokémon agent degraded beyond 100k tokens (anecdotal).

**Implied frontier-lab question:** where the breakpoint lies between "include it all" (Google) and "filter in code"
(Anthropic and OpenAI), as a function of rows touched and the need for comprehension.

## Product companies (patterns everywhere, evidence thin)

**Patterns**
- Truncation: Claude Code's Bash cap is 30k characters and its tool cap 25k tokens.
- Offload to a file plus a pointer (Cursor, Manus).
- Code execution (Anthropic, Cloudflare Code Mode, Pydantic, smolagents).
- Bash over semantic layers (Vercel).
- Sub-agents and compaction (Anthropic, Factory, Cognition, Amp).
- LLM operators inside query engines (Snowflake AI_FILTER).

**Numbers**
- Vercel, n=5: 80→100% success, 274.8→77.4 s.
- Cursor: −46.9% tokens.
- Cloudflare: about 99.9% fewer tokens, with no accuracy.
- Manus: 100:1 input-to-output tokens; cached vs uncached input differs 10×.

**Admitted gaps**
- Pydantic: the crossover "depends on task distribution", unmeasured.
- Anthropic: no benchmark for pre-loading vs retrieval at runtime.
- Zechner, 120 runs: MCP vs CLI "a wash".

## Academia

**BAPO-CoT** (Tomlinson et al., ICML 2026):
- proves, for constant-bandwidth BAPO-CoTs (a model of an LLM), Ω(n) CoT tokens for Majority and Match3ₙ and Ω(m) in edges for Reachability;
- Max, Equality and RightmostEven appear only in v2, Fig. 5, for GPT-5.2 only. Token use "plateaus" there; RightmostEven rises. Max is easy only under score-BAPO;
- gives plots only: no per-n tables and no fitted slopes. Claude is excluded because it does not expose reasoning-token counts, cannot disable reasoning, and has a 1024-token minimum budget;
- names "externalized computation" as future work (§8).

**TableRoute** (arXiv 2611.25853):
- oracle routing beats the best single route by 11.0 points (WTQ-L) and 7.9 (BirdQA);
- self-routing falls well below the oracle;
- Answer Selection (running two routes and choosing between them) costs 4.15× / 3.76× relative to one single-route baseline;
- capability-aware routing gains only +0.8/+1.1 over length-only routing (Table 18);
- the fix is external calibration, not self-knowledge.

**Kate et al.** (EACL 2026):
- with the schema in the prompt, code wins filtering and aggregation in 15/15 models;
- without the schema, Mixtral and Granite are exceptions, and reading wins extraction in 10/15;
- no token or cost measurement;
- the best EM is 83.2% (code + schema), not 77%.

**RLM** (arXiv 2512.24601):
- sub-calls take GPT-5 on OOLONG from 44.0 to 56.5 (v1/v2; v3 splits by depth), and OOLONG-Pairs F1 from <0.1 (0.04 in v1) to 58.0;
- Qwen3-Coder over-calls, while GPT-5 is conservative;
- compile-then-execute web agents put an LLM call in only about 2% of programs.

**Tool-integrated RL**: ReTool, SimpleTIR, OTC (up to −68.3% tool calls) and TableMind train tool-call *rates*,
not a cost-optimal policy.

**Chen et al.** (ICLR 2025): no method reliably steers models between code and text; inverse scaling in the choice.

**Faithfulness**: hint verbalization is 25–39%. Traces are "performative" on easy items (Reasoning Theater,
arXiv 2603.05488) and carry the computation when they are necessary (Emmons et al., arXiv 2507.05246).

## Candidate novel claims surfaced (not locked)

> **Status, 2026-12-07:** this was the pre-dev list. `FINDINGS.md` has the outcomes. Claim 2 is refined:
> linear cost is mostly an optional, salience-driven verification sweep (F3a/F3b), not enumeration that
> BAPO forces for every operator. Claim 5 is withdrawn: earlier sub-call runs never executed `llm()`
> (import bug), and valid reruns show per-item sub-calls cost about 4× and add label errors (F7).

1. Per-operation reasoning-token constants from visible traces.
2. Trace structure follows BAPO hardness: counting enumerates every row, while max and conjunctions list only
   matches. This would be the first empirical bridge between BAPO theory and trace content.
3. Enumeration is causally necessary for the answer (corruption or early-answer tests).
4. A predicted break-even point, and whether the model's own offload choices fall on it.
5. Under-use of LLM calls from code is a selection failure, not a capability gap: a forced hybrid fixes it.
6. Truncation-cap sensitivity for the 10k (Codex) and 25k (Claude Code) defaults.
7. KV-cache-aware accounting of read vs query.
