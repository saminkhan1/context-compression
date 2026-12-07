#!/bin/bash
# Grade pilot outputs with the TOON benchmark's own comparator (bench/grade.ts, unmodified).
S="$(cd "$(dirname "$0")" && pwd)"
export TOON_REPO="$S/../data/toon-repo"
for d in "$S"/out-small-9001 "$S"/out-large-9001; do
  [ -d "$d" ] || continue
  node "$(cd "$(dirname "$0")/../.." && pwd)/bench/grade.ts" "$d"/*.jsonl
done
"$S/../.venv/bin/python" - "$S" <<'EOF'
import json, sys, statistics as st, collections, random
from pathlib import Path
S = Path(sys.argv[1])
def tok(r): return sum(c["input"] + c["output"] for c in r.get("calls", []))
for d in ("out-small-9001", "out-large-9001"):
    p = S / d
    if not p.exists(): continue
    arms = {f.name.split(".")[0]: {json.loads(l)["id"]: json.loads(l) for l in open(f)} for f in p.glob("*.graded.jsonl")}
    if not arms: continue
    common = set.intersection(*[set(v) for v in arms.values()])
    print(f"\n## {d}  (questions answered by every arm: {len(common)})")
    for arm, rs in sorted(arms.items()):
        rr = [rs[i] for i in common]
        acc = sum(r["isCorrect"] for r in rr) / len(rr)
        reas = st.mean(sum(c.get("reasoning", 0) for c in r.get("calls", [])) for r in rr)
        lat = st.mean(r.get("latency", 0) for r in rr)
        ex = st.mean(r.get("executions", 0) or 0 for r in rr)
        z = sum(1 for r in rr if r.get("executions") == 0 and arm != "toon")
        trunc = sum(1 for r in rr if "length" in (r.get("finish") or []))
        print(f"{arm:16s} acc {100*acc:5.1f}%  tok/Q {st.mean(tok(r) for r in rr):8,.0f}  reasoning/Q {reas:7,.0f}  "
              f"latency/Q {lat:5.1f}s  execs {ex:.2f}  zero-exec {z}  hit-max-tokens {trunc}  errors {sum(1 for r in rr if r.get('error'))}")
        by = collections.defaultdict(list)
        for r in rr: by[r["type"]].append(r["isCorrect"])
        print("     by type:", {k: f"{100*sum(v)/len(v):.0f}% (n={len(v)})" for k, v in sorted(by.items())})
    # paired cluster bootstrap (cluster = dataset) for agent vs others
    if "agent" in arms:
        for other in arms:
            if other == "agent": continue
            ids = sorted(common)
            byc = collections.defaultdict(list)
            for i in ids: byc[arms["agent"][i]["dataset"]].append(i)
            keys = list(byc); rnd = random.Random(1); draws = []; ratios = []
            stat = {k: (sum(arms["agent"][i]["isCorrect"] for i in byc[k]), sum(arms[other][i]["isCorrect"] for i in byc[k]), len(byc[k]),
                        sum(tok(arms["agent"][i]) for i in byc[k]), sum(tok(arms[other][i]) for i in byc[k])) for k in keys}
            for _ in range(5000):
                s = [stat[rnd.choice(keys)] for _ in keys]; n = sum(x[2] for x in s)
                draws.append((sum(x[0] for x in s) - sum(x[1] for x in s)) / n); ratios.append(sum(x[4] for x in s) / sum(x[3] for x in s))
            draws.sort(); ratios.sort()
            print(f"  agent - {other}: {100*st.mean(draws):+.1f} pp [{100*draws[125]:+.1f}, {100*draws[4874]:+.1f}]  "
                  f"token ratio {other}/agent {st.mean(ratios):.2f}x [{ratios[125]:.2f}, {ratios[4874]:.2f}]  ({len(keys)} dataset clusters)")
EOF
