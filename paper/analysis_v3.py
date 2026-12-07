"""Frozen outcome definitions for PREREGISTRATION_v3 (hashed by scripts/freeze.sh).

Until 2026-12-07 these existed only as inline dev scripts; they are collected here so the confirmatory analysis uses
exactly the definitions the pre-registration names.
  - oolong_score(rec): official OOLONG metric (labels exact match via the record's isCorrect; numbers 0.75**|err|);
    non-answers score 0.
  - is_nonanswer(rec): code returned as the answer (any ``` fence, including "```python code block"), or empty.
  - reasoning(rec): reasoning tokens of the record's own (non-sub) calls.
  - sweep(rec, thr=2.5): 1 if reasoning/rows > thr; None for rows < 200 (undefined there, see §4).
Usage (self-check on dev files): .venv/bin/python analysis_v3.py
"""
from __future__ import annotations

import json
import re
import sys

SWEEP_THRESHOLDS = (1.5, 2.5, 3.5)  # primary 2.5; H8 must hold at all three
SWEEP_MIN_ROWS = 200


def is_nonanswer(rec: dict) -> bool:
    a = str(rec.get("actual") or "").strip()
    return (not a) or ("```" in a)


def oolong_score(rec: dict) -> float:
    if is_nonanswer(rec):
        return 0.0
    gold = str(rec["expected"]).strip()
    if re.fullmatch(r"-?\d+", gold):
        nums = re.findall(r"-?\d+", str(rec["actual"]).replace(",", ""))
        return 0.75 ** abs(int(nums[-1]) - int(gold)) if nums else 0.0
    return float(bool(rec.get("isCorrect")))


def reasoning(rec: dict) -> int:
    return sum(c.get("reasoning", 0) for c in rec.get("calls", []) if not c.get("sub"))


def sweep(rec: dict, thr: float = 2.5):
    n = rec.get("rows") or 0
    if n < SWEEP_MIN_ROWS:
        return None
    return int(reasoning(rec) / n > thr)


def _selfcheck() -> None:
    """Reproduces the dev numbers quoted in FINDINGS/PREREG v3 (OOLONG semantic official scores; IV sweep counts)."""
    L = lambda f: [json.loads(l) for l in open(f)]
    want = {"runs/oolong/read-csv.graded.jsonl": 8.125, "runs/oolong/slice-read.graded.jsonl": 8.987,
            "runs/oolong/agent.graded.jsonl": 4.435, "runs/oolong/agent-final.graded.jsonl": 9.004,
            "runs/oolong-llmfix/agent-llm.graded.jsonl": 5.562}
    ok = True
    for f, w in want.items():
        got = sum(oolong_score(r) for r in L(f) if r["sel"] == "semantic")
        ok &= abs(got - w) < 0.01
        print(f"{'OK ' if abs(got - w) < 0.01 else 'BAD'} {f}: semantic official {got:.3f} (expected {w})")
    iv = sum(sweep(r) or 0 for k in ("k5", "k1", "k0") for r in L(f"runs/p6iv/{k}/read-csv.graded.jsonl"))
    ok &= iv == 36
    print(f"{'OK ' if iv == 36 else 'BAD'} IV in-vocab sweeps at 2.5: {iv} (expected 36)")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    _selfcheck()
