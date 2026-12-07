#!/bin/bash
# Queue v8 (2026-12-07 13:30): REALDEV external-validity check of the cost law (predictions logged in LAB_NOTEBOOK before the run).
cd "$(dirname "$0")/.."; PYB=.venv/bin/python; H="$PYB harness2.py"; W=3
while kill -0 29652 2>/dev/null; do sleep 20; done
echo "== REALDEV start $(date +%H:%M:%S)"
$H gen:data/real/dev runs/ids-real-dev-trim.json runs/realdev read-csv --workers $W --max-tokens 32000; $PYB grade2.py runs/realdev/*.jsonl
echo "== REALDEV done $(date +%H:%M:%S)"; echo QUEUE8-DONE
