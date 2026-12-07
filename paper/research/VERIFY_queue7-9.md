# Independent verification of queue7–9 (SURGERY2, IV/ZEROIV, AGENTFINAL/LLMFIX, TRUNC, REALDEV, throughput)

How this was done:
- Every number was re-derived from the raw `runs/` jsonl, the parquet files and the generator outputs.
- My numbers were written to `own_numbers.md` (this folder) **before** I opened `LAB_NOTEBOOK.md`, `FINDINGS.md` or `PREREGISTRATION_v3.md`. I did not open `OPTION_SPACE.md`.
- No model calls were made and no repo file was modified.
- Scripts are in this folder: `t1*.py`, `t2*.py`, `t3*.py`, `t4.py`, `t5.py`, `t7.py`, `t8.py`. Transcript dumps are in `af_code.txt`, `llm_code.txt` and `surgery2_corrupt_dump.txt`.

**Bottom line.** Most numbers reproduce exactly. Two numbers are wrong:
- the REALDEV within-×1.5 count is **5/8, not 6/8**. The one cell that moves (max@800) misses the bound by about 8 tokens on a median of 5 runs. Max@200 makes the ×2 bound by a similar margin. The dev result is knife-edge either way. As written, though, the pre-registration says dev *passed* a rule that it in fact failed (62.5% < 70%);
- REALDEV accuracy is **42/43, not 41/43**.

Several interpretations go beyond the data. The ones that matter most:
- **Surgery mechanism.** Propagation is consistent with the planted line matching the trace's own match-mark format. It is equally consistent with trace length: all 4 yes-marked propagations are at N=400. With 12 traces the two explanations cannot be separated.
- **Absent targets.** The "visual-search" absent-target claim is carried by the count questions. For the absent *exists* question at N=800, in-vocab targets show 2/3 clear no-sweeps plus one partial.
- **Spam label error.** "Sampling noise, not bias" does not hold. All 9 non-zero spam tallies err in the same direction (too much spam). It is better described as noise around a consistent bias.
- **The 2.5 threshold.** "It sits in an empty gap" is false: 7 dev runs at N ≥ 200 fall inside the gap.
- **ZEROIV.** It is reported as "too small to separate". Scored by the leading id list, ids separate: pop-out 10/18 vs in-vocab 3/18 (strict: 4/18 vs 1/18).

---

## A. Discrepancies, ranked by consequence

### A1. REALDEV "6/8 within ×1.5" is actually 5/8. It fails the v2 H2b rule and undercuts PREREG v3 H3c's justification (material)
- **Where the claim appears:**
  - `LAB_NOTEBOOK` 14:05: "6/8 (75%) within 1.5. That passes the v2 H2b rule";
  - `FINDINGS` F10: "6/8 within 1.5";
  - `PREREG_v3` H3c: "the dev version passed 6/8 (75%) within 1.5";
  - the notebook again: "Dev passes at 75%".
- **What the data show:** max@800 has observed 3,907 vs predicted 7.33625 × 800 = 5,869. The ratio is 0.6657, a factor of **1.502**, which is outside 1.5. It was rounded to 0.67 and counted as inside.
  - Within ×1.5 the correct count is **5/8 = 62.5%**. That is **below** the ≥ 70% rule, so the dev analogue of H3c **fails**.
  - Within ×2 is 8/8, but max@200 is at 0.502, which is 1.99×, by a hair.
- **Consequence:** H3c's threshold text and its "passes" framing need correcting. Both edge cells sit on knife-edges, about 8 tokens on medians of 5 runs. The honest framing is "dev was 5/8 within ×1.5 (one cell at 1.502) and 8/8 within ×2 (one cell at 1.99): the rule is a coin-flip at this n."

### A2. REALDEV accuracy 41/43 is actually 42/43 (`LAB_NOTEBOOK` 14:05; `FINDINGS` F10)
- `runs/realdev/read-csv.graded.jsonl` gives isCorrect = 42/43 and isCorrectLenient = 42/43.
- The only miss is WorldBank_Awards n800 sum: 162391445 vs 162491445.
- The notebook's own prediction-4 row (lookup 11/11, count@800 5/5) is consistent with either total.

