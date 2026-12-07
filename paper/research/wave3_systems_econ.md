# Wave 3: systems and economics transfer (research agent output, 2026-12-07; unverified unless marked read)

I found transferable formal models in all six fields. Only four sources were read in full; the rest come from search summaries and are labelled that way. The decision theory at the end is my own construction on top of the published equations, not a result from the literature.

## Sources

| Title | Year | URL | Basis |
|---|---|---|---|
| Lieder & Griffiths, Resource-rational analysis (BBS 43:e1) | 2020 | https://cocosci.princeton.edu/papers/liederresource.pdf | **read** (Eq. 3/4) |
| De Sabbata et al., Rational Metareasoning for LLMs | 2024 | https://arxiv.org/html/2410.05563v3 | **read** |
| How tiered compilation works in OpenJDK (Microsoft) | 2023 | https://devblogs.microsoft.com/java/how-tiered-compilation-works-in-openjdk/ | **read** |
| HEFT (Wikipedia; Topcuoglu, Hariri & Wu, IEEE TPDS 13(3)) | 2002 | https://en.wikipedia.org/wiki/Heterogeneous_earliest_finish_time | **read** |
| Russell & Wefald, rational metareasoning | 1991 | https://aima.eecs.berkeley.edu/~russell/papers/mitecs-metareasoning.pdf | search-summary |
| Gershman, Horvitz & Tenenbaum, Computational rationality (Science 349) | 2015 | https://erichorvitz.com/computational_rationality_science_349_6245.htm | search-summary |
| Horvitz, Beliefs and actions under computational resource constraints | 1987 | https://arxiv.org/pdf/1304.2759 | search-summary |
| Lieder & Griffiths, Strategy selection as rational metareasoning (Psych Rev) | 2017 | https://is.mpg.de/publications/lieder2017strategy | search-summary |
| Williams, Waterman & Patterson, Roofline (CACM 52:4) | 2009 | https://www2.eecs.berkeley.edu/Pubs/TechRpts/2008/EECS-2008-134.html | search-summary |
| Amdahl, Validity of the single processor approach | 1967 | https://jeewhanchoi.github.io/uocis531f23/Amdahl.pdf | search-summary |
| Gustafson, Reevaluating Amdahl's law | 1988 | https://users.cs.utah.edu/~hari/teaching/paralg/Gustafson88.pdf | search-summary |
| Gregg & Hazelwood, Where is the data? (ISPASS) | 2011 | https://web.stanford.edu/~cgregg/chris-gregg/pubs/WhereIsTheData.pdf | search-summary |
| Augonnet et al., StarPU (Euro-Par) | 2009 | https://www.doi.org/10.1007/978-3-642-03869-3_80 | search-summary |
| Hölzle, Adaptive Optimization for Self (thesis) | 1994 | https://bibliography.selflanguage.org/urs-thesis.html | search-summary |
| Ski rental / Karlin et al. | — | https://en.wikipedia.org/wiki/Ski_rental_problem | search-summary |
| Hellerstein & Stonebraker, Predicate Migration (SIGMOD) | 1993 | https://vldb.org/dblp/db/conf/sigmod/HellersteinS93.html | search-summary |
| VLDB paper restating the rank rule | 2016 | https://pi3.informatik.uni-mannheim.de/~moer/Publications/vldb16_bxp_conj.pdf | search-summary |
| Avnur & Hellerstein, Eddies (SIGMOD) | 2000 | https://dsf.berkeley.edu/cs286/papers/eddies-sigmod2000.pdf | search-summary |
| Coase, The Nature of the Firm (Economica) | 1937 | https://www.cambridge.org/core/books/economic-nature-of-the-firm/nature-of-the-firm/FF19EEB012CA211AB92FCDBB9ACC9F9D | search-summary |
| Tadelis & Williamson, Transaction cost economics | — | https://escholarship.org/content/qt3gs768k8/qt3gs768k8.pdf | search-summary |
| Dixit & Pindyck, Investment under Uncertainty | 1994 | https://press.princeton.edu/node/27002 | search-summary |
| Anthropic prompt-caching docs / pricing | 2026 | https://platform.claude.com/docs/en/build-with-claude/prompt-caching | search-summary |
| von Neumann, Probabilistic Logics (Automata Studies) | 1956 | https://static.ias.edu/pitp/archive/2012files/Probabilistic_Logics.pdf | search-summary |
| Mittal, Survey of approximate computing (ACM CSUR 48:4) | 2016 | https://www.osti.gov/biblio/1286958 | search-summary |

