# Adversarial pre-submission review: "Read or query?" (context-compression `bench/`)

Reviewed 2026-12-06 against commit `ac4a18a`. No repository files were changed. Every number below was recomputed
from the committed raw results in `bench/results2/` with scratch scripts that import `bench/study_stats.py` unchanged.

## 0. Verdict

The engineering is careful and the write-up is unusually honest. As a paper, it is not yet submittable to a main
venue, for three reasons:

1. **Novelty.** The direction of the main result (write code against the table rather than read it in context) is
   already published on the same benchmark. The DataBench paper (Osés Grijalba et al., LREC-COLING 2024, Table 5)
   reports 63.0% for code generated from column names vs 32.7–33.4% for the CSV in the prompt (ChatGPT-3.5,
   DataBench Lite). Table-QA-with-code (PAL, Binder, TableRAG, TableBench) and counting failures in long context
   (Oolong, LOFT, RULER) are well established.
2. **One model** (claude-haiku-4-5 through the Claude Code CLI, with an unpinned alias and about 800 hidden
   injected tokens per call).
3. **Re-analysing the committed data weakens two claims.**
   - The DataBench preview gain (+5.8 pp) is mostly an artifact of the no-preview agent not running code (§1.1).
   - The confirmatory statistics have unreported problems: duplicated clusters, and a pre-registered Holm
     correction that was never applied (§1.2–§1.3).
   - The token results are robust.

**A local pilot on a second model points the same way (§4).** On Inkling-2-Mini, which always reasons:
- reading was within about 1 pp of querying on small files;
- on large files it got 15 of 16 right, versus 9 of 16 for Haiku reading with thinking off;
- but reading cost 3.5–30x more tokens.

**If experiment #2 (§3) confirms this, the paper should rest on cost and window feasibility at near-equal
accuracy, not on an accuracy gap.** The pilot is too small to decide it alone: 16 large-file questions, 7 of them
informative, on a different model.

**Publishable core:** a harness-equalized, cost-accounted measurement of *when* reading stops being viable (file
size × reasoning budget × format), *why* a schema preview helps (decomposed), and the measurement traps with
concrete numbers. That is a workshop paper today. With the replication in §3 it is an ACL/EMNLP Findings or TMLR
paper.

---

## 1. Defects in the current claims (fix these first)

### 1.1 DataBench "+5.8 pp from the preview" is mostly the no-preview agent not running code  ← most important

- In 109 of 1,613 DataBench test questions (6.8%), `agent-nopreview` answered **without executing any code**.
  These are single-turn answers from prior knowledge, e.g. "Bill Gates" for a Forbes question whose gold answer is
  `None`.
  - Accuracy on those 109: no-preview 23%, preview agent 87%.
  - They account for **70 of the 93 questions** of net preview gain (75%).
- On the 1,504 questions where the no-preview agent did run code, the difference is **+1.5 pp [+0.2, +2.8]**.
  - This is descriptive only, because it conditions on an outcome of one arm.
  - The clean estimate of the information effect needs the forced-execution control below.
- On the TOON sets the same failure is rare (4 of 1,434), so this is specific to real tables.
- **So the preview's large real-data effect is mostly a compliance effect.** The prompt says "You *may* run Python",
  and without column names the model sometimes guesses instead. It is only partly an information effect.
- **Required fix:** a forced-execution no-preview control. Reject a `FINAL:` before the first execution, or say
  "you must run code at least once". Rerunning only the 109 items is cheap; rerunning the full arm is cleaner.
- **Reframe the claim either way.** "Without a preview the agent sometimes answers from memory" is a real,
  publishable harness finding. But it is a different claim from "the preview informs the query".

### 1.2 H2(b) "+1.1 pp [+0.2, +2.1]" relies on duplicated clusters

- REPORT §2 discloses that `github` is identical on every seed. The statistics still treat each copy as an
  independent cluster.
  - I checked the regenerated small-9001, small-9002 and large-9001. The data, the TOON encoding and the agent
    preview are byte-identical, and so are the 33 question ids and gold answers.
  - That makes 198 of 1,434 pooled questions and 6 of the 48 clusters copies of one cluster.
- `nested-config` is shared between the small and large regime of each seed. Only 40 of the 48 clusters are
  distinct.

| Clustering | n | Δ acc (preview − none) | 95% CI | sign-flip p |
| --- | --- | --- | --- | --- |
| As reported (set × dataset, 48) | 1,434 | +1.1 pp | [+0.2, +2.1] | 0.089 |
| Duplicates dropped (40) | 1,182 | +1.2 pp | [+0.1, +2.4] | 0.146 |
| Dataset type (8) | 1,434 | +1.1 pp | **[−0.1, +2.4]** | 0.315 |

