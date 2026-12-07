# Wave 3: applied math and physics transfer (research agent output, 2026-12-07; [D]=agent derivation, [C]=conjecture; sources unverified unless marked read)

I checked every formula below against exact computations, but **no Inkling data was analysed**, so none of this is a result about the model yet. Labels: **[D]** is my own derivation and **[C]** is a conjecture or analogy. No files were edited.

## Sources

| Title | Year | URL | Status |
|---|---|---|---|
| Kirkpatrick & Selman, Critical behavior in the satisfiability of random Boolean expressions (*Science* 264:1297) | 1994 | scilit.net/publications/af96a38ce7259bada0a6670b28164012 | search-summary |
| Monasson et al., Determining computational complexity from characteristic "phase transitions" (*Nature* 400:133) | 1999 | nature.com/articles/22055 | search-summary |
| Wilson, On the critical exponents of random k-SAT (ν ≥ 2) | 2002 | arxiv.org/abs/math/0005136 | search-summary |
| Bhattacharjee & Seno, A measure of data collapse for scaling | 2001 | arxiv.org/abs/cond-mat/0102515 | search-summary |
| Buckingham, On physically similar systems (*Phys. Rev.* 4:345) | 1914 | doi.org/10.1103/PhysRev.4.345 | search-summary |
| Landauer, Irreversibility and heat generation in the computing process | 1961 | (IBM J.; EPFL copy found) | search-summary |
| Bennett, Logical reversibility of computation | 1973 | cs.princeton.edu/courses/archive/fall06/cos576/papers/bennett73.html | search-summary |
| Barato & Seifert, Thermodynamic uncertainty relation for biomolecular processes (*PRL* 114:158101) | 2015 | arxiv.org/abs/1502.05944 | search-summary |
| Sagawa, Stochastic thermodynamics for autoregressive generative models (*PRX Intelligence*) | 2026 | arxiv.org/abs/2604.07867 | search-summary |
| Wald, Sequential tests of statistical hypotheses; Wald & Wolfowitz, optimality of the SPRT | 1945/48 | projecteuclid.org/euclid.aoms/1177730197 | search-summary |
| Lenstra, Shmoys & Tardos, unrelated parallel machines (2-approximation; no ratio below 3/2 unless P = NP) | 1990 | doi.org/10.1007/BF01585745 | search-summary |
| Kaplan et al., Scaling laws for neural language models | 2020 | arxiv.org/abs/2001.08361 | search-summary |
| Hoffmann et al. (Chinchilla) | 2022 | arxiv.org/abs/2203.15556 | search-summary |
| Bahri et al., Explaining neural scaling laws (*PNAS*) | 2024 | arxiv.org/abs/2102.06701 | search-summary |
| Snell et al., Scaling LLM test-time compute optimally | 2024 | arxiv.org/abs/2408.03314 | search-summary |
| Brown et al., Large Language Monkeys | 2024 | arxiv.org/abs/2407.21787 | search-summary |
| Muennighoff et al., s1 (budget forcing) | 2025 | arxiv.org/abs/2501.19393 | search-summary |
| Shojaee et al., The Illusion of Thinking (and the rebuttal 2506.09250) | 2025 | arxiv.org/abs/2506.06941 | search-summary |
| Lee, Che & Peng, How well do LLMs compress their own CoT? (token complexity) | 2025 | arxiv.org/abs/2503.01141 | **read** (abstract) |
| Tomlinson et al., BAPO bounds on CoT token complexity | 2026 | arxiv.org/abs/2602.02909 | **read** (abstract) |
| Ait Hou et al., List counting failures are not one phenomenon | 2026 | arxiv.org/abs/2609.22230 | **read** (abstract) |
| Chroma, Context rot | 2025 | research.trychroma.com/context-rot | search-summary |

Cited from memory and not retrieved: the local CLT (Lawler & Limic, *Random Walk*, 2010), Shannon's rate–distortion (1959), Fisher & Barber finite-size scaling (1972), and Fischer's LLTM item-response model (1973).

I found **no paper linking reasoning tokens to Landauer's principle**. Sagawa defines entropy production for autoregressive models as the KL divergence between forward and backward path measures. Its press release says the quantity does not convert to energy.

## Formalisms that transfer

