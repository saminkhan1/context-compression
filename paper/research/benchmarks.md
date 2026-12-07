# Established benchmark candidates (research agent, 2026-12-07; 'read' = primary files inspected)

Two benchmarks fit the semantic core claim well: **OOLONG-synth** and **SemBench (Movie scenario)**. Both ship per-item gold labels, so exact gold can be recomputed after subsampling. Neither was built so that code fails. For structured external validity, use **WikiTableQuestions** and **TabFact**, but only at their native table sizes. DataBench is already in your study, so it adds no new evidence.

"read" means I inspected the primary files or API metadata myself. "summary" means I only saw a page digest or search snippet. Revisions are HEAD as of today.

| Benchmark | Citation / URL | License | Size and format | Semantic-aggregation fit | Exact gold | Infrastructure | Pinned revision | Basis |
|---|---|---|---|---|---|---|---|---|
| OOLONG-synth | Bertsch et al., arXiv 2511.02817 (COLM 2026); HF `oolongbench/oolong-synth`; GitHub abertsch72/oolong | MIT (dataset and repo); the paper states no licenses for the 10 source datasets | 6.5k questions (1.3k validation, 5.2k test), parquet, 12 GB. Windows from 1K to 4M tokens. Lines read `Date \|\| User \|\| Instance`; the labelled copy adds `\|\| Label: x`. Spam: 129 items at 8K, 2,177 items at 128K | **High**: labels hidden, model must classify each item, then count, most/least frequent, user, timeline | Labels and dates exact-match; numeric gets partial credit 0.75^\|err\| | None | HF 81d2f8d9349f6ff329d695f9be494051e9f05cb9; GH 0bb7eabe | read (rows, API), summary (paper) |
| OOLONG-real | same paper; HF `oolongbench/oolong-real` | MIT | ~10.8k questions; D&D transcripts of 55K–1.3M tokens; 20 GB | Low for tables: not tabular, no per-item labels | Numeric | None | 3ae6ab58ffcc4253ed52daeb58e02ed4cfea5784 | summary |
| SemBench | Lao et al., arXiv 2511.01716 (PVLDB 19, VLDB 2026); github.com/SemBench/SemBench | Repo: Apache-2.0 (API) or Apache/MIT dual (README). Paper text CC BY-NC-ND. Kaggle "Clapper" review data: **license unverified** | 55 queries over 5 scenarios. Movie has 10 queries, up to 1.37M reviews, CSV with scale factors; sf_2000 is 2,000 rows over 105 movies | **High** for Movie: gold is the SQL query with the LLM predicate swapped for the labelled `scoreSentiment` column (`gold_sql/`) | Counts exact, but the official metric is relative error, F1 or Spearman | Each system needs its own environment; you only need the CSVs | c4b2bcff3a5907148f504cfb6faea4c6d3f90e8f | read |
| TAG-Bench | Biswal et al., arXiv 2408.14717; github.com/TAG-Research/TAG-Bench | MIT; BIRD data is CC BY-SA 4.0 | 80 queries (`tag_queries.csv`) over 5 BIRD databases | Low to medium: about 3 semantic counts (e.g. "how many comments… are about statistics"); all 20 Aggregation queries have **empty gold** (free-text summaries) | Partial | BIRD SQLite databases; embedding indexes for the baselines | f97b0b5ca211573837cf3236224ac658b4a959bc | read |
| KramaBench | arXiv 2506.06541 (ICLR 2026); github.com/mitdbg/Kramabench | **No license file** (GitHub reports none) | 104 tasks, 1,764 files, 1.7 GB | Low: data wrangling pipelines | Mixed | Data lake files | 2038d17c6a04423bc4957bfbb87d53d7693a33e8 | read (README) |
| DataBench | Osés Grijalba et al., LREC-COLING 2024; HF `cardiffnlp/databench` | MIT | 80 tables of 40 to 541,909 rows; 1,830 questions (local count) of type boolean, number, category and list | **Low**: only 30/1,830 questions touch text columns, and all are lexical (length, keyword "love") | Yes | None | e75d53add267d2f9cfa32efd65ad77f0807adfad | read (local parquet) |
| TableBench | Wu et al., AAAI 2025, arXiv 2408.09174 | Apache-2.0 | 886 questions; tables average 16.71 rows | Low | No (ROUGE-L) | None | HF a23c244f9ccae1ea238d614fe7620984707e411a | summary |
| HybridQA | Chen et al., Findings EMNLP 2020 | MIT | 70K questions over 13K tables, ~44 linked passages per table | Low to medium: multi-hop lookups that use the passage text | EM/F1 | None | db22fda8c5951438fade3c69d75b350335ba93b3 | summary |
| WikiTableQuestions | github.com/ppasupat/WikiTableQuestions | CC BY-SA 4.0 | Row counts not verified | Low | Yes (denotation) | None | 7d455a5a707b96341ef72aff9428749d443d8aa9 | read (API) |
| TabFact | github.com/wenhuchen/Table-Fact-Checking | MIT | Row counts not verified | Low | Yes (binary) | None | 2ab782ba42b5808076ac91fec846473aa5315a79 | read (API) |
| TallyMem / AMA-Bench | arXiv 2610.19474 / 2602.22769; HF `AMA-bench/AMA-bench` | AMA-Bench MIT | 2,496 QA pairs over agent trajectories | Low: not tabular | No (LLM judge) | None | AMA-bench a5777378066f53229a94557a7b192435cd027909 | summary |
| LOTUS / Abacus datasets | arXiv 2407.11418; 2505.14661 | CUAD is CC BY-4.0 (HF a3c393f5); others not checked | FEVER, BioDEX, SciFact, ArXiv / BioDEX, CUAD, MMQA | Low as published: no evaluation ends in an exact count. The metrics are accuracy, RP@K, nDCG and F1 | Per-record labels only | Palimpzest / LOTUS harness for their pipelines | — | summary |

