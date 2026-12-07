#!/bin/bash
# Queue v9 (2026-12-07): agent-llm rerun on OOLONG dev after the llm.py import fix (all earlier agent-llm runs were broken).
cd "$(dirname "$0")/.."; PYB=.venv/bin/python; H="$PYB harness2.py"; W=1
while kill -0 34489 2>/dev/null; do sleep 20; done
echo "== LLMFIX start $(date +%H:%M:%S)"
$H gen:data/ext/oolong-dev all runs/oolong-llmfix agent-llm --workers $W --max-tokens 32000; $PYB grade2.py runs/oolong-llmfix/*.jsonl
echo "== LLMFIX done $(date +%H:%M:%S)"; echo QUEUE9-DONE
