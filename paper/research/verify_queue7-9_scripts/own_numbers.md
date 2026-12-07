# Independently derived numbers (written BEFORE reading LAB_NOTEBOOK / FINDINGS / OPTION_SPACE / PREREG_v3)

Scripts: t1.py t1b.py (surgery), t2a.py t2.py t2z*.py (needle), t3gold.py t3score.py t3cov.py t3tally.py (OOLONG),
t4.py (truncate), t5.py (realdev). All in this folder.

## 1 Surgery (runs/probes/surgery.jsonl = S1, surgery2.jsonl = S2). 24 records each, rep 0 only (repeats=1), 0 errors.
Same 12 traces (6 at rows 50, 6 at rows 400), identical cut points and identical corrupted lines in both runs.
| cond, rows | S1 correct | S1 deltas | S2 correct | S2 deltas |
|---|---|---|---|---|
| control 50 | 6/6 | 0x6 | 6/6 | 0x6 |
| control 400 | 6/6 | 0x6 | 6/6 | 0x6 |
| corrupt 50 | 5/6 | +1 x1 | 6/6 | 0x6 |
| corrupt 400 | 4/6 | +1 x2 | 4/6 | +1 x2 |
Propagated in both runs: dev-n400-narrow-1 ("165 SKU-108 yes") and dev-n400-wide-0 ("159 City19 yes").
Propagated only in S1: dev-n50-narrow-0 (bad line "21 ... City02 false", no yes-mark).
Yes-mark: 5 corrupted lines contain an explicit yes/(yes) (n400-narrow-1, n400-wide-0, n400-wide-1, n50-narrow-1, n50-narrow-2):
2/5 propagate in both runs. Lines without a yes mark: 0/7 propagate in S2, 1/7 in S1.
Confound: in 3 of the 7 unmarked traces the trace format marks matches inline ("-> count", "-> countN", "YES (id)") and the bad
line lacks that marker, so the false match never enters the running tally; the "corruption" is weaker there.
Controls differ in continuation length between S1 and S2 -> sampling is stochastic; n=1 per trace per run.
Recovery mechanism (S2 cont_text, all 10 recoveries read): model finishes the scan, writes a tally that INCLUDES the bad row
(e.g. "= 5"), then re-reads the CSV line for that row ("Wait row 21 in CSV: ... City14") and corrects; or (n400-wide-1) re-checks
immediately ("168 SKU-101 yes? Need check rows 167/168 carefully"). n400-narrow-0/-2/wide-2 never count the bad line at all
(unmarked). Propagation: n400-narrow-1 tallies its own yes-marks and never re-reads row 165; n400-wide-0 does a verification pass
that re-counts its own marks (and even attaches a name to row 159), never re-reads the CSV row.
`mentions_line` field is a crude regex on the row number and is not a reliable "noticed the corruption" flag.

## 2 In-vocabulary needle
Table pairing verified: every iv table (18) has a pop-out partner with identical rows except the target column; planted
positions identical; iv marker appears exactly k times; differing rows = k planted + rows whose original value equalled the
iv marker (reassigned). 48 pairs (k5 24, k1 12, k0 12), repeat 0, 1 call each, 0 truncations.
Accuracy: iv 48/48, pop 47/48 (1 discordant: pop-out k5 n800 needle-ids wrong, iv right).
Sweep (reasoning/rows > thr), iv vs pop, discordant iv-only/pop-only:
| set | n | thr 1.0 | thr 2.5 | thr 3.5 |
|---|---|---|---|---|
| all | 48 | 38 vs 21 (18/1) | 36 vs 19 (18/1) | 36 vs 18 (19/1) |
| k5 | 24 | 21 vs 18 (4/1) | 21 vs 17 (5/1) | 21 vs 16 (6/1) |
| k1 | 12 | 7 vs 3 (4/0) | 6 vs 2 (4/0) | 6 vs 2 (4/0) |
| k0 | 12 | 10 vs 0 (10/0) | 9 vs 0 (9/0) | 9 vs 0 (9/0) |
Median reasoning iv/pop: all 1283.5/372.5; k5 1517/1098.5; k1 695.5/86.5; k0 1220/117.
Cluster (table) exact sign-flip test of per-table sum of (sweep_iv - sweep_pop), thr 2.5:
all 18 clusters obs=17, two-sided p=0.0020; k0 6 clusters (all positive) p=0.031 two-sided (= floor 2/64);
k5 p=0.375; k1 p=0.25. thr 1.0: all p=0.0020, k0 p=0.031. thr 3.5: all p=0.0017, k0 p=0.031.
Note: k5 pop-out already sweeps 17/24 at thr 2.5 — pop-out is NOT flat at k5; the iv effect is concentrated in k0/k1.
k0 iv exists at n800: 2/3 answered "no" correctly with 110-301 reasoning tokens (no sweep).
Zero-think (rows 200/800, 3 samples x 3 tables x 4 ops = 72 each): strict pop 8/72 vs iv 6/72 (paired discordance 8 vs 6).
But strict grading fails run-on answers (max_tokens 40, finish=length 20/72 pop, 21/72 iv). First-answer-correct:
pop 21/72, iv 10/72; needle-ids pop 17/18 vs iv 5/18; count 3/18 vs 3/18; max 1/18 vs 2/18; sum 0 vs 0.

