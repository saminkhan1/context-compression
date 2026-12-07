# Wave 2: Oct-Dec 2026 developments (research agent output, 2026-12-07; unverified unless marked read)

I found about 14 relevant items dated October to December 2026. Several come close to a paper on per-operation offloading, but none does exactly that. The nearest are Net-Reason, TableRouter and TallyMem, each covering part of it. "Read (abstract)" means I read the arXiv abstract page through a summarizer. "Read (HTML)" means I checked the full text for specific questions.

| Title | Date | URL | Basis | Relevance |
|---|---|---|---|---|
| Language Model Harnesses can be Compositional Generalizers (Zhang, Chakraborty, Khattab) | Nov 20 | arxiv.org/abs/2611.28298 | read (abstract) | RLM follow-up by the RLM authors (Zhang, Khattab), newer than the known ones. An RL-trained RLM-27B handles tasks 2–64× longer than it was trained on, beats Qwen3.8-27B by 26.9%, and uses about 2× fewer tokens. |
| Trained Agentic Context Management | Oct 1 | arxiv.org/abs/2610.02404 | read (abstract) | Two tools only: the model calls itself, or reads a token range. An 8K-context Qwen3.6-35B matches GPT-5.4 at 1M on OOLONG-synth for documents over about 40K tokens. |
| When Agent Memory Needs to Compute (TallyMem) | Oct 14 | arxiv.org/abs/2610.19474 | read (HTML, partly truncated) | Reading in context gets the same count right 100% of the time at 14 events but 80% at 53. Executed aggregation adds +13.8 exact match. Accuracy only: the cost appendix was cut off. The biggest error class is wrong event specifications. |
| TableRouter (a different paper from TableRoute) | Nov 24 | arxiv.org/abs/2611.32006 | read (HTML) | Rule-based routing per query: compute statistics over the full table, or retrieve rows. Supplying computed statistics adds up to +40 points even when every answer row is present. It reports estimated FLOPs, not reasoning tokens, and the LLM writes no code. Models are small (7–9B) and non-thinking. |
| Net-Reason | Nov 29 | arxiv.org/abs/2611.39927 | read (HTML; figures not seen) | Cost broken down by question category. Reasoning adds +13–42 points at 2–15× the output tokens. Aggregation and multi-row questions take 1.5–2.5× more tokens. Python agents (ReAct, Plan-Execute-Verify) cost 1.5–40× more tokens and gain most on aggregation. Tables are tiny (about 14 rows). |
| Context Has a Price | Nov 17 | arxiv.org/abs/2611.22238 | read (abstract) | With cache reads at 0.1× the input price, retrieved code raises cost 33–42%, and deleting old observations raises it 38–116%. Agents make up for shorter prompts by taking more steps. |
| Cache Engineering for Agents; Contexture | Oct 20; Nov 19–20 | arxiv.org/abs/2610.28577, /2611.26980 | read (abstract) | KV-level eviction instead of rewriting history: −27.7% cost and +1.7 points over summarization. About 64% of final-history tokens are tool outputs that later ones supersede. |
| How Do AI Agents Waste Your Money? | Nov 4 | arxiv.org/abs/2611.07238 | read (abstract) | 41–46% of reasoning can be pruned with performance largely preserved. Waste varies more by task and harness than by model. Turning reasoning off makes tool calls more wasteful. |
| The Value of Thinking (zero-or-T); CARE-PO | Nov 12; Nov 9 | arxiv.org/abs/2611.16961, /2611.12125 | read (abstract) | The first calls reasoning only when its expected gain beats a per-request price (−80% tokens on MiniWoB). The second prices tool calls against a fixed budget. |
| OCTOPUS; UniBays; When Plans Change Answers | Oct 23; Dec 2; Oct 6 | arxiv.org/abs/2610.32586, /2612.02918, /2610.08089 | read (abstract) | Semantic-operator work on SemBench. OCTOPUS stores LLM judgments as relational data and sends 10–108× fewer rows to the model. UniBays filters with relational operators before calling the LLM: 3.2–7.9× cheaper than LOTUS and Palimpzest. |
| PEEK: Context Map as an Orientation Cache (Gu, Zhang, Khattab, Madden) | NeurIPS 2026 poster, Dec 11 (preprint date unknown; track not stated) | neurips.cc/virtual/2026/loc/atlanta/poster/154336 | read (NeurIPS page) | A fixed-size context map reused across runs: +6.3–34% on long-context aggregation at 1.7–5.8× lower cost than ACE. |
| Claude Code Code Mode | Nov 12 (v2.1.323) | code.claude.com/docs/en/code-mode | read (docs + changelog) | Experimental mode: Claude writes JavaScript that calls its tools and returns only what it needs to read. PreToolUse hooks still fire for each call made from the code. Separately, Dec 1: auto-compact now starts near 400K on 1M-context models. |
| Anthropic pricing page | current as of Dec 7 (Fable 5.2 launched Nov 9) | platform.claude.com/docs/en/about-claude/pricing | read | Full 1M context at flat rates on 4.6+ models. Cache hits cost 0.025× input on Fable 5.1/5.2 and 0.05× on Opus/Sonnet 5.5. Haiku 5.5 costs 5× more above 100K tokens. Output costs 5× input. |
| OpenAI API changelog | Oct 20, Oct 30, Nov 17 | developers.openai.com/changelog | read (summarized) | 12-hour prompt caching (writes cost 2.5× input). Agents API compaction runs in the background by default and may use more tokens. GPT-6.2 changes how reasoning is kept when a conversation prefix is edited. Batch windows priced 30–40% below standard. |
| Anthropic, "The components of agent memory"; Gemini 4 Neon | Nov 6; Nov 18 | anthropic.com/engineering (post URL returned 404); secondary press | search-summary | The memory post's date is confirmed from Anthropic's engineering index only. Gemini 4 Neon: flat pricing across 1M, thinking tokens billed, four thinking levels (secondary sources only). |

