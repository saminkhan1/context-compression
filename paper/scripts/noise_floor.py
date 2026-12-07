"""U1 noise floor: per-item correctness flip rate and repeat spread of log tokens, per arm.
Usage: .venv/bin/python scripts/noise_floor.py runs/u1/<set>/<arm>.graded.jsonl [--ids ids.json]"""
import json, sys, math, statistics as st, collections
argv = sys.argv[1:]
ids = None
if "--ids" in argv:
    k = argv.index("--ids"); ids = set(json.load(open(argv[k + 1]))); argv = argv[:k] + argv[k + 2:]
args = argv
for f in args:
    by = collections.defaultdict(dict)
    for l in open(f):
        r = json.loads(l)
        if r.get("error") or (ids and r["id"] not in ids): continue
        by[r["id"]][r["repeat"]] = r
    full = {i: v for i, v in by.items() if len(v) >= 3}
    flips = sum(1 for v in full.values() if len({x["isCorrect"] for x in v.values()}) > 1)
    acc = [sum(x["isCorrect"] for x in v.values()) / len(v) for v in full.values()]
    reas = lambda x: sum(c.get("reasoning", 0) for c in x["calls"])
    tot = lambda x: sum(c["input"] + c["output"] for c in x["calls"])
    sd_r = [st.pstdev([math.log(max(1, reas(x))) for x in v.values()]) for v in full.values()]
    sd_t = [st.pstdev([math.log(tot(x)) for x in v.values()]) for v in full.values()]
    rep_acc = [sum(v[k]["isCorrect"] for v in full.values()) / len(full) for k in range(3)]
    trunc = sum(1 for v in full.values() for x in v.values() if x.get("truncated"))
    p90 = lambda xs: sorted(xs)[int(0.9 * len(xs))]
    print(f"{f.split('runs/')[-1]:40s} items={len(full)} acc/repeat={[round(100*a,1) for a in rep_acc]} "
          f"items with a correctness flip={flips} ({100*flips/len(full):.1f}%) truncated={trunc}\n"
          f"    within-item SD of log reasoning: median {st.median(sd_r):.2f}, p90 {p90(sd_r):.2f}  "
          f"(x-factor median {math.exp(st.median(sd_r)):.2f});  SD of log total tokens: median {st.median(sd_t):.3f}, p90 {p90(sd_t):.3f}")