## Formal models that transfer

**1. Accelerator offload.**
- **Rule:** offload when the fixed cost plus the device's per-item cost beats the host cost: T_launch + T_xfer + W/P_dev < W/P_host. The minimum profitable size is W* = (T_launch + T_xfer)/(1/P_host − 1/P_dev). Gregg & Hazelwood report that counting data transfer makes kernels take 2–50x longer than GPU compute alone.
- **Throughput bounds:** Roofline caps attainable performance at min(peak compute, bandwidth × operational intensity). Amdahl caps speedup at 1/((1−p) + p/s). Amdahl's 1967 paper has no equation; the formula is a later formalization. Gustafson's scaled speedup is N + (1−N)s.
- **Scheduling:** HEFT ranks tasks by upward rank, rank_u(i) = w̄_i + max over successors j of (c̄_ij + rank_u(j)), then places each task on the worker with the earliest finish time. StarPU's schedulers use auto-tuned per-task performance models that cover both compute and transfer.
- **Mapping:** code is the accelerator, with fixed overhead F and near-zero cost per row. Reading is the host, with cost c_r per row. The semantic fraction σ plays Amdahl's serial fraction: the part code cannot speed up. Roofline is only an analogy (a throughput bound, not a break-even). Its closest reading: context window = memory, reasoning = compute.
- **Prediction:** for purely structured questions there is a row count n* below which reading wins. Code-only accuracy plateaus at the ceiling set by σ.

**2. JIT tiering.**
- **Rule (HotSpot):** promote a method when I > T_inv·s, or when I > T_min·s and I + B > T_comp·s. I is the invocation count and B the backedge (loop) count. Defaults are 200/100/2,000 for tier 3 and 5,000/600/15,000 for tier 4; the article gives no JDK version.
- **Theory:** this is ski rental. The deterministic break-even strategy keeps paying the per-use cost until the total equals the one-time cost, then pays the one-time cost. It is 2-competitive. Secondary sources attribute this to Karlin et al.; I did not confirm which paper.
- **Mapping:** keep reading until cumulative reading cost reaches F, then write the script. Each later question then costs only the small execution cost f.
- **Prediction:** with k reuses the break-even moves to n*(k) = (F/k + f)/c_r. When k is not known in advance, a counter-based agent loses at most 2x against an oracle.

**3. Expensive predicates.**
- **Rule:** order independent filter predicates by ascending rank = (selectivity − 1)/(cost per tuple). This wording is from the 2016 VLDB restatement. It is optimal only when predicates are independent (the adjacent-interchange property).
- **Adaptive version:** Eddies route each tuple through operators adaptively, learning selectivity and cost while the query runs.
- **Mapping:** hybrid is rank ordering. The exact predicate is cheap and selective, so code applies it first. The model then evaluates the semantic predicate on only the m survivors.
- **Prediction:** hybrid beats reading whenever m ≪ n. Order matters for accuracy as well as cost, because the model's error grows with what it reads.

**4. Economics.**
- **Coase and Williamson:** an activity is done in-house when internal coordination is cheaper than market transaction cost. In Williamson's version, governance is matched to asset specificity, uncertainty and frequency.
- **Mapping:**
  - Code is a complete contract. Free-text semantics cannot be specified fully, so σ measures how incomplete that contract is.
  - Frequency maps to k.
  - Asset specificity is how question-specific the script is, which caps k.
  - Uncertainty about the schema raises the cost of writing the contract.
- **Real options:** writing code is a partly irreversible investment F, and waiting for information has option value. The analogue here is a cheap probe (counting rows, counting matches) that reveals n and m before committing.
- **Cache pricing:** in the docs, a 5-minute cache write is 1.25x base input, a 1-hour write is 2x, and a read is 0.1x. Some newer models list lower read multipliers, so this varies by model.
- **Caching prediction:**
  - Caching discounts prefill only.
  - The ~7 reasoning tokens per row are decode tokens, so caching does not amortize reading's dominant cost.
  - Cheaper caching should therefore barely move n*.
  - I found no sourced ratio for prefill versus decode cost.

