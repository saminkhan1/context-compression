# Wave 3: pure math and theoretical CS transfer (research agent output, 2026-12-07; derivations/conjectures as labelled; sources unverified unless marked read)

I verified the key sources this session. Below: what transfers rigorously, where the transfer fails, a stochastic model you can fit, and one theorem we could prove ourselves.

## Sources

| Title | Year | URL | Status |
|---|---|---|---|
| Schnabel et al., *Lost in Transmission* (BAPO) | 2025 | arxiv.org/abs/2505.08140 | read |
| Tomlinson et al., *BAPO Bounds on CoT Token Complexity* | 2026 | arxiv.org/abs/2602.02909 | read |
| Feige, Raghavan, Peleg, Upfal, *Computing with Noisy Information* | 1994 | cs.brown.edu/people/eupfal/papers/SICOMP23FRPU.pdf | search-summary |
| Gu, Li, Xu, *Tight Bounds for Noisy Computation of High-Influence Functions, Connectivity, and Threshold* | 2025 | arxiv.org/abs/2502.04632 | read |
| Zhu et al., *Noisy Computing of the OR and MAX Functions* | 2023 | arxiv.org/abs/2309.03986 | search-summary |
| Wang, Ghaddar, Zhu, Wang, *Noisy Computing of the Threshold Function* | 2024 | arxiv.org/abs/2403.07227 | search-summary |
| Evans & Schulman, *Signal Propagation and Noisy Circuits* | 1999 | authors.library.caltech.edu/records/mcye7-j6k13 | read (formulas lost in text extraction) |
| Amiri Bavandpour, Huang, Rofin, Hahn, *Lower Bounds for CoT in Hard-Attention Transformers* | 2025 | arxiv.org/abs/2502.02393 | read |
| Barceló, Kozachinskiy, Steifer, *Ehrenfeucht–Haussler Rank and CoT* | 2025 | arxiv.org/abs/2501.12997 | search-summary |
| Merrill & Sabharwal, *Expressive Power of Transformers with CoT* | 2024 | arxiv.org/abs/2310.07923 | search-summary |
| Nelson & Yu, *Optimal Bounds for Approximate Counting* | 2022 | arxiv.org/abs/2010.02116 | search-summary |
| Ben-Or & Hassidim, *Noisy Binary Search* | 2008 | arxiv.org/abs/quant-ph/0703231 | search-summary |
| Young, *Optimum Checkpoint Interval* | 1974 | doi.org/10.1145/361147.361115 | search-summary |
| Wu et al., *When More is Less* (CoT length) | 2025 | arxiv.org/abs/2502.07266 | search-summary |
| Yehudai et al., *When Can Transformers Count to n?* | 2024/26 | arxiv.org/abs/2407.15160 | search-summary |
| Altabaa et al., *CoT Information* | 2025 | arxiv.org/abs/2505.15927 | search-summary |

I did not check these this session, and they have no URL: Majority ∉ AC0 (Furst–Saxe–Sipser; Ajtai; Håstad), log-precision transformers ⊆ TC0 (Merrill–Sabharwal 2023), the AMS frequency-moment bounds, the Index/Disjointness lower bounds, and Gács–Gál's noisy-circuit bounds.

## Theorems that transfer

**T1. Noisy queries (Gu–Li–Xu Thms 1.3–1.4; Zhu et al.).**
- Statement: each query is flipped independently with probability p, queries are adaptive, and repeating a query gives fresh noise. Let D = D_KL(p‖1−p) = (1−2p)·log((1−p)/p). For error δ = o(1):
  - OR and MAX need (1±o(1))·n·log(1/δ)/D queries.
  - k-Threshold needs (1±o(1))·n·log(min{k, n−k+1}/δ)/D.
  - Exact Counting needs (1±o(1))·n·log((min{|a|₁, n−|a|₁}+1)/δ)/D.
  - Any function with total influence Ω(n) needs Θ(n log n). Parity is one such function, so exact count, which determines parity, needs Θ(n log n).
- Mapping: one row read in the trace is one noisy query. "Re-counting" is repeating queries.
- Predictions:
  - Holding accuracy fixed as n grows, max needs O(1) re-reads per row, while exact count needs log(min(k, n−k)) re-reads per row.
  - Observed tokens per row are constant, so count accuracy should fall while max accuracy stays flat.
  - The bound's dependence on min(k, n−k) is the theorem. Inverting it to "at a fixed per-row budget, error grows with k rather than n" is a **conjecture**: the theorem assumes adaptivity and fresh noise, and an LLM re-reading the same row may repeat the same error.
  - The discriminating experiment: vary k at fixed n, then vary n at fixed k.

