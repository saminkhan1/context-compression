#!/bin/bash
# Queue v7 (2026-12-07): follow-ups to queue6 (dev only; resumable). 3 workers (doubles as the throughput A/B vs 2).
# SURGERY2: same 24 count traces, continuation text saved. IV: rare in-vocabulary needle (feature vs conjunction control),
# paired with P6 (k5) and P6b (k0/k1) tables. AGENTFINAL: OOLONG semantic with a forced final answer after the exec budget.
cd "$(dirname "$0")/.."; PYB=.venv/bin/python; H="$PYB harness2.py"; W=3
step() { echo "== $1 start $(date +%H:%M:%S)"; }; fin() { echo "== $1 done $(date +%H:%M:%S)"; }
step SURGERY2; $PYB probes/surgery.py data/gen/dev-p3 runs/p3 runs/probes/surgery2.jsonl --rows 50 400 --repeats 1 --workers $W; fin SURGERY2
step IV;       for k in k5 k1 k0; do $H gen:data/gen/dev-needle-iv/$k all runs/p6iv/$k read-csv --workers $W --max-tokens 32000; $PYB grade2.py runs/p6iv/$k/*.jsonl; done; fin IV
step ZEROIV;   $PYB probes/zerothink.py gen:data/gen/dev-needle-iv/k5 runs/probes/zero-needle-iv.jsonl --samples 3 --workers $W; fin ZEROIV
step AGENTFINAL; $H gen:data/ext/oolong-dev runs/ids-oolong-sem.json runs/oolong agent-final --workers $W --max-tokens 32000; $PYB grade2.py runs/oolong/agent-final.jsonl; fin AGENTFINAL
echo QUEUE7-DONE $(date +%H:%M:%S)
