#!/bin/bash
# Writes prereg.lock: sha256 of every file frozen by PREREGISTRATION_v3.md §9, plus the git HEAD.
# Run at the moment of timestamping (OSF upload or signed tag), never before the pre-registration is final.
cd "$(dirname "$0")/.."
FILES="analysis_v3.py harness2.py gen.py extgen.py realgen.py probes/raw.py probes/zerothink.py probes/truncate.py probes/surgery.py grade2.py stats2.py trace_align.py inputs.lock PREREGISTRATION_v3.md"
{ echo "# prereg.lock generated $(date -u +%Y-%m-%dT%H:%M:%SZ) at git $(git rev-parse HEAD)"; shasum -a 256 $FILES; } > prereg.lock
cat prereg.lock
