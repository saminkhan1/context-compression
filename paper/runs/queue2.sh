#!/bin/bash
# Re-planned dev pilot queue (2026-12-07, OPTION_SPACE.md §5), ordered by decision value per compute-hour.
# Dev only; nothing confirmatory before the pre-registration is timestamped. Every step is resumable.
cd "$(dirname "$0")/.."; PYB=.venv/bin/python; H="$PYB harness2.py"
step() { echo "== $1 start $(date +%H:%M)"; }
done_() { echo "== $1 done $(date +%H:%M)"; }
step P1trim;  $H gen:data/gen/dev-p1 runs/ids-p1-trim.json runs/p1 read-csv --workers 2 --max-tokens 32000; $PYB grade2.py runs/p1/*.jsonl; done_ P1trim
step P5;      $H sem:data/sem/dev-p5 all runs/p5 agent agent-llm slice-read --workers 2
              $H sem:data/sem/dev-p5 all runs/p5 read-csv --workers 2 --max-tokens 48000; $PYB grade2.py runs/p5/*.jsonl; done_ P5
step TRUNC;   mkdir -p runs/probes; $PYB probes/truncate.py data/gen/dev-p3 runs/p3 runs/probes/truncate.jsonl --rows 50 400 --ops count sum max lookup count2; done_ TRUNC
step CHOICE;  $H gen:data/gen/dev-p3 runs/ids-choice-small.json runs/choice/small choice choice-price --workers 2
              $H sem:data/sem/dev all runs/choice/sem choice choice-price --workers 2; $PYB grade2.py runs/choice/*/*.jsonl; done_ CHOICE
step SURGERY; $PYB probes/surgery.py data/gen/dev-p3 runs/p3 runs/probes/surgery.jsonl --rows 50 400 --repeats 2; done_ SURGERY
step P6;      $H gen:data/gen/dev-needle runs/ids-p6-trim.json runs/p6 read-csv --workers 2 --max-tokens 32000; $PYB grade2.py runs/p6/*.jsonl; done_ P6
step KSWEEP;  for k in 2 5 12 40; do $H gen:data/gen/dev-needle-ksweep/k$k all runs/p6b/ksweep/k$k read-csv --workers 2 --max-tokens 32000; done
              for k in 12 40; do $H gen:data/gen/dev-needle-ksweep/k$k runs/ids-ksweep-k$k-rep.json runs/p6b/ksweep/k$k read-csv --repeats 5 --workers 2 --max-tokens 32000; done
              $PYB grade2.py runs/p6b/ksweep/*/*.jsonl; done_ KSWEEP
step EXIST;   for s in k1 k0; do $H gen:data/gen/dev-needle-$s runs/ids-p6b-$s-trim.json runs/p6b/$s read-csv --workers 2 --max-tokens 32000; $PYB grade2.py runs/p6b/$s/*.jsonl; done; done_ EXIST
echo QUEUE2-DONE $(date +%H:%M)