**5. Resource-rational metareasoning.** This is the core frame; the full sketch is in the next section.
- **Russell & Wefald:** choose the computation c that maximizes VOC(c,b) = E_{P(b′|c)}[max_{a′} E U(a′|b′) − max_a E U(a|b)] − cost(c), and act once no computation has positive VOC. This form is De Sabbata et al.'s Eq. 1.
- **Lieder & Griffiths, Eq. 3:** h* = argmax over h in H_B of E[u(result)] − E[cost(t_h, ρ, λ)]. Here λ is the opportunity cost per unit of resource and time.
- **Lieder & Griffiths 2017:** agents learn a predictive model of each strategy's cost–benefit trade-off from features of the task.
- **De Sabbata et al.:** they already apply this to LLMs. The reward is log π(y|z,x) − log π(y|x) − γ·l(z), where l(z) is the token length of the chain of thought; they use γ = 0.1.
- **Mapping:** read, code and hybrid are the set of available heuristics. The features they choose on are n, m, σ and k.

**6. Noisy computation.**
- **von Neumann (qualitative):** redundancy with bundled wires and averaging organs makes reliability arbitrarily high from unreliable gates, provided each component's error is below a threshold. Errors still accumulate over deep circuits. I retrieved no numeric threshold.
- **Approximate computing (Mittal):** trades precision for energy as a deliberate design knob.
- **Mapping (my derivation):** recounting r times and taking the majority helps only if each pass has error p < ½ and the passes' errors are roughly independent. Code is exact, so checking with code is cheaper error correction than recounting.
- **Prediction:** LLM errors are correlated across passes, so the gain from recounting will fall well short of the independent-error prediction. This can be tested directly.

## The single strongest decision-theoretic framing

This is my construction on the VOC form and Lieder & Griffiths Eq. 3. Per question:

- **Variables:** n rows touched, m matches, σ semantic fraction, h error hazard per row read, F code overhead, f execution cost per reuse, c_r reading cost per row, ε_c code error, V value of a correct answer, λ price per token or second, k reuses.
- **Accuracy:**
  - Read: A_R = e^{−hn}
  - Code: A_C = (1−ε_c)·𝟙[σ=0], which collapses toward chance when σ > 0
  - Hybrid: A_H = (1−ε_c)·e^{−hm}
- **Cost per question:**
  - Read: C_R = c_r·n. The reasoning tokens are decode tokens and cannot be cached.
  - Code: C_C = F/k + f
  - Hybrid: C_H = F/k + f + c_r·m
- **Choice:** pick x maximizing EU_x = V·A_x − λ·C_x. This is VOC with the belief update collapsed into A_x.

The three regimes:
1. **Read vs code (σ = 0).** Read iff λc_r·n + V(1 − e^{−hn}) < λ(F/k + f) + Vε_c. On cost alone, n* = (F/k + f)/c_r. As arithmetic on your own figures only (7 tokens per row, 1.5k overhead, k = 1, f and turn latency ignored), that gives n* ≈ 214 rows. The error term pushes the true threshold below that, and the gap widens with h.
2. **Code fails (σ > 0).** The σ ceiling (the Amdahl analogue) removes code-only from contention.
3. **Hybrid vs read.** Pick hybrid iff λc_r(n − m) + V(e^{−hm} − e^{−hn}) > λ(F/k + f). This is the rank rule: run the cheap exact filter first, then the expensive semantic predicate on the survivors.

Two extensions:
- **Unknown k:** use the ski-rental counter policy.
- **Unknown n or m:** a probe is worth running iff its VOC is positive. For a count query, the probe is often nearly free.

## Predictions that would surprise each field

- **Systems:** the cheap-overhead "device" is the inexact one, and its error grows with problem size. So the offload threshold falls as accuracy requirements rise, not only as overhead falls. GPU cost models have no such term.
- **JIT:** most agent questions have k = 1, which is a regime where compilation never pays. Measured thresholds should scale as 1/k across multi-question sessions on the same file.
- **Databases:** predicate order changes correctness as well as cost, because the expensive predicate (the model) is also the lossy one.
- **Economics:** cheaper prompt caching should barely shift the make-or-buy boundary, since the cost that scales with rows is decode. Uncertainty about the schema, not price, should drive the agent toward reading in-house.
- **Cognitive science:** De Sabbata et al. show LLM reasoning can be trained toward a VOC objective. Untuned agents should deviate from the VOC optimum near n*, and the deviation should be systematic, which can be measured.
- **Reliability theory:** recounting will gain far less than von Neumann's independent-error model predicts, and that shortfall measures how correlated the model's errors are.

**Gaps:**
- I did not retrieve formulas for StarPU's dmda scheduler or Dixit–Pindyck's option value, or a numeric threshold from von Neumann.
- I did not confirm the volume and pages for Russell & Wefald's 1991 paper.
- The predicate rank rule is cited through the 2016 VLDB restatement, because the original Hellerstein PDF is a scan I could not read.
