#!/bin/bash
# P6b: existence/position/k probes (psychophysics transfer; OPTION_SPACE.md probe 5). Dev tables. Starts after P6.
#  k1/k0: "any row with X?" present vs absent x N in {200,800,1600}; k1 target positions are in the manifest.
#  ksweep: k in {2,5,12,40} planted into the SAME base tables at N=800 (does cost track N or k?).
cd "$(dirname "$0")/.."; PYB=.venv/bin/python
until grep -q P6-DONE runs/p6.log 2>/dev/null; do sleep 60; done
for s in ksweep/k2 ksweep/k5 ksweep/k12 ksweep/k40 k1 k0; do
  $PYB harness2.py gen:data/gen/dev-needle-$s all runs/p6b/$s read-csv --workers 2 --max-tokens 32000
  $PYB grade2.py runs/p6b/$s/*.jsonl
done
echo P6B-DONE