**T2. Noisy circuits (Evans–Schulman 1999).**
- Statement, in words: circuits built from independently failing k-input gates need a multiplicative increase in depth to compute reliably a function that depends on n inputs. Above a noise threshold, which a secondary source gives as ε ≥ (1−1/√k)/2, no reliable computation of functions with arbitrarily many inputs is possible.
- Reischuk–Schmeltz, as quoted in Gu–Li–Xu: non-adaptive noisy query algorithms need Ω(s(f)·log s(f)) queries, where s is sensitivity.
- Mapping: a serial trace is a deep, narrow circuit.
- Prediction: without error correction, serial counting cannot stay reliable as n grows. Self-correction is the "correction level".
- This transfer is qualitative only, because the trace is not a fixed-fan-in Boolean circuit.

**T3. Certificates.**
- Statement: on any input, the set of rows a deterministic decision tree queries is a certificate, so D(f) ≥ C(f). The minimum number of rows a verifier must check equals certificate complexity (nondeterministic query complexity).
- Values, in the row-query model:

| Task | Certificate size |
|---|---|
| Exact count | n (sensitivity n) |
| k-Threshold | k for "yes"; n−k+1 for "no" |
| OR | 1 for "yes"; n for "no" |
| Max | n (the witness row plus all others shown ≤ v) |
| Keyed lookup | 1 (plus key uniqueness) |

- **Negative result:** classical certificates do **not** explain why max lists only matching rows while count lists all; both have size n.
- Augmented model: suppose the forward pass supplies a one-shot "no other row satisfies P" check, an AC0 primitive. Then certificates become k+1 for count, 2 for max, 2 for count2 and 1 for lookup.
- That fits max and count2, but it **predicts that single-condition count also lists only matches, which your data contradict**. Treat this as a test, not as explained.

**T4. Circuit and CoT expressivity.**
- Classes:
  - Lookup, OR, max and filtered max over O(log n)-bit values are in AC0. For max: x_i is the max iff x_i ≥ x_j for all j, and comparison is in AC0.
  - Count, sum, threshold and count2 are in TC0 but not AC0.
- Lower bounds:
  - Amiri Bavandpour Thm 4.2: any unique-hard-attention (UHAT) CoT for Parity has length Ω(N). This is tight, and their lower bounds are stated to be robust to unbounded CoT alphabets.
  - Barceló et al.: for single-layer hard attention, finding the k-th 1 needs k CoT steps.
  - Tomlinson Thm 4.1: a constant-bandwidth BAPO-CoT for Majority needs Ω(n) tokens. Their Thm 5.6 upper bound is Θ(n log n) with a binary alphabet.
  - Schnabel: Index is a (0,1)-BAPO, i.e. easy. Majority needs Θ(log n) prefix bandwidth.
- Prediction: lookup and max need O(1) CoT; count and sum need Ω(n). The flat ~50-token lookup matches "Index is BAPO-easy".

**T5. Streaming and communication.**
- A CoT is **not** a one-pass stream: every step can re-attend to the whole input. Index and Disjointness bounds apply only through a bandwidth interface like BAPO's.
- Space bounds limit *state size*, not trace length:
  - Exact counting needs log₂(n+1) bits, which matches Majority's Θ(log n) prefix bandwidth.
  - Approximate counting needs Θ(log log n + log(1/ε) + log log(1/δ)) bits (Nelson–Yu).
- Thinking overhead at n = 800, with the observed trace at 5.6–9.7 tok/row = 4,480–7,760 tokens. Each line is a different denominator:

| Floor | Value | Overhead |
|---|---|---|
| Answer only: log₂801 = 9.65 bits ≈ 1 token (assuming \|V\| ≈ 2¹⁷) | 1 token | ≈ 4,500–7,800× |
| All row match bits: n·H(q)/log₂\|V\| at q = ½ | 47 tokens | ≈ 95–165× |
| One state-update token per row (the Ω(n) bounds with constant 1) | 800 tokens | 5.6–9.7× |

  - Tomlinson's binary-alphabet construction would use 800·log₂800 ≈ 7,715 tokens, which lands inside the observed range. Treat that as coincidence: with a large alphabet the log factor should not matter.

## A candidate formal model

**Setup.** n rows, k matches. A parallel filter stage acts on all rows: false inclusion at rate α per non-match, omission at rate β per match. A serial stage acts on each listed row: c tokens per row, a +1 slip at rate d, a −1 slip at rate o, and self-correction with probability s, giving thinned rates d′ = d(1−s) and o′ = o(1−s). All events are independent; the **overdispersion check** is that Var(E)/n should not depend on n.