**1. Signed-error random walks [D].** For count, false alarms happen independently on the N−k non-matching rows at rate p₊, and misses happen on the k matches at rate p₋.
- After Poissonization the error is Skellam: μ₊ = p₊(N−k), μ₋ = p₋k, mean μ₊−μ₋, variance μ₊+μ₋.
- Exact-match accuracy is **A = e^{−(μ₊+μ₋)} I₀(2√(μ₊μ₋))**. I checked this against exact binomial differences: it matches to 3–4 decimals for N from 100 to 3,200.
- **Unbiased slips** (μ₊ = μ₋ = λ/2): A = e^{−λ}I₀(λ), which tends to (2πλ)^{−1/2} by the local CLT. This is a power law with log–log slope −½.
- **Biased slips:** A ~ exp[−(√μ₊−√μ₋)²]/√(4π√(μ₊μ₋)), an exponential decay.
- **Pure omissions** (μ₊ = 0): A = e^{−p₋k}. This is the same curve as "any slip fails", so accuracy alone cannot separate them.
- Example at p = 0.005: from N = 800 to 3,200, the unbiased walk gives 0.21 → 0.10, while "any slip fails" gives 0.018 → ~0.
- For **sum**, the steps are row values, so the error is compound Poisson. Normalise by value scale.

*Prediction:* the slopes of mean(E) and Var(E) against N and k fix p₊ and p₋. Accuracy(N, k) then becomes a **zero-parameter prediction**. Further diagnostics:
- Var/|mean| = 1 means pure Poisson omissions; above 1 means burst or chunk skipping, which leaves atoms at multiples of the chunk's match count.
- Varying k at fixed N separates misses from false alarms.
- Ait Hou et al. found that error modes differ by model (undercounting, odd-to-even flips), so the fit should be per model.

**2. Finite-size scaling.** The scaling ansatz is A(x, L) = f((x − x_c)L^{1/ν}). Caution: a collapse onto N/N_c does **not** prove a phase transition. A constant hazard, A = e^{−N/N_c}, collapses perfectly and is a smooth crossover.
- A true transition needs a separate size variable L whose increase sharpens the curve in a control x.
- Candidates: x = semantic fraction s or match density k/N, with L = N.
- Test: do the curves for different L cross at one x_c, and does the width shrink as L^{−1/ν}? Score collapse quality with Bhattacharjee–Seno.
- Wilson proved ν ≥ 2 for k-SAT, showing earlier small-size exponent estimates were wrong. Small-N fits can mislead.

*Sharpness statistic [D]:* R = N₁₀/N₉₀, the ratio of sizes where accuracy is 10% and 90%. It is **21.9** for an exponential, **149** for an unbiased walk, and 21.9^{1/β} for a Weibull with shape β.

*Phase diagram [D]:* draw the cost-minimising regime (read, code or hybrid) on (ρN/C₀, s) axes. Boundaries are where costs are equal: the argmin switches discontinuously while each method's cost stays smooth, so they behave like first-order lines. A triple point sits where all three tie. The order parameter is the indicator of the optimal regime.

**3. Buckingham π [D].** The variables N, n, k, ρ, ε, C₀, F (file tokens) span two base units, rows and tokens, so five groups remain. This is plain nondimensionalisation, not new physics.
- Π₁ = ρn/C₀, the cost ratio of reading to code.
- Π₂ = εn, the expected slips, which plays the role of a Reynolds number.
- Π₃ = k/N, the match density.
- Π₄ = F/C₀, the file tokens relative to code overhead.
- q, the reuse count, is already dimensionless; so are the price ratio λ and the semantic fraction s.

Reasoning-only break-even is Π₁ = 1, giving **n\* = C₀/ρ ≈ 155–268 rows** with your numbers. With verifiable retries the condition becomes Π₁e^{Π₂} = 1. With q reuses, n\* = (C₀/q + c₁)/(λρ), where c₁ is the marginal code cost per reuse.

**4. Thermodynamics [C].** Landauer sets kT ln 2 per erased bit. Counting maps N flags to log₂(N+1) bits. But the table stays in context and the trace is append-only. That makes the trace **Bennett's history tape** (space of order the running time), not erasure. The defensible analogy is that tokens cost space, not heat.