### A3. Surgery: the "yes-marked vs unmarked" contrast has two competing explanations (F5 mechanism overclaim)
- **Claim** (notebook ~13:22, `FINDINGS` F5): "4/10 yes-marked continuations propagate vs 1/14 unmarked", read as the model "re-deriving from source when it verifies".
- **The numbers are right:** the same 12 traces and identical corrupted lines in both runs (repeats=1); S1 corrupt 9/12, S2 corrupt 10/12; pooled 19/24 vs control 24/24.
- **Caveat 1, the marker format.** In all 7 "unmarked" traces the earlier matching rows carry an inline match marker, and the planted line does not. Examples:
  - "10 … City02 false -> count";
  - "16 City06 (Ahmed Harris) yes";
  - "55 node-11 -> count1";
  - "105 City17 -> id105 … (7)";
  - "145 node-08 YES (145)".
  
  Among the yes-marked lines, only n400-narrow-1 matches its trace's format exactly ("152 SKU-108 yes"), and it propagates in both runs.
  - n400-wide-0 and n400-wide-1 use "yes (k)" with a counter;
  - n50-narrow-1 uses "YES (name, …)";
  - n50-narrow-2 had no marks before the cut.
- **What the S2 unmarked continuations actually did** (full `cont_text`):
  - **Adopted, then corrected (4 of 7, all at N=50):** n50-narrow-0, wide-0, wide-1 and wide-2. Each wrote a tally that included the bad row ("= 5"), then re-read that CSV line and corrected it.
  - **Never counted the bad line (2 of 7):** n400-narrow-2 and n400-wide-2. Both say so ("did not count it") and also re-read the row.
  - **Re-read at once (1 of 7):** n400-narrow-0.
  
  So most unmarked recoveries **are** real corrections, and the marker point is a caveat, not a full confound.
- **Caveat 2, row count.** All 4 yes-marked propagations are at N=400:
  - yes-marked at N=400: 4/6 continuations propagate;
  - yes-marked at N=50: 0/4;
  - unmarked at N=400: 0/6;
  - unmarked at N=50: 1/8.
  
  Trace length (a 2.3–12k-character cut at N=400 vs 0.2–0.9k at N=50) is a competing explanation that 12 traces cannot separate from the marker.
- **The "whenever a verification pass runs" mechanism is contradicted by one propagating trace.**
  - n400-wide-0 (S2) runs an explicit structured verification pass ("Rows 101-200 … Rows 201-300 …"). It reconciles against an earlier recall list ("Missing 138 Richard Clark and 159 Mary Martin").
  - Mary Martin is the true name of row 159, whose true city is City13. So the model touched row 159's identity but never re-checked its city.
  - Verification passes do not by themselves re-derive from the source.
- **Every observed recovery re-reads the specific CSV line** ("Wait row 21 in CSV: … City14"; n400-wide-1 does it on the next line, "168 SKU-101 yes? Need check rows 167/168").
- **The F5↔F3 link** ("the same optional sweep that costs linear tokens is what corrects corrupted state") is untested. All surgery traces are count traces already mid-enumeration, and recovery is a one-row re-read, not an N-row sweep. FINDINGS §6 lists this as open; F5 states it as a "formal reading".
- **Other caveats:**
  - n = 1 continuation per trace per run;
  - control continuations differ in length between runs, so sampling is stochastic;
  - `mentions_line` is a regex on the row number and should not be used as a "noticed it" flag.

### A4. IV / F3b / F3c: the absent-target "exhaustive search" claim is carried by count questions
- **The numbers reproduce:**
  - sweeps 36/48 vs 19/48, discordant 18/1, McNemar one-sided 3.8e-5;
  - k5 21/24 vs 17/24 (5/1);
  - k1 6/12 vs 2/12 (4/0);
  - k0 9/12 vs 0/12 (9/0);
  - accuracy 48/48 vs 47/48.
- **Cluster tests reproduce** (all p below are **one-sided**, in-vocab > pop-out):
  - table-mean sign-flip at threshold 2.5: mean +0.417, p = 0.00037 (≈ 0.0004), with 12 positive, 5 zero, 1 negative;
  - k0: 6/6 positive, p = 0.0156, which is the floor.
  - With a per-table *sum* statistic: all-pairs p = 0.0010 at 2.5; 0.0010 at 1.0; 0.0009 at 3.5. k0 p = 0.0156 at every threshold.
  - k5 alone (p = 0.125–0.25) and k1 alone (p = 0.125) are **not** significant. The effect comes from k0, helped by k1.
