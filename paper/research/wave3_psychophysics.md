# Wave 3: psychophysics and cognitive-science transfer (research agent output, 2026-12-07; unverified unless marked read)

I could not find any study that applies Systems Factorial Technology to LLMs, uses search paradigms on text tables, or analyses what the reasoning trace says rather than how long it is. That gap is where your study has room. One design point first: a count query forces the model to check every row, so your 5-needle count test can show flat versus linear cost but cannot show whether the model stops early. You need an "is there any row with X?" variant for that (paradigm 1 below).

Wolfe 1998 is the only source I read in full. I read Guided Search 6.0 in part and Wick 2026 through a fetched summary. Everything else is abstract-level or from search summaries, as labelled.

## Sources
| # | Title (short) | Venue/year | URL | Status |
|---|---|---|---|---|
| 1 | Treisman & Gelade, feature-integration theory | Cogn. Psychol. 12, 1980 | https://www.cs.princeton.edu/courses/archive/spring08/cos598B/Readings/TreismanGelade1980.pdf | search-summary |
| 2 | Treisman & Souther, search asymmetry | JEP: General, 1985 | https://moodle2.units.it/pluginfile.php/379169/mod_resource/content/0/TreismanSouther1985.pdf | search-summary |
| 3 | Wolfe, What can 1 million trials tell us about visual search? | Psych. Sci. 9(1), 1998 | https://www.cns.nyu.edu/~msl/courses/2223/Readings/WolfeMillionTrials.pdf | **read (full)** |
| 4 | Wolfe, Guided Search 6.0 | PB&R 28, 2021 | https://search.bwh.harvard.edu/new/pubs/Wolfe2021_GS6.pdf | read (abstract and intro) |
| 5 | Townsend, Serial vs. parallel: Tweedledum and Tweedledee | Psych. Sci. 1, 1990 | https://www.psychologicalscience.org/journals/psychological-science/j.1467-9280.1990.tb00067.x/ | search-summary |
| 6 | Townsend & Nozawa, SFT | J. Math. Psych. 39, 1995 | not fetched | known only through #7 |
| 7 | Houpt & Townsend, SIC for the Wiener coactive model | J. Math. Psych. 55, 2011 | https://pmc.ncbi.nlm.nih.gov/articles/PMC3150577 | read |
| 8 | Trick & Pylyshyn, why small and large numbers are enumerated differently | Psych. Rev. 101, 1994 | https://pesquisa.bvsalud.org/portal/resource/pt/mdl-8121961 | search-summary (abstract) |
| 9 | Ratcliff & McKoon, the diffusion decision model | Neural Comp. 20, 2008 | https://pmc.ncbi.nlm.nih.gov/articles/2474742 | search-summary |
| 10 | Ratcliff paper used as a secondary source on Wickelgren's SAT work | 2006 page; Wickelgren venue not confirmed | https://pmc.ncbi.nlm.nih.gov/articles/PMC2397556 | search-summary |
| 11 | Cowan, The magical number 4 | BBS 24, 2001 | https://pubmed.ncbi.nlm.nih.gov/11515286/ | search-summary |
| 12 | Sigman & Dehaene, Parsing a cognitive task | PLoS Biol. 3, 2005 | https://pmc.ncbi.nlm.nih.gov/articles/PMC546328 | search-summary |
| 13 | Hagendorff et al., Machine Psychology | arXiv 2303.13988 | https://arxiv.org/abs/2303.13988 | search-summary |
| 14 | Campbell et al., VLM limits through the binding problem | NeurIPS 2024 | https://arxiv.org/abs/2411.00238 | abstract only |
| 15 | Burden et al., I Spy With My Model's Eye | arXiv 2510.19678, 2025 | https://arxiv.org/abs/2510.19678 | abstract |
| 16 | Zhang et al., Human-Like Attention? | arXiv 2610.05463, 2026 | https://arxiv.org/abs/2610.05463 | abstract |
| 17 | Wick, reasoning tokens as a reaction-time analog in visual search | arXiv 2606.25066, 2026 | https://arxiv.org/html/2606.25066v1 | read (through a fetched summary) |
| 18 | de Varda, Fedorenko et al., The cost of thinking | PNAS 2025 | https://news.mit.edu/2025/cost-of-thinking-1119 | search-summary (press coverage) |
| 19 | Hu & Wang, Effort as Ceiling, Not Dial | arXiv 2605.16938, 2026 | https://arxiv.org/abs/2605.16938 | abstract |
| 20 | Testolin et al., visual enumeration | arXiv 2402.03328, 2024 | https://arxiv.org/abs/2402.03328 | search-summary |
| 21 | Hou, Zorzi & Testolin, Sequential enumeration in LLMs | arXiv 2512.04727, 2025 | https://arxiv.org/abs/2512.04727 | abstract |
| 22 | Counting Circuits | arXiv 2603.18523, 2026 | https://arxiv.org/abs/2603.18523 | search-summary |
| 23 | When can transformers count to n? | arXiv 2407.15160, 2024 | https://arxiv.org/abs/2407.15160 | search-summary |