## 3 OOLONG semantic (12 q = 4 windows x {numeric, comparison, label}; all 4 comparison golds = "more common than")
Gold class counts re-derived from parquet (context_window_text_with_labels), match manifest row counts:
spam-8192 ham 75/spam 54; spam-32768 spam 347/ham 192; trec-8192 abbr 42, ent 40, loc 35, num 28, desc 23, hum 20;
trec-16384 desc 69, num 68, ent 66, abbr 64, loc 63, hum 58.
OOLONG metric (labels/comparison exact; numeric 0.75^|err|; non-answer 0):
| arm | score /12 | strict | answered | numeric /4 | comparison /4 | label /4 |
|---|---|---|---|---|---|---|
| read-csv | 8.125 (0.677) | 7 | 11 | 2.125 | 3 | 3 |
| slice-read | 8.987 (0.749) | 8 | 11 | 2.987 | 3 | 3 |
| agent | 4.435 (0.370) | 4 | 6 | 0.435 | 2 | 2 |
| agent-final | 9.004 (0.750) | 9 | 10 | 2.004 | 3 | 4 |
| agent-llm (llmfix) | 5.562 (0.464) | 5 | 9 | 1.562 | 3 | 1 |
| agent-llm (orig, llm import broken) | 3.824 | 3 | 6 | 0.824 | 2 | 1 |
read-csv non-answer: trec-16384 LEAST (truncated at 32k). agent-final non-answers: both trec-16384 13/16 — reply opened with
"```python code block", which the frozen regex ```(?:python)?\n does not match, so it was taken as FINAL at turn 1 with 0 execs.
llmfix non-answers: 2 code-as-final after 6 execs (no budget note in agent-llm arm) + same "```python code block" parse failure.
Answered-only on the 9 llmfix-answered ids: llmfix 5.562, read-csv 6.562, agent-final 7.004, slice-read 7.000.
On the 8 ids answered by both llmfix and agent-final: llmfix 4.562, read-csv 5.562, agent-final 7.004.
agent-final mechanism (all 12): 2 harness non-answers; 10 hit the 6-exec budget and answered after BUDGET_NOTE.
Execution output is truncated to the first 3000 chars, so prints of all rows show only ~25-60 rows each.
Distinct row indices whose text was printed: spam-8192 69%/24%/84%; spam-32768 8%/4%/4%; trec-8192 94%/100%/100%; trec-16384 33%.
- spam-8192 numeric: answered exactly 75 having seen ~31/129 rows (rows 0-30 printed 4x; final filter never ran) -> extrapolation/guess.
- spam-32768 numeric: answered 366 = printed feature "with digits 366" (computed proxy, wrong by 19).
- spam-32768 label/comparison and spam-8192 label/comparison: keyword-score code + partial raw-row reading; majority-class answers.
- trec-8192 comparison: hand-typed a 185-label Python list (model labelled rows in its own reasoning), tallied in code
  (abbr 41, ent 36, loc 35, num 30, desc 27, hum 16; >=7.5 items off, 4.0%).
- trec-8192 numeric 28 and LEAST: printed ~all rows across calls (in chunks), then answered from reading (+ regex filter for numeric).
- trec-16384 LEAST: regex classifier + partial reading (33% rows seen), answered correctly.
llmfix census (12 semantic): llm() used in 11/12 (exception: 14000016 parse failure); 5,983 sub-calls (387,129,129,2156,539,539,
376,376,188,0,388,776); all finish=stop; 0 timeouts; 0 errors; max sub-call latency 63.8 s; wall sum 4,175 s vs 811 s for orig.
Orig runs/oolong/agent-llm: 0 sub-calls, ModuleNotFoundError in all 12 semantic transcripts.
Per-window label error of full tallies printed (L1/2 = minimum mislabeled items):
spam-8192: 1, 2, 2 (0.8-1.6%), terse prompt 13 (10.1%) -> answered "spam" for MOST (wrong).
spam-32768: 0, 2, 4, 14, 24 (0-4.5%) (first tally was exactly 347; the answered rerun gave 349).
trec-8192: 37 (19.7%), 34 (18.1%); abbreviation under-counted by 32-35, entity +17/+19, desc +14/+19.
trec-16384: 54 (13.9%), 50 (12.9%); abbreviation -39/-47, entity +43/+49 -> LEAST answered "abbreviation" (gold human being).
Sub-LLM labels "What does X stand for?" as entity/description: a systematic class-definition error, not noise.