**Coverage:**
- **No relevant October–December posts found:** DeepMind, Meta, Mistral, xAI, DeepSeek, Qwen, Thinking Machines and Cursor.
- **Before the window:** Inkling (July), MCP spec 2026-07-28 (no November revision; next is due March 2027), Opus 5.5 (Sep 22) and OpenAI DevDay (Sep 29).
- **Reasoning-token pricing:** no primary source shows a change.
- **Not exhaustive:** my arXiv listing pages were cut off at 100K characters.

## What changed in late 2026

- **Code inside the loop went mainstream.** Claude Code's Code Mode turns "code filters, model reads a slice" into a default harness pattern, and Codex already ships a hosted shell.
- **Offloading is becoming trained, not prompted.** The RLM authors' follow-up and Trained Agentic Context Management both learn how to break a long task into calls.
- **Context cost is now mostly a caching question.** With cache hits at 0.025–0.05× on frontier models, re-reading a stable prefix is nearly free. Output and reasoning tokens dominate the bill, and edits that break the cache are the costly part. Both Context Has a Price and Cache Engineering show this.
- **Measuring per-category cost on tables has started.** Net-Reason and TableRouter both do it, and TallyMem shows reading in context degrading as the number of events grows.
- **Semantic-operator systems treat LLM calls as the costly last resort.** OCTOPUS and UniBays run relational filtering first and reuse cached judgments.

## What threatens or pre-empts a paper on per-operation offloading

- **Hybrid read-query is now taken as a basic claim.** TableRouter already shows that precomputed statistics beat raw rows even when the data fits, and TableRoute (already known) routes by table size. Any novelty has to come from:
  - frontier thinking models;
  - LLM-written code;
  - dollar or reasoning-token accounting.

  TableRouter has none of these: it uses fixed rules, small non-thinking models and FLOP estimates.
- **Net-Reason is closest to "reasoning cost by operation type."** It reports tokens and accuracy per category for reading versus Python agents. Its limits leave room:
  - tiny tables (about 14 rows), so no scaling with table size;
  - open models of 32B or less;
  - G-Eval grading;
  - no hybrid arm;
  - per-category numbers only in figures.
- **"Token savings equal cost savings" is now refuted for agents that use prompt caching.** Context Has a Price shows this. Any claim of savings must price uncached input, cached input and output separately, and must count extra steps.
- **TallyMem pre-empts the narrow claim that "counting needs execution."** Its comparison reports accuracy only, though.

## What new opportunities they open

- **A dollar break-even model per operation.** Use reasoning output tokens, cache multipliers (0.025× to 0.1×), and long-context price tiers (Haiku 5.5 above 100K). As far as I found, nobody has published curves for reading versus code versus hybrid across operation type and data size under real 2026 prices.
- **Code Mode as a realistic hybrid arm** and as an ecological test. One practical point for this repo: in Code Mode, PreToolUse hooks receive commands built by the code, such as `cd 'app' && git push`. That is worth checking against `hook.py`'s Bash rewrite logic.
- **External benchmarks to reuse:** Net-Reason, TableRouter's benchmarks, OOLONG-synth and AMA-Bench.
- **A baseline for "when to think":** zero-or-T routing (The Value of Thinking).
- **Evidence for caching-friendly design.** Contexture finds most late-history tokens are superseded tool outputs, and Cache Engineering favours dropping KV entries over rewriting history. Both support a design that keeps prefixes stable and moves data to sidecar files, rather than editing history.
