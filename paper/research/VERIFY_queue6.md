# Independent re-derivation of the paper/ run numbers

Everything below was computed from the raw `runs/**.jsonl` files by the scripts in this folder (`t1.py` … `t9.py`,
plus shared helpers in `common.py`). The full output is in `raw_outputs.txt`. I wrote this section before opening any
`paper/*.md`. I made no model calls and edited no repo files.
- One possible side effect: `t2b.py` runs `import gen`, which may have refreshed the untracked bytecode cache
  `paper/__pycache__/gen.cpython-313.pyc` (mtime 13:19). Queue7 could also have done it, since `gen.py` changed for it.

Conventions:
- "total tokens" = sum over `calls` of input+output. Sub-calls are included where present, but in the end no run had any.
- "reasoning" = sum of `reasoning` over non-sub calls.
- Accuracy is `isCorrect` (the graded files use `gen.grade`, so lenient = strict).
- Every cell below is n=1 run per question (repeat 0) unless stated otherwise.

## 1. OOLONG (runs/oolong, 30 questions, the same ids in all 4 arms)

| arm | structured (n=6) | hybrid (n=12) | semantic (n=12) | overall | median total tok S / H / Sem / all |
|---|---|---|---|---|---|
| read-csv | 5/6 | 12/12 | 7/12 | 24/30 | 26,069 / 9,900 / 24,782 / 17,718 |
| agent | 6/6 | 11/12 | 4/12 | 21/30 | 2,164 / 3,404 / 25,789 / 3,727 |
| agent-llm | 6/6 | 11/12 | 3/12 | 20/30 | 2,395 / 5,471 / 20,076 / 6,473 |
| slice-read | 5/6 | 12/12 | 8/12 | 25/30 | 2,368 / 2,030 / 22,098 / 2,530 |

How each miss failed (wrong = a well-formed but wrong answer; non-answer = the final answer is a code block or `unknown`;
truncation = finish=length):

| arm | semantic misses | structured/hybrid misses |
|---|---|---|
| read-csv | 5: 4 wrong (77 vs 75, 345 vs 347, "less" vs "more common than", 12 vs 64), 1 truncation | structured: 1 truncation |
| agent | 8: **6 non-answers** (code block as final; all 6 after 6/6 executions, i.e. the budget ran out), 2 wrong (78 vs 75, 49 vs 64) | hybrid: 1 non-answer (a malformed "```python code block" reply with 0 executions) |
| agent-llm | 9: **6 non-answers** (code block as final, all after 6 executions), 3 wrong (337 vs 347, 27 vs 28, 50 vs 64) | hybrid: 1 wrong ("human being" vs "abbreviation") |
| slice-read | 4: 3 wrong (76 vs 75, "same frequency as", 59 vs 64), 1 truncation | structured: 1 non-answer ("unknown") |

**llm() usage in agent-llm:**
- 0 of 30 runs have any `sub: true` call.
- 24 of 30 transcripts contain `from llm import ask/ask_many` (ask_many in 21, ask in 3).
- In all 24, the execution output is `ModuleNotFoundError: No module named 'llm'`, and no llm block anywhere ran without
  an error.
- So **no run successfully called the model from code**. The agent-llm arm is in effect the agent arm plus a
  failed-import detour; its sub-call token accounting is vacuously zero.
- All 6 agent-llm semantic non-answers are runs that tried llm(), hit the error, and then fell back to printing rows
  until the 6-execution budget ran out.
- Root cause: `harness2.run_python` runs `python -I step.py`. Isolated mode leaves the script's directory off
  `sys.path`, so the `llm.py` written into the temporary directory can never be imported.

## 2. Zero-think probes (answer forced immediately after an empty trace, max 40 answer tokens)

zero-p3 (dev-p3, 400 rows, 6 questions × 4 samples per op; 67 of 168 samples finish=length):

| op | all samples | finish==stop only | length |
|---|---|---|---|
| lookup | 24/24 | 24/24 | 0 |
| max | 19/24 | 19/24 | 0 |
| count | 2/24 | 2/23 | 1 |
| count2 | 0/24 | 0/21 | 3 |
| sum | 0/24 | 0/2 | 22 |
| argmax | 0/24 | 0/2 | 22 |
| top3 | 0/24 | 0/5 | 19 |

- Median delta for count among stop samples is +8 (n=23); for count2 it is +40 (n=21).

