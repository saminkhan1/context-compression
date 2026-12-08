#!/bin/bash
# Freeze PREREGISTRATION_v3 (§9). Requires a clean working tree under paper/.
#   bash scripts/freeze.sh            write prereg.lock: sha256 of every frozen file + git HEAD (run once, at the freeze)
#   bash scripts/freeze.sh --inputs   append a dated line with the new inputs.lock hash (after the OOLONG test download)
cd "$(dirname "$0")/.."
FILES="PREREGISTRATION_v3.md analysis_v3.py analysis_h3a.py analysis_tests.py harness2.py gen.py extgen.py realgen.py probes/raw.py probes/zerothink.py
probes/truncate.py probes/surgery.py grade2.py stats2.py trace_align.py runs/confirm.sh scripts/merge_sets.py scripts/ids.py
scripts/smoke_check.py scripts/fetch_oolong_test.py inputs.lock"
if [ "${1:-}" = "--inputs" ]; then
  { echo "# inputs.lock amended $(date -u +%Y-%m-%dT%H:%M:%SZ) after the OOLONG test download (by design, §9)"; shasum -a 256 inputs.lock; } >> prereg.lock
  tail -2 prereg.lock; exit 0
fi
if [ -n "$(git status --porcelain -- .)" ]; then echo "working tree not clean; commit first" >&2; exit 1; fi
{ echo "# prereg.lock generated $(date -u +%Y-%m-%dT%H:%M:%SZ) at git $(git rev-parse HEAD)"; shasum -a 256 $FILES; } > prereg.lock
cat prereg.lock