- REPORT and the pre-registration already call this "borderline, small", and the README claims only the token
  saving. The defect is narrower:
  - The printed interval excludes 0 only because of the duplicated clusters.
  - Under the pre-registered claim language it should read "no detectable difference".
- H3 (non-inferiority) and H2(a) (token saving: ideal-cache CI [1.74, 2.06] even with 8 clusters) **survive**.

### 1.3 The pre-registered Holm correction was never applied, and H1 accuracy fails it

The pre-registration promises Holm correction across the H1–H4 accuracy tests. Neither `study_stats.py` nor
`FINAL_STATS.txt` applies it.

| Step | Test | p | Holm threshold | Result |
| --- | --- | --- | --- | --- |
| 1 | H3 non-inferiority (shifted sign-flip) | <1e-4 | 0.0125 | reject |
| 2 | H4 DataBench preview accuracy | <1e-4 | 0.0167 | reject |
| 3 | **H1 agent vs TOON reading, large-9001** | **0.0317** | 0.025 | **not rejected** |
| 4 | H2(b) preview accuracy, six sets | 0.089 | 0.05 | not rejected |

- **The failure depends on sidedness.** `study_stats.py` implements two-sided tests, and with those H1 fails
  Holm. A one-sided test is defensible for a directional hypothesis: exact one-sided p = 0.0156, which passes.
  The pre-registration does not state the sidedness.
- **Two defects hold either way:** Holm was promised and not reported, and the family for the H4 sub-tests is
  undefined.
- **H1 has only 8 clusters.** Two of them (keyed, nested-group) have a difference of exactly 0, so the exact
  two-sided sign-flip p is 0.03125, near the floor of what the design can produce.
- **The DataBench table-vs-agent test has 6 clusters.** Its p = 0.03125 is the *minimum attainable* value. The test
  cannot say anything beyond "all six tables went the same way".
- The +35 pp effect is obviously real. The problem is that the confirmatory *test* was underpowered by design,
  and the report marks it "passed".
- **Required fix:** report Holm. Present H1 and the DataBench table result as descriptive with cluster counts.
  For the paper, add seeds or datasets so the cluster-level tests have power.

### 1.4 Names-only claim over-reaches