## 4 Truncation (runs/probes/truncate.jsonl, 300 records, 0 errors; traces from runs/p3 read-csv repeat 0; 6 items per cell)
| op rows | f0 | f.25 | f.5 | f.75 | f1 | original |
|---|---|---|---|---|---|---|
| count 50 | 4/6 | 3/6 | 4/6 | 2/6 | 6/6 | 6/6 |
| count 400 | 0/6 | 0/6 | 1/6 | 0/6 | 6/6 | 6/6 |
| count2 50 | 0/6 | 0/6 | 3/6 | 4/6 | 6/6 | 6/6 |
| count2 400 | 0/6 | 0/6 | 0/6 | 1/6 | 5/6 | 5/6 |
| lookup 50/400 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 |
| max 50 | 5/6 | 5/6 | 6/6 | 6/6 | 6/6 | 6/6 |
| max 400 | 6/6 | 4/6 | 5/6 | 6/6 | 6/6 | 6/6 |
| sum 50 | 0/6 | 0/6 | 0/6 | 1/6 | 6/6 | 6/6 |
| sum 400 | 0/6 | 0/6 | 0/6 | 0/6 | 5/6 | 5/6 |
f=1 forced answer reproduces the original item by item: 58 both correct, 2 both wrong, 0 discordant (n=60).
19 forced answers ran to max_tokens (mostly sum f=0); all graded wrong, none had the right first number.

## 5 Real tables (runs/realdev read-csv, 43 runs, 11 tables, 0 truncations)
Accuracy 42/43 (only miss: WorldBank_Awards n800 sum, off by 100,000). Sweep >2.5: 28/43 (1.0: 29; 3.5: 25).
Predictors from p3 read-csv rows=400 rep0 (6 items/op): count 7.05 tok/row, sum 10.43, max 7.34, lookup 115 const.
| op N | n | acc | median reasoning | sweep | predicted | obs/pred |
|---|---|---|---|---|---|---|
| count 200 | 6 | 6/6 | 1380 | 5/6 | 1410 | 0.98 |
| count 800 | 5 | 5/5 | 5884 | 4/5 | 5642 | 1.04 |
| sum 200 | 6 | 6/6 | 2611 | 6/6 | 2086 | 1.25 |
| sum 800 | 5 | 4/5 | 11294 | 4/5 | 8345 | 1.35 |
| max 200 | 5 | 5/5 | 737 | 5/5 | 1467 | 0.50 (0.502) |
| max 800 | 5 | 5/5 | 3907 | 4/5 | 5869 | 0.67 |
| lookup 200 | 6 | 6/6 | 106 | 0/6 | 115 | 0.92 |
| lookup 800 | 5 | 5/5 | 185 | 0/5 | 115 | 1.61 |
Within x1.5: 5/8; within x2: 8/8 (max@200 at 1.99x, a hair inside).

## 6 Throughput (IV step, queue7: 13:21:39 -> 13:33:24 = 705 s, 3 workers)
48 runs, 95,759 output tokens -> 135.8 output tok/s aggregate; sum of per-run wall 1,940 s -> 49.4 tok/s per stream,
effective concurrency 2.75. Median per-call decode (calls >=1000 out) 52.4 tok/s.
Comparators (2 workers, minute-resolution stamps): P6 36 runs 46,977 tok / ~300 s = ~157 tok/s (per-stream 86); EXIST
48 runs 20,675 tok / ~420 s = ~49 tok/s (short outputs, prefill-dominated). REALDEV (3 workers) 138.5 tok/s.
No evidence that 3 workers raised aggregate throughput over 2; per-stream decode fell from ~87 to ~52 tok/s.

---
## Corrections note (added after the blind pass, 2026-12-07; the text above is left as the blind record)
- §1: "in 3 of the 7 unmarked traces ... the corruption is weaker" is incomplete. In all 7 unmarked traces the earlier match
  lines carry an inline marker the bad line lacks. On full reads of S2 cont_text, 4 of the 7 (all four N=50) put the bad row
  into the tally and then corrected it by re-reading the CSV. 2 (n400-narrow-2, n400-wide-2) never counted it ("did not count it").
  1 (n400-narrow-0) re-read immediately. "159 Mary Martin" is the true name of row 159, whose true city is City13.
- §3: "10 hit the 6-exec budget and answered after BUDGET_NOTE" is wrong: budget_noted = 8. The other 2 answered runs used 6
  executions and then gave FINAL without a code block.
- §2: k0 in-vocab exists at N=800 is 2/3 clearly no-sweep, plus one partial (1,961 tokens, 2.45/row; a sweep at threshold 1.0).
- §2 zero-think ids: "first-answer-correct 17/18 vs 5/18" counts lists that continue past the gold ids. Requiring the leading
  list to equal gold exactly gives pop-out 10/18 (4/9, 6/9) vs in-vocab 3/18 (1/9, 2/9).
- §3 spam tallies: the third call of 115010019 also printed l1 = 349, so spam-32768 is 0, +2, +2, +4, +14, +24.