- **The k0 sweeps split by question:**
  - in-vocab `needle-count` 6/6;
  - `needle-exists` at N=200 3/3;
  - `needle-exists` at N=800: 301, 110 and 1,961 tokens, i.e. R/N 0.38, 0.14 and 2.45. That is 2/3 clear no-sweeps plus one partial sweep (a sweep at threshold 1.0, not at 2.5).
- So for the pure existence question at the larger N, absent in-vocab targets are mostly answered "no", correctly, without a full scan. The notebook's caveat mentions only "k=1 exists at N=800". This k=0 case bears directly on the Treisman/Wolfe "exhaustive absent trials" reading.
  - "9/12 absent trials scan" should be stated as: count 6/6; exists 3/6 at 2.5, all at N=200.
- **The median-ratio column is not reproducible.** The notebook gives k5 1.18, k1 3.30, k0 11.5, and FINDINGS says "11.5× for absent". My alternatives:

  | Method | k5 | k1 | k0 |
  | --- | --- | --- | --- |
  | ratio of medians | 1.38 | 8.04 | 10.43 |
  | median of paired ratios | 1.11 | 2.35 | 10.1 |
  | geometric-mean ratio | 1.63 | 3.32 | 11.68 |

  Only k1 and k0 roughly match the geometric mean, and k5 matches none. The method should be stated, or the column recomputed.
- **"Accuracy is unchanged"** is a ceiling statement: 48/48 vs 47/48. See A5: without reasoning, salience strongly changes accuracy on ids.
- **Comparability caveat:** the pop-out arm ran under harness fingerprint `b16d95e7…` in queue6 at 2 workers. The in-vocab arm ran under `0af7e78c…` in queue7 at 3 workers. Prompts were checked unchanged by `check_prompts`, but the runs are different sessions.
- **Pairing is verified:** all 18 in-vocab tables match their pop-out partner except in the target column. The k planted rows have the same positions and numeric values; rows that originally held the in-vocab value were reassigned (16–17 rows at n200 k5; 4–49 across all tables). "17/200 rows differ" is true for one table only.
- F3c "pop-out absent-target cost about 60–130 tokens": on the 12 paired items the range is 39–174.

### A5. ZEROIV is reported as "too small to separate"; scoring the leading id list does separate ids
- **The strict cells reproduce exactly:**

  | Op | In-vocab (N=200, N=800) | Pop-out (N=200, N=800) |
  | --- | --- | --- |
  | ids | 1/9, 0/9 | 2/9, 2/9 |
  | count | 1/9, 2/9 | 2/9, 1/9 |
  | max | 2/9, 0/9 | 0/9, 1/9 |