zero-needle (k=5 targets, 3 questions × 3 samples per op×rows cell):

| op | 50 | 200 | 800 | 3200 |
|---|---|---|---|---|
| needle-ids, all | 9/9 | 2/9 | 2/9 | 1/9 |
| needle-ids, stop only | 9/9 | 2/3 | 2/2 | 1/1 |
| needle-max, all (stop) | 9/9 (9/9) | 0/9 (0/9) | 1/9 (1/8) | 3/9 (3/8) |
| needle-count, all (stop) | 3/9 (3/9) | 2/9 (2/9) | 1/9 (1/8) | 1/9 (1/9) |
| needle-sum, all (stop) | 0/9 | 0/9 (0/6) | 0/9 (0/7) | 0/9 (0/5) |

zero-maj (4 questions × 3 samples per rows×margin cell):

| op | rows | m=0.03 | m=0.15 | m=0.40 |
|---|---|---|---|---|
| majority | 200 | 6/12 | 7/12 | 12/12 |
| majority | 800 | 6/12 | 6/12 | 10/12 |
| maj-count, all (stop) | 200 | 1/12 (1/9) | 1/12 (1/12) | 0/12 (0/11) |
| maj-count, all (stop) | 800 | 0/12 (0/6) | 0/12 (0/3) | 0/12 (0/8) |

- **Majority has a yes-bias.** Every sample at m=0.03 (both sizes) answers "yes". At m=0.15 it answers "yes" 23/24
  times. "no" is produced correctly only at q=0.10 (m=0.40): 6/6 at 200 rows and 4/6 at 800. Accuracy at small margins
  is exactly what always saying "yes" would give.

**finish=length rows hold reasoning text, not an answer:**
- zero-p3: all 67 length outputs contain reasoning-style text ("We need answer total salary… Let's scan CSV rows…").
- zero-maj: all 23 do.
- zero-needle: 29 of 33 do.
- In other words, the model reopens its reasoning in the visible channel, and the 40-token cap cuts it off. These are
  non-answers, not wrong answers.
- 8 needle-ids length outputs (200: 2, 800: 4, 3200: 2) start with exactly the correct id list and only then continue
  reasoning (e.g. `"5,44,110,130,167We need answer…"`). Counting those, needle-ids is 4/9, 6/9 and 3/9 at 200, 800 and
  3200.
- 18 top3 length outputs and 2 sum length outputs start with a number that is wrong.

## 3. Forced-answer truncation (runs/probes/truncate.jsonl, 6 questions per op×rows, 1 sample per frac)

Only the fractions 0.25, 0.5 and 0.75 are in the file. There are no f=0 or f=1.0 rows. 8 of 180 rows are finish=length.

| op | rows | f=0.25 | f=0.5 | f=0.75 | original full trace (p3 rep0) |
|---|---|---|---|---|---|
| lookup | 50 | 6/6 | 6/6 | 6/6 | 6/6 |
| lookup | 400 | 6/6 | 6/6 | 6/6 | 6/6 |
| max | 50 | 5/6 | 6/6 | 6/6 | 6/6 |
| max | 400 | 4/6 | 5/6 | 6/6 | 6/6 |
| count | 50 | 3/6 | 4/6 | 2/6 | 6/6 |
| count | 400 | 0/6 | 1/6 | 0/6 | 6/6 |
| count2 | 50 | 0/6 | 3/6 | 4/6 | 6/6 |
| count2 | 400 | 0/6 | 0/6 | 1/6 | 5/6 |
| sum | 50 | 0/6 | 0/6 | 1/6 | 6/6 |
| sum | 400 | 0/6 | 0/6 | 0/6 | 5/6 |

The f=0 values at 400 rows are available only from zero-p3, which used a different sampling (4 samples):
lookup 24/24, max 19/24, count 2/24, count2 0/24, sum 0/24.

## 4. Majority with reasoning (runs/maj/read-csv, n=2 per cell, 48 runs, 0 truncated)

- Accuracy is 48/48 in every cell.
- Median reasoning tokens:

| rows | op | q0.10 | q0.35 | q0.47 | q0.53 | q0.65 | q0.90 | all |
|---|---|---|---|---|---|---|---|---|
| 200 | majority | 988 | 1,807 | 1,931 | 1,809 | 1,433 | 645 | 1,698 |
| 200 | maj-count | 1,780 | 1,050 | 2,286 | 2,145 | 2,368 | 1,146 | 1,888 |
| 800 | majority | 1,907 | 4,641 | 10,107 | 5,307 | 6,164 | 2,701 | 4,434 |
| 800 | maj-count | 3,878 | 7,652 | 10,755 | 8,723 | 9,899 | 5,039 | 5,844 |