- The only names-only ablation is `code-namesonly` vs `code`, on synthetic sets, where the preview barely matters.
- It was never run on the agent arm or on DataBench, the setting where the preview matters. Yet the README
  ("Names alone work as well as the fuller preview") and REPORT §4.1 and §5 ("Show column names… Sample rows and
  types added nothing") apply it to real data.
- Prior work points the other way:
  - The DataBench paper found that adding dtypes *hurt* ChatGPT-3.5 (63.0 → 55.7).
  - Rajkumar et al. (2022) found accuracy peaks at about 3 sample rows.
- Either run the ablation on DataBench with the agent, or scope the sentence to "single-shot code on synthetic
  data".

### 1.5 Trap #4 ("crippled reading baseline") is repeated on DataBench

- The DataBench `table` arm is thinking-off, with "Provide only the answer, no explanation", on 6 tables.
- The README row "Small real tables ≤10k tokens: 88.0% vs 52.4%" carries no thinking caveat.
- Reading with thinking on was tested only on small seed 9001 (8 clusters). There is no reading arm with visible
  chain-of-thought anywhere.
- **Thinking-on reading of large files, the case that decides H1, was never run.**
  - REPORT §6 says so, and the README's large-file rows are labelled "thinking off".
  - Only the DataBench row lacks the caveat.
  - Even so, REPORT's TL;DR ("35 pts less accurate") will be read as a general claim.
- **There is a hint in existing data that thinking-on reading degrades with size, but it is not proof.**
  - On small-9001, `toon-think` scores 93–100% on every dataset up to 9.4k tokens.
  - It drops to 76% on `github` (10.4k tokens; 11 of 17 aggregation/filter questions right).
  - The large regime goes up to 163k tokens. That is exactly the run that would settle H1.

### 1.6 "17x" is a property of the TOON dataset mix, not of reading

- The interval is [5.3, 31.1], from 8 clusters, and the pre-registered rule failed.
- Per dataset, reading costs 0.4x the agent on a 6-record config and 58x on 163k-token event logs.
- **For the paper, replace the single ratio with a cost-vs-file-size curve** and a crossover point. That result is
  more general and more useful to harness builders.
- **Your data already contains the curve.** I computed it offline from the 32 (set, dataset) cells that have both
  TOON reading and agent runs:
  - Agent cost is roughly flat: 2.4k–3.8k tokens per question at every file size.
  - Reading cost grows linearly with file size. A log-log fit of the reading/agent ratio against reading tokens
    has slope 1.02.
  - The crossover is at about 3.1k total billed reading tokens per question. That figure includes the prompt,
    the file and the CLI's base. I did not separate out the file's own share.
  - Below that, reading is cheaper: nested-config 0.43x, keyed 0.7x, analytics 0.8x.
- **Reading accuracy depends on the operation, not on file size.**
  - keyed and nested-group stay at 100% even at 34k tokens.
  - analytics is at 50–57% at only 2.4k tokens.
- **This gives a cleaner headline:** cost is set by file size, accuracy by whether the question needs
  counting or filtering. Where both curves cross, a harness should switch from reading to querying.

### 1.7 The selector half of the README has no confirmatory evidence

- **The first line overstates.** It says "Cut the tokens… without changing its answers". The README's own data
  contradicts this: ctab 61.9% vs TOON 66.1% (p = 0.04), and codebook-json 51.9%.
- **The ctab accuracy evidence is dev-only.** It comes from development seed 12345, and the confirmatory `ctab2`
  arm was cut (deviation 2). Lossless ≠ answer-preserving, as the README itself says.
- **Recommendation:** either drop the selector from the paper or give it its own confirmatory evaluation. Prefer
  dropping it: it dilutes the read-vs-query story.

### 1.8 DataBench grading and protocol

- **The lenient grade is not a sensitivity check here.** `isCorrectLenient` is copied from `isCorrect`
  (`harness_db.py`), so the lenient-grade sensitivity analysis is vacuous for DataBench.
- **Answer-type hints differ from SemEval.** Every arm is told the gold answer type. That matches the original
  DataBench paper's "type suffixes", but SemEval's blind test released **only the questions**.
- **The split differs from the official test.** The study's test split is not the official one: official test =
  datasets 066–080 (522 Q), and 068 is in this study's dev split.
- **No leaderboard comparison is possible as things stand.** On 066–080 minus 068 (488 Q), the agent scores
  **88.7%**. Leaderboard #5 is 88.12 and #1 is 95.02, but the top-10 entries were manually regraded and were
  scored without type hints. A leaderboard comparison needs all 15 official datasets, no type hints and the
  official evaluator.

### 1.9 Reproducibility gaps

- **The TOON commit is not pinned anywhere.** I regenerated seed 9001 at TOON commit `22caca3` (2026-11-11) with
  the FINDINGS §6 `sed` patch. All 239 ids, datasets and gold answers match `results2`, in both regimes.
  - Pin that commit.
  - Commit the exported sets, or their hashes.
  - Replace the `sed` patch with a script.
  - Upstream has changed since (a format pass on 2026-12-01; its benchmark README now shows different question
    counts).
- **The execution environment is unverified.** Tracebacks in `databench-test/code.jsonl` show that model-written
  code ran under an ephemeral scratch venv (`/private/tmp/.../scratchpad/venv`, Python 3.14). The
  pre-registration says "pinned venv interpreter (requirements.lock)". Verify that the two matched, and say so.
- **The model is not pinned.** `claude-haiku-4-5` is an alias, the CLI injects about 800 tokens you can't inspect,
  and sampling isn't controllable. For the paper, use the API with a dated model id.
- The DataBench tables and `qa.json` are not committed. A fetch script from HF with a pinned revision would fix
  this.
- **Anonymity, for a blind submission.** The committed tracebacks in `results2/*.jsonl` contain home-directory
  scratch paths, and REPORT names the lab. Scrub both from any anonymized artifact.

### 1.10 Pre-registration credibility

- **There is no external timestamp.** The pre-registration is a git commit in the authors' own repo. Unless the
  push to GitHub is visible (push events give an external timestamp), reviewers may discount it.
- **There are six deviations.** Most important: arms were restored by a "user decision" after some confirmatory
  arms had already run; the harness hash changed mid-run; and the DataBench in-context cutoff moved from 30k to
  10k tokens (166 questions over 6 tables remained).
- **None is fatal, and all are logged.** State them in the paper's main text, not an appendix. Register the next
  round on OSF or AsPredicted.

### 1.11 The "fresh seeds" are in-distribution

- Prompts, previews and answer rules were developed on TOON seeds 101, 777 and 12345, which come from the same
  generators and templates.
- `github` is literally the same data on every seed.
- Treat the TOON results as in-distribution confirmation. DataBench is the only out-of-distribution test, and its
  loading was adapted on 10 dev tables.

### What holds up (say this in the paper)

- **The DataBench code-vs-agent gap is robust.** It is −7.5 pp overall. 40 of the 65 crashes are in two tables
  (007_Fifa, 054_Joe), but excluding them the gap is still **−5.9 pp [−7.9, −3.8]**.
- **The token saving from the preview on synthetic sets is robust** to any clustering (1.74–2.06x ideal-cache).
  - Its mechanism is simple: the preview replaces the first exploration turn. The median is 1 execution with a
    preview vs 2 without.
  - It is not leakage: only 13 of 1,434 agent answers came from the preview alone, and 10 of those were wrong.
- **Run-to-run noise is small, and you already have a free test-retest.**
  - The six byte-identical `github` replicates show the agent flipping correctness on 2 of 33 items, `code` on
    1 and TOON reading on 3 (of 4 replicates).
  - Put this in the paper. It partly answers "single run per arm".
- **The outputs regenerate exactly.** I re-ran `bash bench/final_stats.sh` and `python bench/analysis.py
  bench/databench` today, and both diff empty against the committed outputs. The full re-grade is REPORT's claim;
  I did not re-run it.
- The measurement-traps section is well documented.

---

## 2. Novelty and positioning (what reviewers will cite against you)

| Claim in the study | Prior work a reviewer will cite | Risk |
| --- | --- | --- |
| Query beats read on DataBench | Osés Grijalba et al., LREC-COLING 2024 (code 63.0% vs CSV-in-prompt 32.7–33.4%, DataBench Lite) | **High.** Present yours as a re-measurement with modern models, agents and cost accounting |
| Code/agents beat reading for table QA | PAL; Binder; TableRAG (NeurIPS 2024); TableBench (AAAI 2025: program-of-thought strong but limited by execution failures); Liu, Wang & Chen, NAACL 2024 (textual vs symbolic reasoning; mixing both is best) | High |
| Schema preview helps | Text-to-SQL schema and sample-row prompting: Rajkumar et al. 2022 (peak at 3 rows); Chang & Fosler-Lussier 2023; CHESS. Every top SemEval-8 system injects schema and sample rows | High, unless the decomposition in §1.1 becomes the contribution |
| Reading fails at counting and aggregation | Oolong (2025); LOFT (Findings NAACL 2025); RULER; Michelangelo | High. Cite it as confirmation in a file-reading setting |
| Measurement traps | Kapoor et al., "AI Agents That Matter" (2024); HAL (ICLR 2026); Nov 2026 cost-accounting preprints ("Beyond Leaderboard Ranks", "Context Has a Price"); LongHarness Bench | Medium. Your concrete numbers are new; the lessons are not |
| TOON vs JSON | Kutschka & Geiger 2026 ("Notation Matters", 5 open models); McMillan 2026 (9,649 runs, 11 models, format not significant, p = 0.484) | Medium |
| Query instead of read | Cao et al. 2026, "Coding Agents are Effective Long-Context Processors" (text, not tables) | Medium. Closest framing, different data |

**What is still novel and defensible:**

1. Harness-equalized accounting, with fixed tool-schema overhead removed, across file size × reasoning budget ×
   format. It yields a crossover curve for when reading stops paying.
2. The decomposition of why the preview helps: one saved exploration turn on synthetic data, and guess
   suppression on real data.
3. One-shot code being brittle on real data despite parity on synthetic data, a benchmark-validity point.
4. The traps quantified with numbers: 3,896 tokens per turn of tool schema, 2x cache-write billing, and
   subsample drift from 68.8% to 61.5%.

---

## 3. Experiments required for a paper (ranked)

Token estimates use the study's own usage: 64.6M Haiku tokens for the confirmatory runs.

| # | Experiment | Why | Rough cost |
| --- | --- | --- | --- |
| 1 | **Multi-model replication**: ≥4 models, ≥2 families, ≥1 open-weight. For example Haiku 4.5 via the API with a dated id; one frontier model (Sonnet/Opus or a GPT-5.x); one small non-Anthropic API model; Inkling-2-Mini locally. Core arms only | The single model is the first thing every reviewer will flag | ~15–25M tokens per API model on the core subset; local is free but slow |
| 2 | **Reasoning-matched reading on large files**: reading-think (TOON and JSON) and agent-think on large-9001. Report accuracy vs total tokens, thinking included | Closes the "crippled baseline" hole; decides whether H1 rests on accuracy or only on cost | ~15M (Haiku) |
| 3 | **Forced-execution no-preview control** on DataBench | Separates the compliance effect from the information effect (§1.1) | ~11M for the full arm; ~1M for the 109 items |
| 4 | **Preview ablation with the agent on DataBench**: names / +types / +2 rows / +row count / +value ranges (TeleAI-style) | Backs or retracts "names suffice" (§1.4) | ~4 × 11M; can be cut to 2 variants |
| 5 | **DataBench Lite read-vs-query at scale**: all 80 tables have a 20-row `sample.parquet` and a `sample_answer` field. Reading becomes possible on all 1,830 questions instead of 166, with thinking on and off | Real-table reading evidence at scale; directly comparable to the DataBench paper and the Lite leaderboard | ~5–8M |
| 6 | **Statistics overhaul**: deduplicated clusters; cluster counts on every interval; wild-cluster bootstrap or CR2 t-intervals, or exact permutation for <12 clusters; Holm; size-scaling curves instead of pooled ratios; more seeds or datasets for H1 | §1.2, §1.3, §1.6 | Free (offline) plus more seeds |
| 7 | **Official SemEval protocol run**: all 15 test datasets (066–080), no type hints, official evaluator | The only way to compare with the leaderboard | ~4M |
| 8 | **Native tool-calling agent via the API** (not the text protocol) plus **latency** | Reviewers will say the lean agent isn't a real harness, and that multi-turn is slower | ~10M plus timing |

**Optional, but each strengthens the paper:**
- A closed-book "no data" arm: measures how many DataBench answers the model knows from training. The 109 guesses
  scored 23%, much of it booleans.
- A SQL/DuckDB query arm.
- Non-tabular agent tool outputs, such as nested API JSON and logs, which are the README's actual pitch.
- A manual audit of 100 DataBench failures for gold-label errors. SemEval teams report gold errors, and a
  benchmark audit found 52.8–62.8% annotation errors in two text-to-SQL benchmarks.
- An end-to-end selector evaluation inside Claude Code or Codex.

---

## 4. Exploratory cross-model pilot (Inkling-2-Mini, local)

**Status: exploratory, not pre-registered, one run.** Nothing here should go into the paper as confirmatory.

**Setup:**
- **Model and server:** Inkling-2-Mini (26B MoE, Apache-2.0, served by the local Splash server).
- **Reasoning effort:** `minimal`, the lowest available. This model cannot turn reasoning fully off: even at
  `minimal` it spent 6.3k reasoning tokens on a 400-row count. Every arm here therefore reasons, unlike the
  Haiku thinking-off arms.
- **Prompts:** the frozen prompt builders from `bench/harness.py`, imported unchanged, with an identical agent
  loop.
- **Data and grading:** TOON seed 9001, regenerated exactly as described in §1.9, and graded by `bench/grade.ts`.
- **Token counts:** these exclude the roughly 800 tokens per call that the Claude Code CLI injects.

**Small regime, all 239 questions (8 dataset clusters):**

| Arm | Inkling accuracy | Inkling tokens/Q | Haiku accuracy (study) | Haiku tokens/Q |
| --- | --- | --- | --- | --- |
| agent (preview) | 98.3% | 1,495 | 97.1% | 3,276 |
| agent-nopreview | 95.4% | 3,032 | 97.5% | 6,044 |
| TOON reading | 97.1% (reasoning on) | 5,269 (536 reasoning) | 63.6% off / 95.0% on | 5,385 / 6,346 |

- **Agent vs reading:** +1.3 pp [0.0, +3.1]. Reading costs 3.5x the agent's tokens [1.7, 5.4].
- **Preview vs no preview:** 2.06x token saving [1.47, 2.67] and +2.9 pp [+0.9, +5.1].

**Large regime, 16 questions** (4 each from tabular, nested, analytics and github; event-logs, at about 163k
tokens, does not fit the 131k window):

| Arm | Accuracy | Tokens/Q | Latency/Q |
| --- | --- | --- | --- |
| Inkling agent | 16/16 | 1,465 | 4 s |
| Inkling TOON reading (reasoning on) | 15/16 | 44,232 (3.9k reasoning on average, up to 20.7k) | 90 s (up to 335 s) |
| Haiku TOON reading, thinking off (same 16 questions, from the study) | 9/16 | 41,495 | — |
| Haiku agent (same 16, from the study) | 15/16 | 2,986 | — |

- Haiku's thinking-off reading missed 7 aggregation/filter questions. Inkling's reasoning reading got 6 of those
  right, including two 2,000-row filter counts on a 57k-token table.
  - On those 6 it spent 2.5k–20.7k reasoning tokens and 47–335 s each.
  - The 335 s case is the 20.7k-token one.
- **Latency is indicative only.** It was measured with 2–3 concurrent requests on a server that caches prompt
  prefixes: one 84k-token prompt returned in 2 s and another in 163 s.
- **On `github` in the small regime, Inkling's reading scored 29/33** (15/17 on aggregation/filter). Haiku with
  thinking on scored 25/33 there. Haiku's dip at 10k tokens may be model-specific.

**What the pilot suggests (direction only):**

1. **The large accuracy gap is mostly a thinking-off artifact.** A model that reasons by default reads small
   files about as accurately as it queries them. On large files it even gets 2,000-row counts right.
2. **The cost case survives and gets stronger.** Reading cost 3.5x (small) to 30x (large) the agent's tokens.
   This is larger than the Haiku ratios because the CLI's per-call overhead inflated the multi-turn agent's cost.
3. **The preview's 2x token saving replicates on a second model family.**

**This makes cost and window feasibility at near-equal accuracy the likely thesis, but experiment #2 has to
decide it.** It would also be the more defensible claim given §1.3 and §1.5.

**Limits:**
- One local model, one run.
- The 16-question large sample is mostly field lookups (8 of 16) and spans only 4 clusters.
- Reasoning effort is `minimal` everywhere.
- Raw outputs: `out-small-9001/`, `out-large-9001/`; script: `pilot.py`; grading: `grade_pilot.sh`.

---

## 5. Suggested framing and venue

**Working title:** *Read or Query? A cost-controlled study of how LLM agents should consume structured files.*

**Contributions, in order:**
1. Crossover curves: when reading stops being viable, by file size, reasoning budget and model.
2. Why a schema preview helps: turn savings vs guess suppression.
3. One-shot code is benchmark-fragile.
4. Measurement traps, with numbers.

**Drop or appendix:** the selector and ctab.

**Venues:**

- **TMLR (rolling).** Best fit for a measurement paper. It requires that claims are supported, not that they are
  novel. You still need at least 3 models.
- **ACL 2027 / Findings via ARR.** Deadline 4 Jan 2027, 29 days away. That is feasible only if items 1–3 of §3 run
  now. Otherwise target the next ARR cycle.
- **NeurIPS 2027 Table Representation Learning workshop (if it runs).** A single model plus the §1 fixes is
  enough there. Use it to stake the claim while the multi-model run happens.
- I did not verify COLM, EMNLP 2027 or ICLR workshop deadlines.

**Before any submission, fix the README so it matches what passed:**
- the DataBench preview number, with its decomposition;
- the H2(b) wording;
- the names-only scope;
- a thinking caveat on every reading row;
- the "without changing its answers" line.

---

## Sources and how far each was checked

**Read in full (PDF text):**
- Osés Grijalba et al., "Question Answering over Tabular Data with DataBench," LREC-COLING 2024, Table 5:
  https://aclanthology.org/2024.lrec-main.1179/
- SemEval-2025 Task 8 overview, which covers the leaderboard, the blind test protocol ("only the questions") and
  manual top-10 review: https://aclanthology.org/2025.semeval-1.324/

**Abstract checked:**
- Cao, Yin, Dhingra & Zhou, arXiv 2603.20432
- McMillan, arXiv 2602.05447
- Liu, Wang & Chen, NAACL 2024 (2024.naacl-long.26)

**From a literature search, not read by me (verify before citing):** TableRAG, TableBench, Rajkumar et al. 2022,
Chang & Fosler-Lussier 2023, CHESS, Oolong, LOFT, RULER, Kapoor et al. 2024, HAL, Kutschka & Geiger 2026,
"Beyond Leaderboard Ranks", "Context Has a Price", LongHarness Bench, Jin et al. 2026, ACON, and the ARR date.

**Data facts:**
- HF `cardiffnlp/databench`: per-dataset `all.parquet`, `sample.parquet` (20 rows) and `qa.parquet` with
  `sample_answer`. The semeval test config is 066–080. This comes from the literature agent's HF API read and
  matches the SemEval overview.

**Scratch scripts used for every number in §1:** `recluster.py`, `holm_var.py`, `leak.py`, plus inline checks, all
in this directory.