- **Strict grading fails run-on answers.** max_tokens is 40; 20/72 pop-out and 21/72 in-vocab outputs finish at length. The ~13:35 entry applied a length-tolerant score to the pop-out needle-ids (4/9, 6/9, 3/9), but not to ZEROIV.
- **Same rule applied to both arms** (the leading id list must equal gold exactly; trailing text allowed, extra ids not):
  - pop-out ids **10/18** (4/9, 6/9; matches the notebook's figures);
  - in-vocab ids **3/18** (1/9, 2/9).
  - The looser "gold list is a prefix" rule gives 17/18 vs 5/18, but it accepts lists that run on with wrong extra ids ("…167,135?"), so I do not use it as the headline.
- **The in-vocab errors are of a different kind.** They insert or drop ids inside the list: "5,40,44,…", "10,42,60,…,156,165", "269,343,384,…", "276,378,675,776". The pop-out errors are trailing additions after a correct list.
- **Consequence:** ids at zero reasoning favour pop-out, 10/18 vs 3/18 (exact paired McNemar not computed; 3 tables × 3 samples per N, so the samples are not independent). This is consistent with one-pass retrieval being better for salient targets. It qualifies "salience does not control whether the answer is right", which holds only with reasoning and at ceiling.
  - PREREG v3's length-finish = incorrect primary rule is fair. The dev text should report the secondary score instead of "too small to separate".

### A6. Spam per-item label error: "sampling noise, not a fixed bias" is contradicted
- **Claim** (`FINDINGS` F7; `PREREG` H6d secondary): "spam: 0.4–10%, varying between runs (1.6% and 10.1% on spam 8K). This is sampling noise, not a fixed bias."
- **Gold counts re-derived from parquet `context_window_text_with_labels`:**
  - spam-8192: ham 75 / spam 54;
  - spam-32768: spam 347 / ham 192.
- **Full tallies printed in the llmfix transcripts** (minimum mislabeled = L1/2):

  | Window | Tallies (minimum mislabeled) |
  | --- | --- |
  | spam-8192 | +1, +2, +2 spam (0.8–1.6%); +13 spam (10.1%) |
  | spam-32768 | 0 (exactly 347), +2, +2, +4, +14, +24 spam (0–4.5%) |

- **Every non-zero spam tally (9/9) over-predicts spam.** That is a consistent direction.
- **There is also real run-to-run noise:** the same prompt in 115010019 gave 347, then 349, then 349.
- **Size tracks the instruction the agent wrote:**
  - the 10.1% tally used a terse prompt ("Answer with only the label, one of: spam, ham.");
  - the 1–2% tallies included a spam definition.
- **Better wording:** "noise around a consistent spam over-assignment, whose size depends on the agent-written instruction", not "sampling noise, not a fixed bias".
- **The lower bound is 0%, not 0.4%:** the first tally in 115010019 was exactly 347. The answered rerun gave 349.
- **trec reproduces:**
  - 19.7%, 18.1% (8192) and 13.9%, 12.9% (16384);
  - abbreviation under-assigned 4.2–6.0× (8192) and 2.6–3.8× (16384);
  - entity over-assigned by +17 to +49.

### A7. LLMFIX mechanism text misattributes the trec failures
- **Notebook 17:32:** "trec: 'entity' is over-assigned, which flips the comparison and the most-common label."
- **What the data show:**
  - Neither trec label question asks for the most common label. Both are **LEAST_FREQ**.
  - The LEAST miss (14000012, answered "abbreviation" vs gold "human being") is caused by **abbreviation under-assignment** (25 vs 64), not by entity.
  - The comparison miss (13000010: numeric vs description; answered "less" vs gold "more") is caused by **description over-assignment** (37 vs 23; numeric 27 vs 28).
  - Entity over-assignment does not decide either answer.
- **The spam-8K example is cherry-picked.** "Per-item calls give spam 67 / ham 62" is the one terse-prompt tally (question 113010009). The other 4 tallies on that window were within 1–2 of gold. The 17:36 entry partly corrects this.

### A8. AGENTFINAL: what reproduces and what overreaches
- **Reproduces:**
  - 9/12 exact; 1 wrong (366 vs 347); 2 parse non-answers. The 2 non-answers opened with "```python code block", which the frozen regex ```` ```(?:python)?\n ```` rejects. They had 0 executions.
  - budget_noted 8/12;
  - official scores read 8.125, slice 8.987, agent 4.435, agent-llm (bugged) 3.824, agent-final 9.004;
  - median total tokens 33,348 vs read 24,782;
  - the "75 = 18/31 × 129" extrapolation, confirmed verbatim in `runs/oolong/traces/agent-final.jsonl.gz` ("Let's count rough ham among first 30 … 18 ham … 129*0.58=74.8 -> 75");
  - "366 = a feature, not a count", confirmed: "with digits 366 … Choose 366? That is an exact stat from features but not count."
- **"Sampling estimator" overgeneralizes.** By row coverage (distinct row indices whose text was printed):

  | Window | Coverage per run |
  | --- | --- |
  | spam-8192 | 69%, 24%, 84% |
  | spam-32768 | 8%, 4%, 4% |
  | trec-8192 | **94%, 100%, 100%** |
  | trec-16384 LEAST | 33% |

  - The three trec-8192 answers come from reading essentially every row in chunks. The comparison answer comes from a **hand-typed 185-label Python list**, i.e. the model labelled items in its own reasoning and tallied them in code (≥ 7.5 items off, 4.0%).
  - trec-16384 LEAST came from two regex-classifier tallies.
  - "Sampling estimator" fits the spam windows only.
- **"Adequate for labels and comparisons (7/8)" is weak evidence.**
  - All 4 comparison golds are "more common than", so a constant answer scores 4/4.
  - The spam label questions have 58–64% majorities.
  - n = 4 per type.
- **"All 10 final traces mention estimating or sampling"** is not reproduced. With estimat\*/sampl\*/extrapolat\*/approximat\*/guess\*/roughly, 8/10 do. 13000023 (only "ratio") and 14000012 do not.
- **The "exact count" column is strict exact match** (read 1, slice 2, agent 0, agent-final 2). On the official metric the numeric scores are:

  | Arm | Numeric score /4 |
  | --- | --- |
  | read | 2.125 |
  | slice | 2.987 |
  | agent | 0.435 |
  | agent-final | 2.004 |

  So on the metric the paper uses, read ≥ agent-final on counts.
- **"The truncation cap then sets the code arm's semantic accuracy"** (notebook) is a product claim from n = 12 with no cap manipulation. FINDINGS §6 correctly lists the cap sweep as untested.

### A9. FINDINGS §4/§5 still say "least accurate" and "over-delegates"
- **§4:** per-item calls are "the costliest and least accurate option for this model". But plain `agent` scored lower (4.435 < 5.562 /12).
- **§5.9:** "uses them on 11/12 semantic questions and over-delegates". This contradicts the softened F7 and notebook 17:36 ("whether that is over-delegation depends…").
- **§4 table:** "read (cheapest at equal accuracy)" for whole-window semantic. On dev, slice-read had lower median tokens (22.1k vs 24.8k) and a higher score (8.99 vs 8.13).

### A10. PREREG v3 §4: "2.5 is the empty gap 1.62–3.19" does not hold
- At N ≥ 200, **7 runs fall strictly inside the gap**, plus one at its 1.62 edge (P6b k1 n800 count):
  - P3 count-range 2.60 and 2.42;
  - REALDEV max 2.58, 2.79, 2.79;
  - IV k1 exists 2.12;
  - IV k0 exists 2.45.
- The gap was empty only on the pop-out needle data. The 2.42/2.45 vs 2.58/2.60 runs straddle the threshold. The 1.5/3.5 sensitivity check is therefore important, and the "empty gap" wording should go.
- **Within-component spread "≤ 3 in 18 of 23 cells":** I reproduce the **5 failing cells** (P3 count-hi 3.21, count-range 3.55, count2 3.45; REALDEV max@200 4.33, sum@200 4.80). I cannot reproduce the denominator: cells with ≥ 2 sweep runs number 35 for P3+REALDEV+P6+IV, or 37 with P6b. The cell definition should be stated.

### A11. Throughput and compute estimate (PREREG §8)
- **IV step:** 13:21:39 → 13:33:24 = 705 s; 48 runs; 95,759 output tokens → **135.8 tok/s**. This matches "about 136".
  - Per stream: 49.4 tok/s (sum of per-run wall 1,940 s, effective concurrency 2.75). Median per-call decode on calls with ≥ 1,000 output tokens: 52 tok/s.
- **REALDEV (3 workers):** 138.5 tok/s.
- **The A/B against 2 workers** promised in queue7.sh was never reported. The available 2-worker reading (P6, minute-resolution stamps) is about 157 tok/s aggregate and 86 tok/s per stream. So there is no evidence that 3 workers beat 2; per-stream decode fell by about 40%.
- **LLMFIX** (1 worker, 4 ask_many threads): 727,732 output tokens incl. sub-calls in 4,500 s = **161.7 tok/s**. Study E's estimate could use this directly instead of the 3-worker number.

---

## B. Items that reproduce exactly (no action needed)

- **TRUNC:** all 50 cells match the notebook table.
  - f=1 reproduces the original read-csv result **item by item**: 58 both correct, 2 both wrong, 0 discordant (n = 60; traces from `runs/p3` repeat 0).
  - Length finishes at f=0: 11 (of 19 total). All 19 are graded wrong, and none starts with the right number.
  - One addition: at N=50, count at f=0 is 4/6. Count with no trace is partly answerable at small N, so "load-bearing for count" is firm at N=400 only.
- **SURGERY numbers:** 10/12 and 19/24 pooled; the same two 400-row traces propagate in both runs; 4/10 vs 1/14.
- **LLMFIX census** (12 semantic questions):
  - llm() used in 11/12;
  - **5,983 sub-calls**: 387, 129, 129, 2,156, 539, 539, 376, 376, 188, 0, 388, 776; median 381.5;
  - all sub-calls finish=stop; 0 timeouts; 0 sub-call errors; max sub-call latency 63.8 s;
  - 3 non-answers: 2 code-as-final after 6 executions, 1 "```python code block" parse failure.
  - The agent's own Python did raise exceptions: NameError, AttributeError and one TypeError.
  - Over all 30 questions: 21 runs used sub-calls.
  - Original `runs/oolong/agent-llm`: 0 sub-calls; ModuleNotFoundError in 12/12 semantic and 24/30 overall.
- **LLMFIX hybrid and structured rows reproduce:**

  | Regime | Exact | Official | Median tokens | Median sub-calls | Runs using sub-calls | Non-answers |
  | --- | --- | --- | --- | --- | --- | --- |
  | hybrid | 10/12 | 10.75 | 7.5k | 7 | 10/12 | 0 |
  | structured | 6/6 | 6.00 | 2.1k | 0 | 0/6 | 0 |

- **Not reproduced: the notebook's "1 TypeError (2-argument `ask`), recovered".** The only TypeError in the 30 llmfix transcripts is `data[""]` on a list ("list indices must be integers or slices, not str", 113010009). No `ask` argument error appears anywhere. Caveat: transcripts keep only the last 1,500 characters of stderr per execution.
- **LLMFIX scores:**
  - official 5.562/12; strict 5/12; median tokens 97,010 (3.9× read); max 409k;
  - answered-only on the same 9 ids: llmfix 5.562, read 6.562, agent-final 7.004, slice 7.000;
  - on the 8 ids answered by both llmfix and agent-final: 4.562 / 5.562 / 7.004.
- **OOLONG metric** (my independent implementation) matches the notebook to 2 decimals for all arms.
- **REALDEV:**
  - lookup medians 106 and 185 (ratio 1.75, slope 0.40);
  - scan ratios 4.26, 4.33, 5.30;
  - R/N in [3, 12] for 18/32 scans; sweeps 28/32;
  - per-op predictors 7.05, 10.43, 7.34 and lookup 115;
  - all 8 ratios match to 2 decimals. The error is only in the ×1.5 count (A1).
- **REALDEV prediction 3 reproduces partially** (median R/N of sweep scans by table, ordered by csv tokens per row):

  | Table | csv tokens/row | Median R/N (sweep scans) | n |
  | --- | --- | --- | --- |
  | Titanic | 8.0 | 8.0 | 5 |
  | Disneyland | 20.9 | 6.9 | 6 |
  | Boris | 21.0 | 3.6 | 2 |
  | Aircraft | 34.5 | 7.1 | 6 |
  | WorldBank | 35.8 | 7.7 | 6 |
  | Data | 41.6 | 12.4 | 3 |

  - The notebook lists 4 tables, with WorldBank at 9.0; I get 7.7 as the median. It omits Boris (3.6) and Data (12.4).
  - "Not ordered by csv tokens per row" still holds. But the densest table has the highest per-row cost, so "consistent with F4" is weaker than stated.
- **The "sum runs 9–22 tokens per row" range is approximate.** Sum sweep runs span 4.7–22.5, and one no-sweep run is at 0.4.

## C. Suggested fixes, in priority order

1. **REALDEV:** change 6/8 to 5/8 (62.5%) within ×1.5 in the notebook, FINDINGS F10 and PREREG H3c. State that dev was knife-edge and below the ≥ 70% rule (one cell at 1.502). Correct accuracy to 42/43.
2. **F5:**
   - add the marker-format and row-count caveats;
   - restate the mechanism as "recovery = re-reading the specific CSV row before finalizing";
   - drop "whenever a verification pass runs", because wide-0 verified against its own marks;
   - mark the F5↔F3 sweep link as a hypothesis.
3. **F3b/F3c:**
   - split the k0 sweeps into count 6/6 and exists 3/6 (at N=800: 2/3 clear no-sweep plus one partial);
   - add the k0-exists-800 caveat next to the k1 one;
   - restate or recompute the "11.5×" and the median-ratio column, with the method named.
4. **ZEROIV:** report the leading-list ids score, pop-out 10/18 vs in-vocab 3/18, as a secondary metric. Drop "too small to separate" for ids.
5. **F7 / H6d:**
   - replace "sampling noise, not a fixed bias" with "noise around a consistent spam over-assignment (9/9 non-zero tallies), size dependent on the agent-written instruction";
   - set the lower bound to 0%;
   - fix the trec mechanism text to "abbreviation under-assignment / description over-assignment";
   - correct the "2-argument ask TypeError" census line.
6. **F7 agent-final:** restrict "sampling estimator" to the spam windows. Note the comparison base rate (4/4 "more common than"). Report official numeric scores (read 2.125 ≥ agent-final 2.004). Correct the keyword census to 8/10.
7. **FINDINGS §4/§5:** remove "least accurate" (plain agent is lower) and "over-delegates".
8. **PREREG §4:** remove "empty gap", since 7 dev runs at N ≥ 200 lie in 1.62–3.19. Define the cell set behind "18 of 23".
9. **PREREG §8:** note the missing 2-vs-3 worker A/B, and use the 1-worker LLMFIX throughput (162 tok/s) for Study E.

---

## D. Full re-derived tables (exact n)

The blind record is `own_numbers.md`; its corrections note is at the bottom of that file.

### D1. Surgery (S1 = surgery.jsonl, S2 = surgery2.jsonl; 24 records each, repeat 0, 0 errors)

| Condition, rows | S1 correct | S1 deltas | S2 correct | S2 deltas |
| --- | --- | --- | --- | --- |
| control, 50 | 6/6 | 0 ×6 | 6/6 | 0 ×6 |
| control, 400 | 6/6 | 0 ×6 | 6/6 | 0 ×6 |
| corrupt, 50 | 5/6 | +1 ×1 (n50-narrow-0) | 6/6 | 0 ×6 |
| corrupt, 400 | 4/6 | +1 ×2 | 4/6 | +1 ×2 (n400-narrow-1, n400-wide-0, both runs) |

### D2. In-vocab vs pop-out needle (48 pairs: k5 24, k1 12, k0 12)

**Sweep counts, in-vocab vs pop-out** (discordant pairs in-vocab-only/pop-out-only in brackets):

| Set | n | Threshold 1.0 | Threshold 2.5 | Threshold 3.5 |
| --- | --- | --- | --- | --- |
| all | 48 | 38 vs 21 (18/1) | 36 vs 19 (18/1) | 36 vs 18 (19/1) |
| k5 | 24 | 21 vs 18 (4/1) | 21 vs 17 (5/1) | 21 vs 16 (6/1) |
| k1 | 12 | 7 vs 3 (4/0) | 6 vs 2 (4/0) | 6 vs 2 (4/0) |
| k0 | 12 | 10 vs 0 (10/0) | 9 vs 0 (9/0) | 9 vs 0 (9/0) |

- **Accuracy:** in-vocab 48/48 vs pop-out 47/48.
- **Median R, in-vocab / pop-out:** all 1,283.5 / 372.5; k5 1,517 / 1,098.5; k1 695.5 / 86.5; k0 1,220 / 117.
- **Zero-think** (N = 200/800, 72 per arm; strict, then leading-list):

  | Op | Pop-out strict | Pop-out leading-list | In-vocab strict | In-vocab leading-list |
  | --- | --- | --- | --- | --- |
  | ids | 4/18 | 10/18 | 1/18 | 3/18 |
  | count | 3/18 | — | 3/18 | — |
  | max | 1/18 | — | 2/18 | — |
  | sum | 0/18 | — | 0/18 | — |

### D3. OOLONG semantic (12 questions; my metric implementation)

| Arm | Official /12 | Strict | Answered | Numeric /4 | Comparison /4 | Label /4 | Median tokens |
| --- | --- | --- | --- | --- | --- | --- | --- |
| read-csv | 8.125 | 7 | 11 | 2.125 | 3 | 3 | 24,782 |
| slice-read | 8.987 | 8 | 11 | 2.987 | 3 | 3 | 22,098 |
| agent | 4.435 | 4 | 6 | 0.435 | 2 | 2 | — |
| agent-final | 9.004 | 9 | 10 | 2.004 | 3 | 4 | 33,348 |
| agent-llm (llmfix) | 5.562 | 5 | 9 | 1.562 | 3 | 1 | 97,011 |
| agent-llm (original, broken import) | 3.824 | 3 | 6 | 0.824 | 2 | 1 | — |

**Gold class counts** (from parquet):

| Window | Gold counts |
| --- | --- |
| spam-8192 | ham 75 / spam 54 |
| spam-32768 | spam 347 / ham 192 |
| trec-8192 | abbreviation 42, entity 40, location 35, numeric 28, description 23, human 20 |
| trec-16384 | description 69, numeric 68, entity 66, abbreviation 64, location 63, human 58 |

**Per-tally label error** (minimum mislabeled):

| Source | Window | Error |
| --- | --- | --- |
| llmfix | spam-8192 | 1, 2, 2, 13 (0.8–10.1%) |
| llmfix | spam-32768 | 0, 2, 2, 4, 14, 24 (0–4.5%) |
| llmfix | trec-8192 | 37, 34 (19.7%, 18.1%) |
| llmfix | trec-16384 | 54, 50 (13.9%, 12.9%) |
| agent-final hand-typed list | trec-8192 | 7.5 (4.0%; 185 labels) |

### D4. Truncation (6 items per cell; traces from p3 read-csv repeat 0)

| Op, rows | f = 0 | 0.25 | 0.5 | 0.75 | 1 | Original |
| --- | --- | --- | --- | --- | --- | --- |
| count, 50 | 4 | 3 | 4 | 2 | 6 | 6 |
| count, 400 | 0 | 0 | 1 | 0 | 6 | 6 |
| count2, 50 | 0 | 0 | 3 | 4 | 6 | 6 |
| count2, 400 | 0 | 0 | 0 | 1 | 5 | 5 |
| lookup, 50 and 400 | 6 | 6 | 6 | 6 | 6 | 6 |
| max, 50 | 5 | 5 | 6 | 6 | 6 | 6 |
| max, 400 | 6 | 4 | 5 | 6 | 6 | 6 |
| sum, 50 | 0 | 0 | 0 | 1 | 6 | 6 |
| sum, 400 | 0 | 0 | 0 | 0 | 5 | 5 |

f = 1 vs original, item level: 58 both correct, 2 both wrong, 0 discordant.

### D5. REALDEV (43 runs; accuracy 42/43; sweeps 28/43 overall, 28/32 scans)

| Op, N | n | Accuracy | Median R | Sweeps (>2.5) | Predicted | Observed / predicted |
| --- | --- | --- | --- | --- | --- | --- |
| count, 200 | 6 | 6/6 | 1,380 | 5/6 | 1,410 | 0.98 |
| count, 800 | 5 | 5/5 | 5,884 | 4/5 | 5,642 | 1.04 |
| sum, 200 | 6 | 6/6 | 2,611 | 6/6 | 2,086 | 1.25 |
| sum, 800 | 5 | 4/5 | 11,294 | 4/5 | 8,345 | 1.35 |
| max, 200 | 5 | 5/5 | 737 | 5/5 | 1,467 | 0.502 |
| max, 800 | 5 | 5/5 | 3,907 | 4/5 | 5,869 | 0.666 (×1.502) |
| lookup, 200 | 6 | 6/6 | 106 | 0/6 | 115 | 0.92 |
| lookup, 800 | 5 | 5/5 | 185 | 0/5 | 115 | 1.61 |

Within ×1.5: **5/8**. Within ×2: 8/8.

### D6. Throughput

| Step | Workers | Runs | Output tokens | Seconds | Aggregate tok/s | Per-stream tok/s |
| --- | --- | --- | --- | --- | --- | --- |
| IV (queue7) | 3 | 48 | 95,759 | 705 | **135.8** | 49.4 |
| REALDEV | 3 | 43 | 124,103 | 896 | 138.5 | 47.4 |
| P6 (minute-resolution stamps) | 2 | 36 | 46,977 | ~300 | ~157 | 86.1 |
| LLMFIX (4 ask_many threads) | 1 | 30 | 727,732 incl. sub-calls | 4,500 | 161.7 | — |