- Majority cost depends on the margin: it is cheapest at q=0.1/0.9 and dearest near 0.5.
- Majority cost also grows with n. Going from 200 to 800 rows multiplies the median by 2.6 for majority and 3.1 for
  maj-count.
- Majority is cheaper than counting only modestly: 0.90× the count median at 200 rows and 0.76× at 800.
- The individual runs vary a lot. For example, 800 / q0.10 / majority has runs of 213 and 3,600 tokens.

## 5. Needle runs: cost per row is bimodal

Reasoning tokens per row, with accuracy:

| file | op | 50 | 200 | 800 |
|---|---|---|---|---|
| p6 (k=5) | needle-count | 3/3: 6.9, 7.2, 6.9 | 3/3: 5.2, 4.7, 6.0 | 3/3: 4.6, 6.5, **0.54** |
| p6 | needle-ids | 3/3: 5.7, 7.6, 11.0 | 3/3: 4.5, 3.2, 6.8 | 2/3: 4.3, **0.40 (wrong)**, 7.5 |
| p6 | needle-max | 3/3: 3.6, 12.1, 7.2 | 3/3: 5.4, **0.98**, 6.0 | 3/3: **0.65, 0.51, 0.43** |
| p6 | needle-sum | 3/3: 8.9, 8.5, 15.2 | 3/3: 5.6, 7.1, 6.8 | 3/3: **1.15**, 4.4, 5.5 |
| p6b k1 | needle-count | – | 6/6: **0.50**, 4.6, 5.7, 4.4, 6.7, 5.5 | 6/6: **0.16, 0.15, 1.62**, 4.2, 6.2, **0.23** |
| p6b k1 | needle-exists | – | 6/6: 0.25–0.33 | 6/6: 0.07–0.09 |
| p6b k0 | needle-count | – | 6/6: 0.56–0.87, one 6.29 | 6/6: 0.13–0.33 |
| p6b k0 | needle-exists | – | 6/6: 0.20–0.67 | 6/6: 0.06–0.21 |

- Pooled over all 84 runs, the cost per row is clearly **bimodal**. One cluster sits at ≤1.6 tok/row (absolute cost
  about 40–1,300 tokens, roughly independent of n). The other sits at 3.2–15 tok/row, a full scan. No run falls between
  1.62 and 3.19.
- In p6, 7 of 36 runs are in the cheap mode. All 7 are at 800 rows except one at 200. In p6b/k1, needle-count is cheap
  in 5 of 12 runs, and exists is always cheap. In k0, count is cheap in 11 of 12 runs.
- So the "≈5–7 tok/row" figure describes only the scan mode. It is not a per-row constant for the task.

How the model finds the target rows:
- Sources:
  - traces read by hand: p6 n50-0 count, n50-2 ids, n200-0/1 count, n800-0 count/ids/max, n800-1 count/ids, n800-2
    count/sum; p6b/k1 n800-0/2/4 count, n200-0 exists;
  - a positional classifier over all 36 p6 traces (`t5d.py`).
- The classifier compares where each target id is first mentioned in the trace with where that id sits in the table:
  - "recall-first" means the targets are mentioned close together, regardless of how far apart they are in the table;
  - "found-in-scan" means mention positions track table position.
  - It is approximate: it labels n800-0 count "found-in-scan", but reading that trace shows recall-first with
    out-of-order listing.
- **Two discovery strategies both occur, and which one appears depends on N.**
  - **Recall first, then optionally verify.** The model writes out the target rows directly, with full row contents,
    before any enumeration, and then either stops or runs a full row-by-row verification sweep that re-finds the same
    rows.
    - Examples: "Row 142…, Row 276…, Row 378…, Row 676…, Row 776…" (p6 n800-2 count), "In CSV I saw row 47"
      (k1 n800-4), "I see SKU-199 appears once at row 230" (k1 n800-1).
  - **Scan as discovery.** The model starts at row 1 and finds the targets during the pass.
    - Examples: "3 Patricia Davis email node-99 -> yes id 3 … 14 … -> yes id 14" (n50-2 ids); "1 SKU-104 / 2 SKU-119 / …"
      (n800-1 count); also n800-0 ids.