Corollary [C]: if the model rewrites its running counter each row, ρ should rise with the digit count, as a step where the tokenizer starts a new digit group. Check how Inkling tokenises numbers first.

Barato–Seifert says Var/⟨J⟩² ≥ 2k_B/Σ, where Σ is total entropy production. Conjectured analog, testable with the truncation-at-B data: **B·Var(E)/k² ≥ const**.

**5. Renormalisation [D].** Blocking by b gives C(N) = (N/b)C(b) + C_merge(N/b). In the scaling regime the local slope d log C / d log N is constant (1 for count). A slope break flags a strategy change, such as the effort reduction Shojaee et al. report near their collapse.

With a Weibull hazard S(n) = exp[−(n/η)^β], blocked survival is exp(−N b^{β−1}/η^β). **Chunking helps if and only if β > 1.**

**6. Decision theory.**
- **SPRT:** among tests with the same error rates, it minimises the expected sample size [search-summary]. For existence questions, a scanner needs E[rows to first match] = (N+1)/(k+1) [D]. A flat ~50-token lookup is evidence of direct retrieval rather than scanning, if cost does not depend on where the target row sits.
- **Optimal stopping:** choose B\* where dA/dB = λ.
- **Rate–distortion:** the formal R(D) bound is vacuous here, because the answer is only log₂(N+1) bits. Use the empirical (B, A) frontier instead. Lee et al.'s per-question threshold model predicts A(B) = A_∞·P(τ ≤ B), with τ ≈ ρN.
- **Scheduling:** total token cost is not an R‖Cmax problem. Its fixed C₀ makes it a fixed-charge (facility-location) problem. R‖Cmax with the Lenstra–Shmoys–Tardos 2-approximation applies only to latency, setting p_{interp,j} = ∞ for semantic sub-tasks.
- **Reliability:** a series system with hazard ε gives e^{−εn}; Weibull β separates early errors from later degradation.
- **IRT:** the LLTM (difficulty as a weighted sum of features) fits b = Σ w_f·feature, with features log N, width, operator and s.

**7. Scaling laws.** Kaplan and Chinchilla fit training loss as power laws. Bahri et al. separate variance-limited from resolution-limited regimes. At test time, Brown et al. found coverage follows an exponentiated power law in samples. Tomlinson et al. prove Ω(n) CoT lower bounds for majority, triplet matching and reachability. That is adjacent support for a linear law; counting is not covered, and extending it to counting via majority is my unverified guess.

The proposed **data-size scaling law** is C(N) = c₀ + ρN for count and sum, c₀ + ρ′k for max, and a constant for lookup.

## Three experiments a physicist would insist on

1. **Two-variable data collapse.** Plot forced-answer accuracy against B/(ρ̂N) for every N. If the model reports a partial running count when cut off, the mean error should equal −k(1 − B/(ρN)) [D]. Fit each model's ε̂ on half the N values and predict the rest. A failed collapse falsifies the separable form.
2. **Shape of the signed-error distribution.** At each (N, k), measure mean, variance, Var/|mean|, skew and atoms; fit p₊ and p₋, then predict A(N) with no free parameters. From the trace, take the row of first divergence from the gold running count. A Kaplan–Meier estimate of that gives the survival curve directly; read off β and R.
3. **Dimensionless break-even.** For count and sum, put measured read and code costs on the (Π₁, Π₂) plane, plus s for the hybrid. The prediction is that boundaries for different widths, operators, and later different models, fall on one line such as Π₁e^{Π₂} = 1.

## The universal-law claim

**A(N, B) = 𝒜(εN) · Φ(B/ρN).** Here 𝒜 is the Skellam or Weibull family and Φ is a step-like distribution of per-question token complexity. All model-, width- and operator-dependence would enter only through the fitted constants ρ and ε.

**Falsified if:**
- the collapse fails across widths or operators after rescaling;
- R drifts with width (a different hazard shape, not just a different scale);
- read-versus-code boundaries for different conditions cross rather than coincide in the Π plane;
- ρ depends on N beyond what the tokenizer's digit grouping explains.

One caveat on terms: what you'd be showing is a *universal crossover*. Calling it a *phase transition* needs the L-sharpening test from item 2.
