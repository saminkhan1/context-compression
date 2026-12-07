"""Per-item semantic operator (the third print-policy regime): one model call per row classifies that row's note.
Samples rows from semantic tables to measure per-item accuracy and tokens per call; total cost for a table is
linear in rows by construction, so a sample suffices. Usage: .venv/bin/python probes/semmap.py SEM_DIR OUT.jsonl --per-table 40"""
import argparse, json, random, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '.')
import harness2 as h, re, semgen

CLASSES = "late, damaged, wrong, overcharged, happy (happy means no problem)"

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("sem_dir"); ap.add_argument("out")
    ap.add_argument("--per-table", type=int, default=40); ap.add_argument("--workers", type=int, default=2); a = ap.parse_args()
    man = json.load(open(f"{a.sem_dir}/manifest.json"))
    tids = sorted({m["table"] for m in man}) if isinstance(man, list) else sorted(man)
    done = set()
    try: done = {(r["table"], r["order_id"]) for r in map(json.loads, open(a.out))}
    except FileNotFoundError: pass
    jobs = []
    for t in tids:
        rows = json.load(open(f"{a.sem_dir}/tables/{t}.json"))
        split, n, lvl, k = re.match(r"(\w+)-sem-n(\d+)-(S\d)-(\d+)$", t).groups()   # regenerate per-row gold
        full, _ = semgen.make(split, lvl, int(k), int(n))
        assert [{kk: v for kk, v in r.items() if kk != "_class"} for r in full] == rows, t
        for r, f in zip(rows, full): r["_class"] = f["_class"]
        for r in random.Random(t).sample(rows, min(a.per_table, len(rows))):
            if (t, r["order_id"]) not in done: jobs.append((t, r))
    print(f"{len(jobs)} per-item calls", flush=True)
    def one(job):
        t, r = job
        prompt = f"Order note: \"{r['note']}\"\nWhich issue does this note describe? Answer with one of: {CLASSES}."
        d = h.call(prompt, "minimal", 4000)
        if "error" in d: return {"table": t, "order_id": r["order_id"], "error": d["error"]}
        ans = d["content"].strip().lower().rstrip(".")
        return {"table": t, "order_id": r["order_id"], "gold": r["_class"], "actual": ans, "isCorrect": ans == r["_class"], **d["usage"]}
    with ThreadPoolExecutor(a.workers) as ex, open(a.out, "a") as fo:
        for rec in ex.map(one, jobs): fo.write(json.dumps(rec) + "\n"); fo.flush()
    print("SEMMAP-DONE", flush=True)

if __name__ == "__main__":
    main()
