#!/bin/bash
# P5: semantic reading vs code (code mode) vs code+llm() sub-calls vs hybrid at N in {200, 800, 2400}, S2, dev tables. Starts after P1/P3 finish.
cd "$(dirname "$0")/.."; PYB=.venv/bin/python
until grep -q P13-DONE runs/p13.log 2>/dev/null; do sleep 60; done
$PYB harness2.py sem:data/sem/dev-p5 all runs/p5 agent agent-llm slice-read --workers 2
$PYB harness2.py sem:data/sem/dev-p5 all runs/p5 read-csv --workers 2 --max-tokens 48000
$PYB grade2.py runs/p5/*.jsonl
echo P5-DONE
