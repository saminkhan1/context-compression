#!/bin/bash
# Positive-control smoke for v3 arms (dev only): agent-llm-final (never run live) and agent-final with the tolerant parser,
# on the 2 dev questions where agent-final hit the "```python code block" parse failure.
cd "$(dirname "$0")/.."; PYB=.venv/bin/python; H="$PYB harness2.py"
echo "== SMOKE start $(date +%H:%M:%S)"
$H gen:data/ext/oolong-dev runs/ids-smoke-v3.json runs/smoke-v3 agent-final agent-llm-final --workers 1 --max-tokens 32000; $PYB grade2.py runs/smoke-v3/*.jsonl
echo "== SMOKE done $(date +%H:%M:%S)"