**Count and count2.**
- Signed error E is a sum of independent ±1 events. Write A for the expected number of +1 events and B for −1 events:
  - Count2: A = α(n−k) + d′(k + α(n−k)) and B = βk + o′k.
  - Count, which enumerates every row: d′n and o′n are added in directly.
- Mean is A − B and variance ≈ A + B.
- **Accuracy** for homogeneous per-row rates a and b (a derivation, by exponential tilting plus a local limit theorem):
  - P(E=0) ≈ e^{−(a+b)n} while (a+b)n ≪ 1.
  - Asymptotically, P(E=0) ~ ρⁿ/√(2πn·σ²), with ρ = 1 − (√a − √b)² and σ² = 2√(ab)/ρ.
  - Prediction: log-accuracy against n bends from slope (a+b) to slope (√a − √b)², and **mean and variance of E identify a and b, so the exact-match curve is predicted with no free parameters**.
- Tokens: count costs c·n; count2 costs c₀ + c·(k + α(n−k)).
- Test: at fixed k, adding non-matches barely raises tokens but shifts bias up, linearly in α(n−k).

**Sum.** The same structure, but each error has magnitude ±v_i (omitting or duplicating row i) or ±10^j (carry errors). Prediction: errors equal a specific row's value or a power of ten.

**Max (lists matches).**
- Under pure omission, P(correct) = 1 − β, independent of n. When wrong, the signed error is ≤ 0. For i.i.d. Uniform[0, R] values, E[X₍₁₎ − X₍₂₎] = R/(k+1), so E[error] ≈ −βR/(k+1).
- If comparison noise p dominates, a sequential scan loses the max with probability ≈ pk/2. That grows linearly in k and is still negative.
- So the shape of max accuracy against k separates the two mechanisms.

**Lookup.** Tokens ≈ T₀ ≈ 50. Model (not a theorem): softmax with key margin Δ against n−1 distractors gives P(fail) ≈ (n−1)e^{−Δ}/(1 + (n−1)e^{−Δ}). Accuracy is logistic in log n.

**Truncation at budget B.** This follows from prefix certificates: a prefix proves count ≥ partial and max ≥ partial.
- Count: the forced answer is the running count, so E ≈ −q(n − B/c), a linear progress meter, and accuracy stays ≈ 0 until B ≈ cn.
- Max: P(correct) ≈ min(1, B/(ck)), an anytime algorithm.
- Lookup: a step at B ≈ T₀.

**Chunking (my derivation, adapting Young's √(2δM)).**
- Assume errors are detected at checkpoints and the block is recounted. Tokens per row are c + h/b + εcb.
- Optimum: b\* = √(h/(εc)), with overhead 2√(hεc).
- Example: h = 10, ε = 10⁻³, c = 7 gives b\* ≈ 38 rows and +0.53 tok/row.
- Without detection there is no interior optimum unless per-item error ε(b) rises with b (the subitizing case). Then b\* minimizes −log(1−e(b))/b.

## Strongest theorem we could prove ourselves

**Theorem (UHAT separation).**
- (i) Lookup, max and filtered max have UHAT-CoT length O(1). The construction is mine to prove: one head whose score is the value, or the key-equality score, with a large penalty on non-matches. It needs the caveats of single-token values and tie-breaking.
- (ii) Exact count, sum and count2 need Ω(n). Proof by reduction: a count-CoT plus one step that maps the count token to its low bit gives a Parity CoT. Amiri Bavandpour Thm 4.2 then applies, and their stated robustness to unbounded alphabets covers the count tokens. Sum over 0/1 values is count; count2 reduces to count by fixing the second condition true.
- Corollary: listing matching rows for max is behavioral overhead, not a necessity.
- Test: forced answers at B ≈ 0 should keep max accuracy and destroy count accuracy.

**Refinement (conjecture, with a proof route).** Counting with at most k matches needs Ω(min(k, n−k)) steps. Route: embed Parity on k free positions with the rest padded, assuming their random-restriction proof survives the padding. Barceló's k-th-occurrence bound supports it.
- If true, count2's ∝k traces are *necessary*.
- Single-condition count enumerating all n rows would then be measurable excess: observed/necessary = n/min(k, n−k).

The fallback contribution is the noise-model results above (identifiability, the accuracy asymptotics, and the truncation curves). They are elementary and fully provable.
