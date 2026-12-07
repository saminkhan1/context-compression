# Wave 2: theory foundations (research agent output, 2026-12-07; sources unverified unless marked read)

I found and checked about 30 sources; the 22 that matter most are below. Many were checked from the arXiv abstract page only, and each row is labelled with how much I actually read. "read" means full text and applies only to Lanham et al. "read (part)" means the first ~100k characters of the full text (the two BAPO papers). "read (abstract)" means the abstract only. "search-summary" means search snippets only, so treat those details as unverified.

## Sources

| # | Title | Venue/date | URL | Basis | One line |
|---|---|---|---|---|---|
| 1 | Expressive Power of Transformers with CoT (Merrill & Sabharwal) | ICLR 2024 | arxiv.org/abs/2310.07923 | search-summary | Log-many CoT steps stay in L; linear steps recognize all regular languages; polynomial steps (generalized pre-norm) give exactly P. |
| 2 | A Little Depth Goes a Long Way (Merrill & Sabharwal) | arXiv 2025 | arxiv.org/abs/2503.03961 | read (abstract) | Log depth gives regular languages and graph connectivity; scaling depth is "more efficient than scaling width or chain-of-thought steps". |
| 3 | Towards Revealing the Mystery behind CoT (Feng et al.) | NeurIPS 2023 oral | arxiv.org/abs/2305.15408 | read (abstract) | Bounded-depth models can't do arithmetic or equations unless size grows super-polynomially; constant-size models can with CoT. |
| 4 | CoT Empowers Transformers to Solve Inherently Serial Problems (Li et al.) | ICLR 2024 | arxiv.org/abs/2402.12875 | read (abstract) | Constant depth and precision without CoT gives AC⁰; T CoT steps match boolean circuits of size T. |
| 5 | Ehrenfeucht–Haussler Rank and CoT (Barceló et al.) | ICML 2025 / JMLR 2026 | arxiv.org/abs/2501.12997 | search-summary | ℓ-fold composition needs exactly ℓ CoT steps; finding the k-th 1 needs k steps. |
| 6 | Representational Strengths and Limitations of Transformers (Sanford, Hsu, Telgarsky) | NeurIPS 2023 | arxiv.org/abs/2306.02896 | search-summary | Sparse averaging needs only log size; triple detection needs one layer to scale linearly with input. |
| 7 | Lost in Transmission (Schnabel et al., BAPO) | NeurIPS 2025 spotlight | arxiv.org/abs/2505.08140 | read (part) | Index (0,1), Equality and Disjointness (1,1) are easy; Majority, Match3, Reachability are hard. A (2,3)-BAPO-CoT simulates any space-bounded Turing machine. |
| 8 | BAPO Bounds on CoT Token Complexity (Tomlinson et al.) | ICML 2026 | arxiv.org/abs/2602.02909 | read (part) | Ω(n) CoT tokens for Majority and Match3, Ω(m) for Reachability. Upper bounds: O(n log n), O(n), O(n²). GPT-5.2 scales roughly linearly; capped budgets drop near chance. |
| 9 | When Can Transformers Count to n? (Yehudai et al.) | UAI 2026 | arxiv.org/abs/2407.15160 | search-summary | Exact counting is possible when embedding dimension ≥ vocabulary size; harder below that. |
| 10 | Language Models Need Inductive Biases to Count Inductively (Chang & Bisk) | ICLR 2025 | arxiv.org/abs/2405.20131 | read (abstract) | Transformers rely on positional embeddings to count at unseen lengths; traditional RNNs count easily. |
| 11 | Retrieval Heads (Wu et al.) | arXiv 2024 | arxiv.org/abs/2404.15574 | read (abstract) | Under 5% of heads do retrieval; pruning them breaks retrieval and hurts CoT. |
| 12 | Lost in the Middle (Liu et al.) | TACL 2024 | arxiv.org/abs/2307.03172 | search-summary | Accuracy is U-shaped in where the evidence sits. |
| 13 | Found in the Middle (Hsieh et al.) | ACL Findings 2024 | arxiv.org/abs/2406.16008 | search-summary | U-shaped positional attention bias drives the effect; subtracting it helps. |
| 14 | How Do LMs Understand Tables? (cell location) | arXiv Feb 2026 / NeurIPS 2026 | arxiv.org/abs/2602.08548 | read (abstract) | Pipeline: semantic binding → coordinate localization → extraction. Coordinates are found by counting delimiters; the same heads are reused for multi-cell tasks. |
| 15 | Large-Scale Counting via a System-2 Strategy (Hasani et al.) | arXiv Jan 2026 | arxiv.org/abs/2601.02989 | read (abstract) | Implicit counts build up across layers and lose precision with depth; splitting the list into parts plus an aggregation step helps. |
| 16 | Oolong | arXiv Nov 2025 | arxiv.org/abs/2511.02817 | search-summary | Long-context aggregation; the bottleneck is finding the relevant items, not classifying each one. |
| 17 | Scaling LLM Test-Time Compute Optimally (Snell et al.) | arXiv 2024 | arxiv.org/abs/2408.03314 | read (abstract) | Over 4× more efficient than best-of-N; can beat a 14× larger model; depends on prompt difficulty. |
| 18 | Do NOT Think That Much for 2+3=? (Chen et al.) | ICML 2025 | arxiv.org/abs/2412.21187 | search-summary | o1-like models use about 1,953% more tokens on trivial questions. |
| 19 | Illusion of Thinking (Shojaee et al.); rebuttal by Lawsen | NeurIPS 2025; arXiv 2025 | arxiv.org/abs/2506.06941 ; arxiv.org/abs/2506.09250 | search-summary | Accuracy collapses past a complexity threshold and thinking effort drops. The rebuttal blames output-token limits and unsolvable River Crossing instances. |
| 20 | Coconut (Hao et al.); Recurrent Depth (Geiping et al.) | arXiv 2024; arXiv 2025 | arxiv.org/abs/2412.06769 ; arxiv.org/abs/2502.05171 | read (abstract) | Coconut's latent thoughts hold several alternatives at once (breadth-first search). Geiping's 3.5B model iterated in latent space reaches compute equivalent to 50B. |
| 21 | Measuring Faithfulness in CoT (Lanham et al.); Let's Think Dot by Dot (Pfau et al.) | arXiv 2023; arXiv 2024 | arxiv.org/abs/2307.13702 ; arxiv.org/abs/2404.15758 | read; search-summary | Lanham: truncating changes the answer under 10% of the time on ARC and over 60% on AQuA; filler tokens don't help; faithfulness falls from 13B to 175B. Pfau: filler tokens solve 3SUM, but only within TC⁰. |
| 22 | When CoT is Necessary, Models Struggle to Evade Monitors (Emmons et al.) | arXiv Jul 2025 | arxiv.org/abs/2507.05246 | search-summary | Defines "CoT-as-computation" (the trace is a necessary part of the computation). Caveat from a METR replication: their "CoT" is prompted with reasoning mode off. |
| 23 | Faith and Fate (Dziri et al.) | NeurIPS 2023 | arxiv.org/abs/2305.18654 | search-summary | Early errors compound; GPT-4 gets 59% on 3×3-digit and 4% on 4×4-digit multiplication. |
| 24 | Illusion of Diminishing Returns (Sinha et al.) | ICLR 2026 | arxiv.org/abs/2509.09677 | search-summary | Per-step error rises as errors build up in the history (self-conditioning); thinking mitigates it. |
| 25 | Half-life of AI agents (Ord) | arXiv May 2025 | arxiv.org/abs/2505.05115 | search-summary | Proposed a constant hazard (T80 ≈ T50/3); a 2026 revision says hazards decline. |
| 26 | Within-task Hazards of AI Agents (Zhao) | arXiv Nov 2026 | arxiv.org/abs/2611.32415 | read (abstract) | End-of-task curves can't identify hazard shape; repeated runs and step-level outcomes can. |