- Counts by N in p6, using the classifier:

  | N | recall-first + sweep | recall only (no sweep) | found during scan | mixed |
  |---|---|---|---|---|
  | 50 | 4 | 0 | 7 | 1 |
  | 200 | 8 | 1 | 3 | 0 |
  | 800 | 5 | 5 | 2 | 0 |

  - The N=800 row is hand-corrected. The classifier labelled 3 no-sweep traces (n800-0 max, n800-1 ids, n800-1 max)
    "found-in-scan" or "mixed" only because they list targets out of order. They have no enumeration, so they are
    recall.
  - I also reclassified n800-0 count as recall-first after reading it.
  - So at N=50 the scan is usually the discovery path. At N≥200 recall-first dominates (19 of 24 runs; scan as
    discovery in 5 of 24), and the sweep, when it happens, is mostly verification.
- A failed recall can hand off to a scan. In p6 n200-0 count, the model recalls id 5, wrongly recalls id 40, abandons
  the recall and counts during a scan from row 1 ("5 City99 -> count 1 … 44 City99 -> count 2").
- Partial sweeps exist. k1 n800-2 recalls row 400, lists hosts in 100-row blocks to about row 500, then writes
  "501-600 no node-99 likely. 601-700 no. 701-800 no."
- Existence questions never scan (24/24 under 0.7 tok/row). Absent-target (k0) count questions scan in only 1 of 12 runs.
- The cheap mode is not error-free. p6 n800-1 needle-ids recalled 358 instead of 558, did not scan, and was wrong.

## 6. JSON-compact vs CSV (format vs p3 repeat 0; 24 paired ids, all 400 rows)

| subset | n | mean Δ reasoning/row (JSON−CSV) | sd | SE | median | pairs with JSON > CSV |
|---|---|---|---|---|---|---|
| non-lookup | 18 | −0.60 | 3.89 | 0.92 | −0.33 | 8 |
| all | 24 | −0.46 | 3.35 | 0.68 | −0.03 | 9 |
| count | 6 | +0.25 | 4.34 | 1.77 | +0.69 | 4 |
| sum | 6 | −0.35 | 4.10 | 1.67 | +0.05 | 3 |
| max | 6 | −1.71 | 3.66 | 1.49 | −2.47 | 1 |
| lookup | 6 | −0.04 | 0.08 | 0.03 | −0.03 | 1 |

- Input tokens: the JSON median is 27,433 and the CSV median is 9,798. JSON is 2.80× the CSV median (mean per-pair
  ratio 2.87); per pair the range is about 3.0× on narrow tables and 2.7× on wide ones.
- Accuracy is 23/24 for both formats, on different items.
- With n=1 per format and per-pair sd ≈ 3.9 tok/row, the difference in reasoning per row is indistinguishable from 0
  (95% CI ≈ −2.4 to +1.2). Any effect of format on reasoning would have to be smaller than run-to-run noise, which I
  cannot measure here because p3 has only repeat 0.

## 7. Choice, tiny tables (16 and 24 rows, k=3 needles, 24 questions)

| arm | acc | choice field | median output | median total | median reasoning |
|---|---|---|---|---|---|
| read-csv | 24/24 | – | 181 | 669 | 169 |
| agent | 24/24 | – | 259 | 1,827 | 97 |
| choice | 24/24 | code 23, read 1 | 256 | 1,676 | 52 |
| choice-price | 24/24 | code 20, read 4 | 235 | 1,831 | 56 |

- Correctness is equal for every question, since everything is correct.
- On output tokens, read-csv is cheaper on 19 of 24 questions and agent on 5. On total tokens, read-csv is cheaper on
  **24 of 24**, typically 2–3.5× cheaper (e.g. 529 vs 1,731).
- choice picked the total-token-cheaper option (read) on 1 of 24 questions; choice-price did so on 4 of 24.
- choice-price's 4 "read" picks: 16-row max ×2, 16-row sum ×1 and 24-row ids ×1.
- None of the choice-arm runs used both tools.

## 8. Trace surgery (runs/probes/surgery.jsonl)

- The file holds 24 rows: 12 count questions × {control, corrupt} × **1 repeat** (only rep 0 is present).

| rows | control correct | corrupt correct | corrupt Δ=+1 |
|---|---|---|---|
| 50 | 6/6 | 5/6 | 1/6 |
| 400 | 6/6 | 4/6 | 2/6 |
| total | 12/12 | 9/12 | 3/12 |

