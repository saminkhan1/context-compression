#!/bin/bash
# P3 (generator dry run, <=400 rows) then P1 (epsilon pilot, 1600-3200 rows). Dev tables only. Resumable.
cd "$(dirname "$0")/.."; PYB=.venv/bin/python
$PYB harness2.py gen:data/gen/dev-p3 all runs/p3 read-csv agent --workers 2
$PYB grade2.py runs/p3/*.jsonl
$PYB harness2.py gen:data/gen/dev-p1 runs/ids-p1.json runs/p1 read-csv --workers 2 --max-tokens 32000
$PYB grade2.py runs/p1/*.jsonl
echo P13-DONE