## The theory a breakthrough paper should state

**Cost.** Model the trace as a BAPO-CoT: one forward pass carries only constant bandwidth, so cost = c₀ + c·S(op, n, k). S is the number of serial steps the operation's BAPO class forces; n is rows scanned and k is rows matched.

- **Keyed lookup is Index**, which needs one attended token ((0,1)-BAPO; source 7). The theory predicts S = O(1). That matches your flat ~50 tokens, which acts as an overhead intercept (compare the overthinking result, source 18).
- **Count is at least as hard as Majority.** My reduction: count the 1s, then compare with n/2. That gives a lower bound of Ω(n) tokens and an upper bound of O(n log n) (source 8). Your traces enumerating every row for counts fit this.
- **Filter, conjunction and max are not classified by BAPO.** My inference: each retrieved match is Index-like, and a running max needs only log|V| bits of prefix state. That predicts S ∝ k, which fits "lists only matching rows". This is unproven.
- **Cost should not depend on row width.** Bandwidth is counted in attended tokens, so unused columns shouldn't add serial steps. Width may still hurt accuracy, because cell coordinates are found by counting delimiters (source 14).

**Error.** Use a hazard h(t) per serial step and leave its shape open. A constant hazard gives P(success) = exp(−λS), which is smooth decay from the first row. Self-conditioning (source 24) gives a rising hazard. Ord's 2026 revision (source 25) gives a falling one. Zhao (source 26) shows the shape can only be identified from step-level outcomes, and a visible trace provides exactly those.

**Predictions you can test with visible traces:**
1. Tokens per touched row stay constant as n grows for filter and max, and grow either not at all or about log n for count. This tests O(n) against O(n log n).
2. Hold n fixed and vary k: filter and max cost scale with k; count cost does not.
3. Hold rows fixed and vary width: cost stays the same; accuracy may not.
4. A sharp knee near 800 rows contradicts a constant hazard over S. It points instead to a capacity limit: embedding dimension (source 9), accumulated depth (source 15), or retrieval or positional bias (sources 11–13).
5. Per-row errors follow the U-shaped position curve, and a step that comes after an injected error fails more often.
6. Faithfulness follows the BAPO class (sources 21–22). Lookups can be answered early, before the trace finishes. Counts need nearly the whole trace, so truncating or corrupting it changes the answer.
7. Interpreter crossover: the interpreter has a fixed cost and near-zero per-row hazard. The trace wins only while c·S(n) and the accumulated hazard stay below the tool's fixed overhead and failure rate.

## Open theoretical questions your data could settle

- **Is count's exhaustive scan necessary or a habit?** Retrieving each match is Index-easy, so a trace that counts only matches could cost O(k). Force a matches-only trace: if accuracy drops, exhaustive scanning is required for verification or recall; if not, it's a learned policy.
- **Is the O(n) vs O(n log n) gap for Majority-type operations real?** Tomlinson et al. conjecture O(n log n) is tight. Your tokens-per-row against log n is a direct empirical test.
- **Is the 800-row break caused by input length, trace length, or position?** Pad with irrelevant text, widen rows, and vary k, each separately.
- **What shape is the hazard?** Constant, rising, falling, or dependent on position. Step-level grading identifies it (source 26).
- **How do filter, conjunction and max classify formally under BAPO?** None is classified yet, and each is a candidate theorem.
- **Do latent or recurrent-depth models break the serial-token lower bound in practice?** The bound limits bits per emitted token, and continuous thoughts carry more bits per step (source 20).
