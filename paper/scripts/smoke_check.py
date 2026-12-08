"""Positive-control gate (PREREGISTRATION_v3 §2): every tool arm must be shown to execute its tool before it runs.

An arm FAILS if any record shows a harness-side failure: an infrastructure error, ModuleNotFoundError, or an
execution timeout. Otherwise it PASSES if at least one record meets the arm's positive criterion. The model may
legitimately decide not to call a tool on some question; the gate only proves that the tool can execute. Criteria
(the tool actually ran; a correct answer is not required):
  agent, agent-final:  >= 1 code execution, and no ModuleNotFoundError or "ERROR: timeout" in the transcript
  agent-llm(-final):   >= 1 sub-call (a model call made from inside code)
  slice-read:          the record has slice_rows, i.e. the selection code ran and returned
  choice:              the record has a choice field, and its tools_used is not empty
  read-*:              a non-empty answer, and the reading call did not hit the length limit
Exit status 1 if any arm fails. A failed arm is dropped from confirmatory claims (§7).
Usage: .venv/bin/python scripts/smoke_check.py RUN_DIR [RUN_DIR ...]
"""
import json
import sys
from pathlib import Path


def hard_fail(r: dict) -> str | None:
    if r.get("error"):
        return f"infrastructure error: {r['error']}"
    t = str(r.get("transcript") or "")
    if "ModuleNotFoundError" in t or "ERROR: timeout" in t:
        return "execution error in transcript"
    return None


def check(arm: str, r: dict) -> str | None:
    if arm in ("agent", "agent-final"):
        if not r.get("executions"):
            return "no code execution"
    elif arm in ("agent-llm", "agent-llm-final"):
        if not any(c.get("sub") for c in r.get("calls", [])):
            return "no sub-call executed"
    elif arm == "slice-read":
        if "slice_rows" not in r:
            return "slice selection did not run"
    elif arm == "choice":
        if "choice" not in r or not r.get("tools_used"):
            return "no tool used"
    elif arm.startswith("read-"):
        calls = [c for c in r.get("calls", []) if not c.get("sub")]
        if not str(r.get("actual") or "").strip() or (calls and calls[-1].get("finish") == "length"):
            return "empty or length-limited answer"
    return None


def main() -> None:
    bad = 0
    for d in sys.argv[1:]:
        for f in sorted(Path(d).glob("*.jsonl")):
            if f.name.endswith(".graded.jsonl"):
                continue
            arm = f.stem
            recs = [json.loads(l) for l in open(f)]
            hard = [(r["id"], why) for r in recs if (why := hard_fail(r))]
            positive = [r for r in recs if not check(arm, r)]
            ok = bool(recs) and not hard and bool(positive)
            bad += not ok
            print(f"{'PASS' if ok else 'FAIL'} {d}/{arm}: {len(positive)}/{len(recs)} records show the tool executing"
                  + (f"; harness failures {hard[:3]}" if hard else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