Other candidates I found:
- **TallyMem's data:** the arXiv page links no code or data.
- **Michelangelo (2409.12640):** no public data found.
- **UDA-Bench (2510.27119, PVLDB 19):** 10,000+ hours of manual annotation into ground-truth relational tables, with filter, aggregate and join queries. It could fit well, but I saw its repo only through a mirror, so it is unverified and worth a follow-up.
- **AGGBench (2602.01355):** 362 queries; its code is only in an anonymous repo, so it is unverified.

**SemBench and the papers you named.** SemBench is the benchmark both papers use:
- OCTOPUS (2610.32586) uses the SemBench Movie scenario.
- UniBays (2612.02918) also uses SemBench.

## Recommendation

**Semantic core claim**
1. **OOLONG-synth.** It is externally built, has a permissive license, and each item renders directly as a table row with columns date, user and text. The gold labels come with the data, and the 8K to 128K windows already cover your range of 200–2,400 rows. To test "the predicate needs meaning," use the test datasets that are hard to solve with keywords (MultiNLI, Metaphors, Formality, Negation) rather than Spam.
2. **SemBench Movie.** It is a real relational schema (Movies and Reviews with `reviewText`), and its gold is defined as SQL over labels, which is exactly the code-mode-versus-reading contrast. It is also the benchmark OCTOPUS and UniBays report on. Its native queries first filter to one movie (taken_3 has 120 rows, ant-man 256), which suits the hybrid arm.

TAG-Bench is too small and has too little gold to use beyond a few qualitative examples.

**Structured external validity**
- **WikiTableQuestions** (exact denotation) and **TabFact** (binary).
- DataBench remains your size-varying structured set, but it is already in the study.

## Subsampling to N rows

- **OOLONG-synth.** Parse `context_window_text_with_labels` into (date, user, text, label), sample N rows, regenerate the question templates and recompute gold from the labels. The gold is exact for labels and counts. Report it as "OOLONG-derived" gold, not the released gold.
- **SemBench Movie.** Take N rows (sf_2000 or a larger scale factor) and rerun `gold_sql/Q*.sql` on the sample.
  - Drop `scoreSentiment`, `reviewState` and `originalScore` first: `reviewState` maps one-to-one onto the label (fresh to POSITIVE 1,487, rotten to NEGATIVE 513), so leaving it in would hand code mode the answer.
  - Whole-table counts at size N are your own questions over their labels, so say so.
- **TAG-Bench, TableBench, WikiTableQuestions, TabFact, HybridQA.** Gold is tied to the full table. Use them only at native size.

## Red flags

- **OOLONG.**
  - The source datasets (SMS Spam, IMDB, AGNews, TREC, MultiNLI and others) are common in pretraining, so the model may have memorised items, and they carry their own label noise.
  - MIT covers only the compilation.
  - 14 instances were corrected on 2026-06-20, so pin the revision.
  - At 12 GB, stream it rather than downloading in full.
- **SemBench.**
  - The label is the critic's fresh/rotten verdict, not an annotation of the snippet, so some "reading errors" will really be label noise.
  - 575 of 2,000 rows have an empty `originalScore`, which is the gold for Q9.
  - Q10's gold is `audienceScore`, which is not a function of the reviews.
  - The Kaggle data license is unverified.
- **TAG-Bench.** BIRD's CC BY-SA 4.0 is share-alike, and the 20 aggregation queries have empty gold.
- **DataBench.** It adds no new evidence. I also spotted a gold error: the question "2 least frequent descriptors" (NYC) has three items in its gold.
- **KramaBench.** With no license file, its terms of use are unclear.
- **TableBench.** It is scored with ROUGE-L, not exact match.