- `mentions_line` is true in 9 of 12 corrupt continuations and 0 of 12 controls. It is a weak test: it only checks
  that the row number appears.
- surgery2.jsonl, which I was not asked to compute, gives: 50 rows, control 6/6 and corrupt 6/6; 400 rows, control 6/6
  and corrupt 4/6 (Δ=+1 ×2).
- Pooled over both files, the +1 propagates in 5 of 24 corruptions (21%); 50-row: 1/12, 400-row: 4/12.

## 9. Max questions at 400 rows (data/gen/dev-p3)

| id | gold | global rank in column (of 400) | in global top-5 | zero-think |
|---|---|---|---|---|
| n400-narrow-0 | 199,250 | 3 | yes | 4/4 |
| n400-narrow-1 | 4,972 | 1 | yes | 4/4 |
| n400-narrow-2 | 8,879 | 5 | yes | 3/4 |
| n400-wide-0 | 199,008 | 4 | yes | 4/4 |
| n400-wide-1 | 4,955 | 4 | yes | 0/4 (always 4706) |
| n400-wide-2 | 8,948 | 2 | yes | 4/4 |

- **All 6 golds are in the global top-5.** Only one of them is the global max. The model does filter, since it answers
  the filtered max when that is ranked 2nd to 5th. But the filtered max is always one of the very largest values in the
  column (54–66 of the 400 rows match the filter), so "pick the largest salient value with the right
  label" is enough.
- The zero-think max success (19/24) is therefore not evidence of a general O(1) filtered max over arbitrary data.

---

# Discrepancies, overclaims and unsupported interpretations

Compared against `LAB_NOTEBOOK.md` and the "Queue6 dev results" table in `OPTION_SPACE.md`:

- **There is no 13:40 entry.** The latest entries are 13:10 (queue6 analysis), 13:25 (queue7 / SURGERY2) and 13:30
  (REALDEV predictions, which contain no data). I checked the 13:10 and 13:25 entries.
- The notebook's timestamps run ahead of the file mtimes, which are 13:21–13:23 EST.

Most numbers reproduce exactly:
- the OOLONG table and miss split;
- the ZERO, TRUNC and MAJ medians;
- the P6 sweep counts;
- FORMAT mean −0.6, SE 0.92;
- the CHOICE counts and oracle;
- SURGERY and SURGERY2.

The problems are in interpretation.

## Major

1. **agent-llm: "`llm()` was called 0/30 times … replicates 'offered sub-calls go unused'"**
   - Where: notebook 13:10, and OPTION_SPACE S5 ("`llm()` was used 0/30 times on OOLONG").
   - **This is wrong.**
     - 24 of 30 runs *did* write `from llm import ask/ask_many` (ask_many in 21, ask in 3).
     - All 24 got `ModuleNotFoundError: No module named 'llm'`.
     - The cause is that `run_python` runs `python -I step.py`. `-I` leaves the script's directory and cwd off
       `sys.path`, so `tmp/llm.py` cannot be imported.
   - The model tried to use the sub-call tool, and the harness broke it. This is a harness bug, not a policy finding.
   - Consequences:
     - (a) Drop "sub-calls go unused" from S5.
     - (b) agent-llm is not "effectively a second agent sample". It is an agent sample whose advertised tool crashes.
       All 6 of its semantic non-answers are runs that tried llm(), crashed, and then fell back to printing rows until
       the exec budget ran out.
       - Whether the crash *lowered* accuracy cannot be identified from these runs. The plain agent arm, with no llm
         tool at all, has the same 6 semantic budget non-answers (4/12 vs 3/12).
     - (c) No hybrid code+LLM condition has actually been measured.
     - (d) Any rerun of agent-llm (or any arm that imports a helper from the work dir) needs `-I` removed or
       `PYTHONPATH`/`sys.path` set.
   - The earlier evidence in the S5 row ("`ask()` never used", on the semantic tables) should be checked for the same bug.

