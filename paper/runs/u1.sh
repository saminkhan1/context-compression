#!/bin/bash
# U1 noise floor on dev seed 777 (never used for confirmatory claims). Resumable.
# Trimmed after review (2026-12-07): agent-nopreview dropped (preview demoted to an observational section).
cd "$(dirname "$0")/.."; PYB=.venv/bin/python
$PYB harness2.py toon:data/sets/small-777 runs/ids-small-777-read80.json runs/u1/small-777 read-toon --repeats 3 --workers 3
$PYB harness2.py toon:data/sets/large-777 all runs/u1/large-777 agent --repeats 3 --workers 3
$PYB harness2.py toon:data/sets/large-777 runs/ids-large-777-read16.json runs/u1/large-777 read-toon --repeats 3 --workers 2 --max-tokens 32000
$PYB grade2.py runs/u1/*/*.jsonl
echo U1-DONE
