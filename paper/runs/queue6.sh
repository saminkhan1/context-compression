#!/bin/bash
# Queue v6 (2026-12-07 09:25): P5 (finishing) -> OOLONG-synth dev (established benchmark, S4 primary) -> mechanism runs. Dev only; resumable.
# (SEMMAP, SEMLVL, choice-on-semantic) deferred until an established semantic benchmark is chosen. Dev only; resumable.
cd "$(dirname "$0")/.."; PYB=.venv/bin/python; H="$PYB harness2.py"
while kill -0 28473 2>/dev/null; do sleep 30; done
step() { echo "== $1 start $(date +%H:%M)"; }; fin() { echo "== $1 done $(date +%H:%M)"; }
step P5;      $H sem:data/sem/dev-p5 all runs/p5 agent agent-llm slice-read --workers 2
              $H sem:data/sem/dev-p5 all runs/p5 read-csv --workers 2 --max-tokens 48000; $PYB grade2.py runs/p5/*.jsonl; fin P5
step OOLONG;  $H gen:data/ext/oolong-dev all runs/oolong read-csv agent agent-llm slice-read --workers 2 --max-tokens 32000; $PYB grade2.py runs/oolong/*.jsonl; fin OOLONG
step ZERO;    mkdir -p runs/probes
              $PYB probes/zerothink.py gen:data/gen/dev-p3 runs/probes/zero-p3.jsonl --rows 400 --ops count sum max lookup count2 top3 argmax --samples 4
              $PYB probes/zerothink.py gen:data/gen/dev-maj runs/probes/zero-maj.jsonl --samples 3
              $PYB probes/zerothink.py gen:data/gen/dev-needle runs/probes/zero-needle.jsonl --samples 3; fin ZERO
step TRUNC;   $PYB probes/truncate.py data/gen/dev-p3 runs/p3 runs/probes/truncate.jsonl --rows 50 400 --ops count sum max lookup count2 --fracs 0.25 0.5 0.75; fin TRUNC
step MAJ;     $H gen:data/gen/dev-maj all runs/maj read-csv --workers 2 --max-tokens 32000; $PYB grade2.py runs/maj/*.jsonl; fin MAJ
step CHOICE;  $H gen:data/gen/dev-tiny all runs/choice/tiny read-csv agent choice choice-price --workers 2
              $H gen:data/gen/dev-p3 runs/ids-choice-lookup50.json runs/choice/lookup50 choice choice-price --workers 2; $PYB grade2.py runs/choice/*/*.jsonl; fin CHOICE
step FORMAT;  $H gen:data/gen/dev-p3 runs/ids-format.json runs/format read-json-compact --workers 2 --max-tokens 32000; $PYB grade2.py runs/format/*.jsonl; fin FORMAT
step P6;      $H gen:data/gen/dev-needle runs/ids-p6-trim.json runs/p6 read-csv --workers 2 --max-tokens 32000; $PYB grade2.py runs/p6/*.jsonl; fin P6
step EXIST;   for s in k1 k0; do $H gen:data/gen/dev-needle-$s runs/ids-p6b-$s-trim.json runs/p6b/$s read-csv --workers 2 --max-tokens 32000; $PYB grade2.py runs/p6b/$s/*.jsonl; done; fin EXIST
step SURGERY; $PYB probes/surgery.py data/gen/dev-p3 runs/p3 runs/probes/surgery.jsonl --rows 50 400 --repeats 1; fin SURGERY
echo QUEUE6-DONE $(date +%H:%M)