I did not check Kaufman et al. 1949, Miller 1956, Pashler 1994, Treisman & Gormican 1988, Palmer, Verghese & Pavel 2000, or Townsend & Wenger 2004 this session. Anything attributed to them comes from background knowledge.

## Key numbers
- **Feature integration theory (#1):** feature search gives flat slopes and conjunction search gives steep ones. Target-absent slopes are about twice target-present slopes. Per-item values vary by experiment:
  - 67 vs 29 ms/item (absent vs present) comes from a lecture slide.
  - 40 and 92 ms/item, at two difficulty levels with the 2:1 ratio holding, comes from a search summary of Treisman 1988.
- **Search asymmetry (#2):** finding a Q among Os is far easier than finding an O among Qs.
- **Wolfe 1998 (#3):** this is a retrospective of 2,500 sessions, about 1 million trials.
  - For an S among mirror-image Ss, slopes are about 20–30 ms/item when the target is present and 40–60 ms/item when it is absent.
  - Slope distributions have a single peak. There is no break at the "mythical threshold of about 10 ms/item".
  - Of the absent:present slope ratios, 1,292 are above 2.0 and 1,155 are below.
  - After excluding present slopes under 1 ms/item, mean ratios are 1.7 for feature, 2.9 for conjunction and 2.8 for spatial-configuration searches.
  - A 2:1 ratio "is also consistent with" both limited-capacity and unlimited-capacity parallel models.
- **Guided Search 6.0 (#4):**
  - Attention moves to a new location about 20 times per second.
  - Recognising each item takes more than 150 ms, so several items are being recognised at once. Wolfe calls this "a hybrid of serial and parallel processes".
  - Search ends when an adaptive quitting threshold is reached.
  - For a digital 2 among 5s, slopes are about 90 ms/item absent and about half that present.
- **Systems Factorial Technology (#7):** SIC(t) = [S_HH−S_HL] − [S_LH−S_LL], where each S is the response-time survivor function for one salience combination of the two conditions (high/low). The predicted shapes are:

  | Architecture | SIC shape | MIC |
  |---|---|---|
  | Serial, stop at first match | zero everywhere | 0 |
  | Serial, check everything | negative, then positive | 0 |
  | Parallel, stop at first match | positive everywhere | > 0 |
  | Parallel, check everything | negative everywhere | < 0 |
  | Coactive (pooled channels) | negative, then positive | > 0 |

  All of these assume selective influence: each salience manipulation affects only its own condition.
- **Capacity coefficient:** C_OR(t) = H_AB/(H_A+H_B), with H = −log S. C = 1 is the baseline of unlimited-capacity, independent, parallel channels; below 1 is limited capacity and above 1 is super-capacity. This is the standard form. Searches confirmed only that the OR version uses cumulative hazards and the AND version uses reverse hazards, against that baseline.
- **Subitizing (#8):** the abstract gives 40–100 ms/item for subitizing, not "about 50", against 250–350 ms/item for counting. The proposed mechanism is FINST, a limited-capacity parallel system for picking out individual items. Later work disputes that there is a sharp break.
- **Speed–accuracy tradeoff and diffusion (#9, #10):**
  - In the response-signal method, the subject must answer at a signal. Accuracy (d′) is plotted against signal delay and fit with an exponential rise to a ceiling. Its parameters are the ceiling (asymptote), the rate, and the intercept (when accuracy first rises above chance).
  - The diffusion model has four parameters: drift v (evidence quality), boundary a (caution), starting point z (bias) and non-decision time Ter.
- **Working memory and dual tasks (#11, #12):** working memory holds about 4 chunks (3–5). In dual-task interference, perception and motor stages can overlap with another task, but the central decision stage is a serial bottleneck.

## Transferable paradigms
Predictions marked "(mine)" are my derivations, not cited results.

1. **Present/absent × N, with a stop-early query.**
   - **Manipulation:** ask "is there any row with X?" with 0 or 1 matching row, across N.
   - **Prediction:** serial search that stops at the first match gives an absent slope about twice the present slope. Unlimited-capacity parallel search gives flat lines. Limited-capacity parallel search also gives slopes, so a slope alone does not decide it.
   - **Trace adds:** the row where the model stopped.
2. **Target position.**
   - **Manipulation:** fix N and move a single target from row 1 to row N.
   - **Prediction (mine):** a top-down serial scan makes tokens grow linearly with the target's row. Parallel search makes them flat. This separates the accounts better than set-size slopes do.
   - **Trace adds:** the actual scan order, which human studies see only partly through eye tracking.
3. **Guided-subset decomposition.**
   - **Manipulation:** for conjunction counts, vary N, the rows matching only A, the rows matching only B, and the true matches independently. Fit tokens ~ N + A-only + B-only + matches.
   - **Prediction:** guided search predicts that cost follows the guided subset, not N. Your needle test should hold matches at 5 while varying the partial matches.
   - **Trace adds:** which partial matches get mentioned, a direct read of the set the model attended to.
4. **Asymmetry.**
   - **Manipulation:** swap target and distractor roles (one null among filled cells vs one filled cell among nulls; > vs <), with matched wording.
   - **Prediction (mine):** an asymmetry means the model can detect the presence of a feature in parallel but has to scan to detect its absence.
   - **Trace adds:** whether the hard direction makes the model enumerate rows.
5. **Double factorial (SFT).**
   - **Manipulation:** put conditions A and B on separate columns. Each is present or absent, and each is easy or hard (exact string match vs a numeric-range check). Run both an OR query and an AND query. Sample many runs per cell at temperature above zero to get token distributions, then compute SIC(t), MIC and C(t).
   - **Prediction:** the SFT shapes above.
   - **Trace adds:** whether the model checks A before B on each row.
6. **Enumeration break.**
   - **Manipulation:** fix N and vary the number of matches k from 1 to 12.
   - **Prediction (mine):** a subitizing-like parallel stage would keep tokens per match low up to about 3–5, then the slope would rise. A pure serial scan has no break.
   - **Trace adds:** whether the model lists the items or just states the count.
7. **Speed–accuracy via truncation.**
   - **Manipulation:** cut reasoning off at fixed budgets, force an answer, and fit accuracy against budget for each N.
   - **Prediction (mine):** a serial scan should mainly delay the intercept or slow the rate as N grows. Parallel search with noisy decisions should mainly lower the ceiling.
   - **Diffusion fit:** fitting the diffusion model to token and accuracy distributions together can tell whether the drop past 800 rows is weaker evidence (lower drift) or earlier quitting (lower boundary).
   - **Trace adds:** how far the scan got when it was cut off.
8. **Chunking and dual tasks.**
   - **Manipulation:** insert subtotal checkpoints every k rows. Ask for 1–6 category tallies at once, to look for a Cowan-style limit on running tallies. Put two questions in one prompt, in both orders.
   - **Prediction:** a central bottleneck predicts that the two questions' token costs add.
   - **Trace adds:** whether the model interleaves the two questions.

## Pitfalls psychophysics already learned that we must avoid
- **A linear slope does not prove serial processing.** Limited-capacity parallel models produce the same straight lines (#5). Do not set a tokens-per-row threshold for "serial" (#3).
- **The 2:1 ratio is not diagnostic.** Real ratios scatter on both sides of 2 (#3).
- **Tokens measure what the model writes, not what it computes.** For max and conjunction queries your traces list only matching rows, so the other rows were rejected without being written down. Wick could not rule out that longer outputs just reflect narrating busier images. Analyse what the trace says, not only its length.
- **Separate search tokens from justification tokens.** In Wick's conjunction search, target-present slopes were steeper than target-absent ones, the reverse of humans. A plausible cause is that the model finds one target and then justifies it. On the T-vs-L task GPT-5.5 showed the human ordering (12.5 vs 3.8 tokens/item absent vs present). Segment each trace into searching and justifying.
- **Speed–accuracy confound.** Past 800 rows, abandoned or truncated scans can flatten slopes, as quitting does in Guided Search 6.0. Model errors and tokens together, and also look at correct trials alone.
- **SFT has preconditions.**
  - Check that the easy/hard manipulation actually orders the survivor functions (easy faster than hard) and does not affect the other condition.
  - If the trace writes out both checks, their token costs add by construction. MIC = 0 then tells you nothing; only a non-zero MIC is informative.
  - Without selective influence, nothing can be identified.
- **N is confounded with other variables.** Row count moves with context length and target position, so pad tables and randomise positions. Asymmetry tests need matched wording; Wick's tilted/vertical prompt wording was a confound.
- **Budget settings act as ceilings, not dials (#19).** Adaptive thinking can leave the effort axis undefined (#17). Use hard truncation instead of effort knobs.

## What prior LLM-psychophysics work has and has not done
**Has done:**
- Feature vs conjunction visual search in vision-language models, mostly measuring accuracy (#14–#16). #16 reports that human and model error rates correlate at ρ = 0.82.
- Reasoning tokens as a reaction-time stand-in for visual search (#17). Feature-search effort was flat (all slopes ≤0.5 tokens/item). Conjunction target-present slopes were 2.76 tokens/item for Sonnet 4.6 with thinking and 4.98 for GPT-5.5.
- Reasoning token counts that track human reaction times across task types (#18), unaffected by the effort setting (#19).
- Counting and enumeration failures (#20–#23):
  - #20 found errors even at 1–4 items.
  - #22 claims a subitizing-like discontinuity.
  - #21 found that models count when told to, but not spontaneously.
- Methodological guardrails for this kind of work (#13).

**Has not done, in what I found** (my search was not exhaustive):
- Any SFT, survivor interaction contrast or capacity-coefficient analysis of an LLM.
- Search paradigms on text tables rather than images.
- Analysis of trace content for scan order and stopping point; #17 explicitly did not do this.
- Target-position manipulations.
- Speed–accuracy fits on truncated reasoning.
- Guided-subset decompositions.
