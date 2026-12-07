#!/bin/bash
# P6: needle mechanism pilot (fixed k=5 matches, N 50-3200). Dev tables. Starts after P5.
cd "$(dirname "$0")/.."; PYB=.venv/bin/python
until grep -q P5-DONE runs/p5.log 2>/dev/null; do sleep 60; done
$PYB harness2.py gen:data/gen/dev-needle all runs/p6 read-csv --workers 2 --max-tokens 32000
$PYB grade2.py runs/p6/*.jsonl
echo P6-DONE
