"""Zero-serial-step answers: the reasoning channel is closed immediately (empty trace), so the answer comes from
parallel computation inside forward passes only. S samples per question give the answer distribution.
Theory: lookup (Index) and max are O(1)-CoT in idealized models, count is Omega(n); approximate counting in parallel
predicts Weber-like error (sd grows with k), and majority with a large margin should be answerable.
Usage: .venv/bin/python probes/zerothink.py SRC_SPEC OUT.jsonl [--rows ..] [--ops ..] [--samples 4]"""
import argparse, json, re, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '.'); sys.path.insert(0, 'probes')
import harness2 as h, raw, gen

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--rows", type=int, nargs="*"); ap.add_argument("--ops", nargs="*"); ap.add_argument("--samples", type=int, default=4)
    ap.add_argument("--workers", type=int, default=2); a = ap.parse_args()
    src = h.source(a.src); d = a.src.split(":", 1)[1]
    Q = [q for q in json.load(open(f"{d}/questions.json")) if (not a.rows or q["rows"] in a.rows) and (not a.ops or q["op"] in a.ops)]
    done = set()
    try: done = {(r["id"], r["sample"]) for r in map(json.loads, open(a.out))}
    except FileNotFoundError: pass
    jobs = [(q, s) for q in Q for s in range(a.samples) if (q["id"], s) not in done]
    print(f"{len(Q)} questions, {len(jobs)} zero-think answers to run", flush=True)
    def one(job):
        q, s = job
        p = raw.prompt(h.H.SYSTEM, src.read_prompt(q, "csv")) + raw.THINK + raw.ANSWER
        try: r = raw.complete(p, 40)
        except Exception as e: return {"id": q["id"], "sample": s, "error": str(e)}
        rec = {"id": q["id"], "sample": s, "op": q["op"], "rows": q["rows"], "matched": q.get("matched"), "margin": q.get("margin"),
               "expected": q["gold"], "actual": r["text"].strip(), "prompt_tokens": r["usage"].get("prompt_tokens"), "finish": r["finish"]}
        rec["isCorrect"] = gen.grade(rec)
        try: rec["delta"] = float(re.findall(r"-?\d[\d,]*\.?\d*", rec["actual"])[-1].replace(",", "")) - float(q["gold"])
        except Exception: rec["delta"] = None
        return rec
    with ThreadPoolExecutor(a.workers) as ex, open(a.out, "a") as fo:
        for rec in ex.map(one, jobs): fo.write(json.dumps(rec) + "\n"); fo.flush()
    print("ZERO-DONE", flush=True)

if __name__ == "__main__":
    main()
