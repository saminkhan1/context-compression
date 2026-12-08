"""Forced-answer (truncation) curves on existing read-csv traces: P(correct | trace cut at fraction f of its length).
Reuses recorded traces, so the cost is prefill (mostly cached) plus a short answer. Dev only.
Usage: .venv/bin/python probes/truncate.py GEN_DIR RUN_DIR OUT.jsonl --rows 400 50 --ops count sum max lookup count2"""
import argparse, gzip, json, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '.'); sys.path.insert(0, 'probes')
import harness2 as h, raw, gen

FRACS = [0.0, 0.25, 0.5, 0.75, 1.0]  # overridable with --fracs

def cut(trace: str, f: float) -> str:
    """Prefix of about fraction f of the trace, ending at a line boundary (f=0 gives the empty trace)."""
    if f <= 0: return ""
    if f >= 1: return trace
    i = trace.rfind("\n", 0, int(len(trace) * f))
    return trace[: i + 1] if i > 0 else trace[: int(len(trace) * f)]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("gen_dir"); ap.add_argument("run_dir"); ap.add_argument("out")
    ap.add_argument("--rows", type=int, nargs="+", default=[400]); ap.add_argument("--ops", nargs="+", default=["count", "sum", "max", "lookup", "count2"])
    ap.add_argument("--workers", type=int, default=2); ap.add_argument("--fracs", type=float, nargs="+"); a = ap.parse_args()
    fracs = a.fracs or FRACS
    src = h.source("gen:" + a.gen_dir)
    Q = {q["id"]: q for q in json.load(open(f"{a.gen_dir}/questions.json"))}
    T = {}
    for l in gzip.open(f"{a.run_dir}/traces/read-csv.jsonl.gz", "rt"):
        r = json.loads(l); q = Q.get(r["id"])
        if q and r.get("repeat", 0) == 0 and q["op"] in a.ops and q["rows"] in a.rows and r["calls"]: T[r["id"]] = r["calls"][-1]["reasoning"]  # repeat-0 traces only (v3 §3)
    done = set()
    try: done = {(d["id"], d["frac"]) for d in map(json.loads, open(a.out))}
    except FileNotFoundError: pass
    jobs = [(i, f) for i in sorted(T) for f in fracs if (i, f) not in done]
    print(f"{len(T)} traces, {len(jobs)} forced answers to run", flush=True)
    def one(job):
        i, f = job; q = Q[i]; pre = cut(T[i], f)
        p = raw.prompt(h.H.SYSTEM, src.read_prompt(q, "csv")) + raw.THINK + pre + raw.ANSWER
        try: r = raw.complete(p, 40)
        except Exception as e: return {"id": i, "frac": f, "error": str(e)}
        rec = {"id": i, "op": q["op"], "rows": q["rows"], "matched": q["matched"], "frac": f, "prefix_chars": len(pre),
               "trace_chars": len(T[i]), "expected": q["gold"], "actual": r["text"].strip(), "finish": r["finish"]}
        rec["isCorrect"] = gen.grade(rec); return rec
    with ThreadPoolExecutor(a.workers) as ex, open(a.out, "a") as fo:
        for rec in ex.map(one, jobs):
            fo.write(json.dumps(rec) + "\n"); fo.flush()
    print("TRUNCATE-DONE", flush=True)

if __name__ == "__main__":
    main()
