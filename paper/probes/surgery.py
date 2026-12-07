"""Trace surgery on count traces: cut the enumeration about 40% of the way through, optionally corrupt the last
enumerated non-matching row into a false match (+1), let the model continue, then force the answer.
Measures delta propagation (answer = gold + 1) vs recovery (answer = gold), against an uncorrupted control at the
same cut. Dev only. Usage: .venv/bin/python probes/surgery.py GEN_DIR RUN_DIR OUT.jsonl --rows 50 400 --repeats 2"""
import argparse, gzip, json, re, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '.'); sys.path.insert(0, 'probes')
import harness2 as h, raw, gen

def plan(trace: str, target: str, at: float = 0.4):
    """Find the enumerated line nearest `at` of the trace that names a non-target value of the target's column.
    Returns (prefix_through_line, corrupted_prefix) or None."""
    fam = re.escape(re.sub(r"\d+", "#", target)).replace("\\#", "#").replace("#", r"\d+")
    pat = re.compile(rf"(?m)^(\s*\d+\b[^\n]*?)\b({fam})\b([^\n]*)$")
    # restrict to the FIRST enumeration pass: numbered lines until the row id drops sharply (a restart/verification pass)
    ids = [(int(x.group(1)), x.start()) for x in re.finditer(r"(?m)^\s*(\d{1,5})\b", trace)]
    end, prev = len(trace), 0
    for rid, pos in ids:
        if prev and rid < prev * 0.5 and prev > 5: end = pos; break
        prev = max(prev, rid)
    first = [x for x in ids if x[1] < end]
    if not first: return None
    lo, hi = first[0][1], first[-1][1]
    cands = [m for m in pat.finditer(trace) if m.group(2) != target and lo <= m.start() < end]
    if not cands: return None
    m = min(cands, key=lambda m: abs(m.start() - (lo + at * (hi - lo))))
    line = m.group(0)
    bad = m.group(1) + target + re.sub(r"\bno\b", "yes", m.group(3))
    return trace[: m.end()] + "\n", trace[: m.start()] + bad + "\n", line, bad

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("gen_dir"); ap.add_argument("run_dir"); ap.add_argument("out")
    ap.add_argument("--rows", type=int, nargs="+", default=[50, 400]); ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--workers", type=int, default=2); a = ap.parse_args()
    src = h.source("gen:" + a.gen_dir)
    Q = {q["id"]: q for q in json.load(open(f"{a.gen_dir}/questions.json"))}
    jobs = []
    for l in gzip.open(f"{a.run_dir}/traces/read-csv.jsonl.gz", "rt"):
        r = json.loads(l); q = Q.get(r["id"])
        if not (q and q["op"] == "count" and q["rows"] in a.rows and r["calls"]): continue
        tgt = re.search(r"equal to (\S+?)\?$", q["prompt"]).group(1)
        p = plan(r["calls"][-1]["reasoning"], tgt)
        if p is None: print("no corruptible line:", r["id"]); continue
        for cond in ("control", "corrupt"):
            for k in range(a.repeats): jobs.append((r["id"], cond, k, p))
    done = set()
    try: done = {(d["id"], d["cond"], d["rep"]) for d in map(json.loads, open(a.out))}
    except FileNotFoundError: pass
    jobs = [j for j in jobs if j[:3] not in done]
    print(f"{len(jobs)} continuations to run", flush=True)
    def one(job):
        i, cond, k, (ctl, bad, line, badline) = job; q = Q[i]
        pre = raw.prompt(h.H.SYSTEM, src.read_prompt(q, "csv")) + raw.THINK + (bad if cond == "corrupt" else ctl)
        try:
            c = raw.complete(pre, 24000)                       # continue reasoning (answer text gets appended)
            ans = raw.complete(pre + c["text"] + raw.ANSWER, 40)  # force a clean answer
        except Exception as e: return {"id": i, "cond": cond, "rep": k, "error": str(e)}
        pre_cut = ctl[: -len(line) - 1] if ctl.endswith(line + "\n") else ctl
        stated = re.findall(r"(?i)(?:total|count|so far|=)\s*(?:is\s*)?(\d+)\s*$", pre_cut, re.M)
        rec = {"id": i, "rows": q["rows"], "cond": cond, "rep": k, "orig_line": line, "bad_line": badline,
               "total_stated_before_cut": stated[-1] if stated else None,
               "cut_chars": len(ctl), "cont_chars": len(c["text"]), "cont_finish": c["finish"],
               "expected": q["gold"], "actual": ans["text"].strip(),
               "cut_tail": (bad if cond == "corrupt" else ctl)[-600:], "cont_text": c["text"]}
        rec["isCorrect"] = gen.grade(rec)
        try: rec["delta"] = float(re.findall(r"-?\d+", rec["actual"].replace(",", ""))[-1]) - q["gold"]
        except Exception: rec["delta"] = None
        rec["mentions_line"] = bool(re.search(r"\b" + re.escape(badline.split()[0]) + r"\b", c["text"]))
        return rec
    with ThreadPoolExecutor(a.workers) as ex, open(a.out, "a") as fo:
        for rec in ex.map(one, jobs):
            fo.write(json.dumps(rec) + "\n"); fo.flush()
    print("SURGERY-DONE", flush=True)

if __name__ == "__main__":
    main()