2. **Zero-think majority: "majority is perceived in one pass only at wide margins" and "chance at 0.03 and 0.15"**
   - What the data show is a **response bias, not chance-level discrimination.**
     - The model answers "yes" in 47 of 48 samples at margins of 0.03 and 0.15.
     - At margin 0.4, the q=0.9 ("yes") items are right because of the bias alone.
   - The only discriminating evidence is "no" at q=0.10: 6/6 at 200 rows and 4/6 at 800.
     - That rests on 2 tables × 3 samples per size, on one side of the scale.
     - At q=0.35 the model says "no" in 1 of 12 samples.
   - The claim should read: "says 'no' only when the minority share is ~10%; otherwise always 'yes'."
   - The comparison to ensemble or numerosity perception is an interpretation, not a result.

3. **ZERO needle-ids "9/9 at N=50; when clean, 2/3, 2/2 and 1/1 at N = 200, 800, 3,200"**
   - Restricting to clean finishes keeps only 3/9, 2/9 and 1/9 of the samples, so the conditioning is heavily selective.
   - Graded over all samples, it is 2/9, 2/9 and 1/9.
   - If length-finish outputs that *begin with* the exact correct id list are also counted, it is 4/9, 6/9 and 3/9.
   - So "lists 5 pop-out ids in one pass" holds at N=50. At N≥200 it holds for only about a third to two-thirds of
     samples.
   - The OPTION_SPACE wording "(9/9 at N=50) but cannot count them (3/9)" is accurate only at N=50.
   - All finish=length rows I examined (and every length row in zero-p3 and zero-maj) contain reasoning text. Excluding
     them as non-measurements is correct, but the all-sample rate should be shown next to the clean rate.

4. **"Sweeps did not buy accuracy (48/48)" (P6/EXIST, S8)**
   - The 48/48 covers only k0/k1, where accuracy is at ceiling.
   - The **only error among all 84 needle runs** was a *no-sweep* run: p6 n800-1 needle-ids, 0.40 tok/row. It recalled
     358 instead of 558 and stopped.
   - Among k=5 runs, using the write-up's >1 tok/row sweep rule: no-sweep 1/6 wrong, sweep 0/30 wrong.
     - The 1.15 tok/row run counts as a sweep under that rule.
     - Under a full-sweep rule it is 1/7 vs 0/29.
   - That is tiny n, but it is the only evidence in either direction, and it points the other way from the claim.

## Moderate

5. **Ranges of the bimodal cost per row**
   - The write-up says "0.1–0.5 (no sweep) vs 4–7 (sweep)". The observed ranges are:
     - cheap mode: 0.06–1.62 (p6 cheap runs 0.40–1.15);
     - sweep mode: 3.19–15.2 (50-row runs reach 15.2; 200/800 sweeps 3.2–7.5).
   - The 1.62 run (k1 n800-2) is a **partial** sweep. It lists hosts in 100-row blocks up to about row 500, then writes
     "501-600 no node-99 likely. 601-700 no. 701-800 no."
   - The rule ">1 tok/row = sweep" counts it as a sweep. That gives k1 N=800 3/6, which would be 2/6 under a
     full-sweep definition.
   - So there is a third, partial mode.

6. **"The model retrieves out-of-vocabulary targets in parallel"**
   - The quote "I see SKU-199 appears once at row 230" exists (p6b/k1 n800-1 needle-count).
   - The write-up presents recall-then-optional-sweep as *the* mechanism. It is one of two, and which one appears
     depends on N (section 5).
     - At N=50, 7 of 12 p6 traces discover the targets *during* a row-1-onward scan, against 4 that recall first.
     - At N≥200, recall-first dominates (19 of 24), but 5 of 24 are still scan-as-discovery (3 at N=200, including
       n200-0 count where the recall failed; 2 at N=800: n800-1 count and n800-0 ids).
   - So "the linear part is an optional sweep" holds mainly at N≥200. At N=50 the linear part is often the search
     itself.
   - "Parallel" is an inference about mechanism. The trace shows only that the targets are written out without visible
     serial enumeration.
   - The zero-reasoning needle data (item 3) show that one-pass retrieval is unreliable at N≥200, so some reasoning-time
     computation still matters.

7. **TRUNC: no f=1.0 forced-answer control, and no f=0 point at N=50**
   - OPTION_SPACE justifies dropping f=1 with "f=1 is the original answer". The original free-running answer is not the
     same procedure as a forced answer injected after `<|end_message|>` via raw completions.
   - That forced channel itself causes length finishes: 8/180 in TRUNC (6 of them sum) and 67/168 in ZERO.
   - Without f=1 forced, part of the sum/count drop could be an artifact of the forced-answer method.
   - f=0 is covered by ZERO only at N=400.
   - The ordering lookup > max > count > sum is clear. The claim that the count and sum traces are "load-bearing" needs
     that control.
   - Count at N=50 is not monotone in f (3/6, 4/6, 2/6).

