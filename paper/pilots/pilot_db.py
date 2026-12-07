"""Exploratory DataBench pilot on the local Inkling server (not pre-registered).

Reuses bench/harness_db.py prompt builders and its official-comparator grade() unchanged.
Arms: agent | agent-nopreview | agent-forced (no preview; a FINAL before any execution is
rejected once with a fixed harness note) | table-lite (20-row sample CSV in context, graded
against sample_answer).
Usage: venv/bin/python pilot_db.py <qa.json> <ids.json> <out_dir> ARM [ARM...] [--effort minimal] [--workers 3]
"""
from __future__ import annotations

import argparse, json, re, sys, tempfile, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),"..","..","bench"))
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),"..",".."))
import harness_db as HD  # noqa: E402
import harness as H  # noqa: E402
from pilot import call, run_python  # noqa: E402

DB = HERE.parent / "data" / "databench" / "data"
FORCE_NOTE = "\n\n[harness]\nYou must run Python on ./data.parquet at least once before giving FINAL."


def run_arm(arm, q, effort, max_tokens):
    question, qtype = q["question"], q["type"]
    with tempfile.TemporaryDirectory() as tmp:
        if arm == "table-lite":
            df = pd.read_parquet(DB / q["dataset"] / "sample.parquet")
            d = call(HD.table_prompt(df.to_csv(index=False), question, qtype), effort, max_tokens)
            if "error" in d:
                return {"error": d["error"]}
            return {"actual": d["content"].strip(), "calls": [d["usage"]], "turns": 1, "latency": d["latency"]}
        df = pd.read_parquet(DB / q["dataset"] / "all.parquet")
        df.to_parquet(Path(tmp, "data.parquet"))
        task = HD.agent_prompt(HD.table_preview(df) if arm == "agent" else None, question, qtype)
        convo, calls, final, n_exec, lat, forced = "", [], None, 0, 0.0, False
        for _ in range(H.MAX_EXEC + 2):
            d = call(task + convo, effort, max_tokens)
            if "error" in d:
                return {"error": d["error"], "calls": calls}
            calls.append(d["usage"]); lat += d["latency"]
            reply = d["content"].strip()
            block = H.first_python_block(reply)
            if block is not None and n_exec < H.MAX_EXEC:
                n_exec += 1
                out = run_python(block, tmp, timeout=120)
                shown = out if len(out) <= H.OUT_TRUNC else out[: H.OUT_TRUNC] + "\n...[truncated]"
                convo += f"\n\n[your reply]\n{reply}\n\n[execution output]\n{shown}"
                continue
            if arm == "agent-forced" and n_exec == 0 and not forced:
                forced = True
                convo += f"\n\n[your reply]\n{reply}{FORCE_NOTE}"
                continue
            m = re.findall(r"^\s*FINAL:\s*(.*)$", reply, re.M)
            final = m[-1].strip() if m else reply
            break
        return {"actual": final or "", "calls": calls, "turns": len(calls), "executions": n_exec,
                "forced": forced, "transcript": convo, "latency": lat}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("qa"); ap.add_argument("ids"); ap.add_argument("out_dir"); ap.add_argument("arms", nargs="+")
    ap.add_argument("--effort", default="minimal"); ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--max-tokens", type=int, default=24000)
    a = ap.parse_args()
    want = set(json.loads(Path(a.ids).read_text()))
    qa = [r for r in json.loads(Path(a.qa).read_text()) if r["id"] in want]
    out_dir = Path(a.out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()
    for arm in a.arms:
        out = out_dir / f"{arm}.graded.jsonl"
        done = {json.loads(l)["id"] for l in open(out)} if out.exists() else set()
        todo = [q for q in qa if q["id"] not in done]
        print(f"{arm}: {len(todo)} questions", flush=True)

        def work(q, arm=arm, out=out):
            r = run_arm(arm, q, a.effort, a.max_tokens)
            expected = q["sample_answer"] if arm == "table-lite" else q["answer"]
            rec = {"id": q["id"], "arm": arm, "dataset": q["dataset"], "type": q["type"], "expected": expected,
                   "effort": a.effort, **r}
            rec["isCorrect"] = False if r.get("error") else HD.grade(rec)
            with lock, open(out, "a") as fh:
                fh.write(json.dumps(rec, default=str) + "\n")

        with ThreadPoolExecutor(a.workers) as ex:
            list(ex.map(work, todo))


if __name__ == "__main__":
    main()