8. **MAJ "inverse-U in q" and "maj-count shows the same shape"**
   - Every cell is a median of **n=2**, with very wide spreads:
     - 800/q.10 majority: 213 vs 3,600;
     - 800/q.47 majority: 4,482 vs 15,732;
     - 800/q.35 maj-count: 11,227 vs 4,076.
   - At 200 rows, maj-count is not inverse-U: q.35 is its cheapest cell at 1,050, below q.10 at 1,780.
   - "Looks like enumerating the rarer class" has no trace evidence in the write-up.
   - Supported: cost grows with N in every cell (median ×2.6 for majority, ×3.1 for maj-count), so the conclusion "not
     N-independent" holds.

9. **FORMAT: "S1's b term is falsified"**
   - The numbers reproduce: mean −0.60, sd 3.89, SE 0.92 over the 18 scan questions; input tokens 27.4k vs 9.8k (2.8×).
   - Against +2.3, the gap is about 3.2 SE; against +6, it is far larger.
   - Caveats:
     - each side is a single run;
     - the CSV side is p3 repeat 0, so run-to-run noise is not separated from item noise;
     - JSON changes more than token count (keys repeat on every row, so the extra tokens are predictable and skippable).
   - "Falsified as an input-token effect for this manipulation" is fine for a dev result. A general claim that "tokens
     per row do not matter" is not.
   - "Width raises cost" is only weakly visible in unpaired p3 medians: narrow 7.5–7.8 vs wide 8.5–8.75 reasoning tok/row
     at 50 and 400 rows, n=12 each.

10. **CHOICE regret "≈77 output tokens, ≈1,150 total tokens, ≈2.4 s per question"**
    - This is computed as the agent-arm median minus the read-arm median, not as the choice arm's cost against the
      oracle.
    - Per question, the choice arm's regret against min(read, agent) is:
      - total tokens: median 1,095, mean 1,544;
      - output tokens: median 136, mean 113;
      - median wall: 5.6 s vs read 3.0 s.
    - For choice-price: total regret median 1,184; output regret 82; wall 4.2 s, so about 1.2 s of regret.
    - The total-token figure is about right. The output and latency figures differ by arm.
    - Over-coding is clear on a total-token basis (read is cheaper on 24/24). On an output basis code is cheaper on 5/24,
      so the size of the "policy gap" depends on the price basis, including cached-input pricing.

## Minor and confirmations

11. **OOLONG miss classification is incomplete outside the semantic questions.**
    - agent's hybrid miss is a malformed non-answer (0 executions), not a wrong answer.
    - slice-read's structured miss is "unknown" (a non-answer).
    - read-csv's structured miss is a truncation.
    - The semantic split in the notebook matches mine exactly.

12. **ZERO P3 max confound: confirmed.**
    - All 6 golds are in the column's global top-5 (ranks 3, 1, 5, 4, 4, 2). Only one is the global max.
    - The model does apply the filter among the top values: it answers correctly at ranks 2–5.
    - Needle-max gold ranks are 26–439 at N≥200, against 1, 8 and 6 at N=50 (where it scores 9/9). That supports the
      write-up's contrast.

13. **SURGERY / SURGERY2: everything reproduces.**
    - SURGERY: corrupt 9/12, control 12/12.
    - The mention split: 2 recovered without mentioning, 1 propagation without mentioning.
    - SURGERY2: corrupt 10/12.
    - The same 400-row traces (narrow-1, wide-0) propagate in both runs.
    - Propagation: yes-marked cuts 4/10, unmarked 1/14.
    - Only rep 0 exists, despite the `--repeats 2` default.
    - `mentions_line` only checks for the row number, which is a weak signal.

14. **"Structured: code is exact at about 1/12 of read's tokens"**: confirmed, 2,164 vs 26,069. Hybrid slice-read at
    2.0k vs 9.9k is also confirmed.

15. **"Absent targets cost about 130 tokens at N=800"**: confirmed. k0 count median 134.5 and exists 117 at 800, with
    24/24 correct. "Exists costs about 60 tokens flat" holds for k1 (50–73).

16. **OPTION_SPACE says "TRUNC at f=0 is covered by ZERO".** That is true only at N=400.
