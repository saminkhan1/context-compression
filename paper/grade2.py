"""Grade harness2 outputs -> <file>.graded.jsonl.
TOON-source files: the TOON benchmark's own comparator (bench/grade.ts, unmodified; TOON repo at the pinned commit).
DataBench files: the official databench_eval comparator via bench/harness_db.grade (unmodified).
Generator files: exact comparison defined in gen.py. Truncated or errored records are always incorrect.
Usage: .venv/bin/python grade2.py runs/<dir>/*.jsonl
"""
import json, os, subprocess, sys
from pathlib import Path
P = Path(__file__).resolve().parent
sys.path[:0] = [str(P), str(P.parent / "bench")]
for f in [Path(x) for x in sys.argv[1:] if not x.endswith(".graded.jsonl")]:
    recs = [json.loads(l) for l in open(f) if l.strip()]
    if not recs:
        continue
    src = recs[0].get("source", "")
    if src == "databench" or src.startswith("gen"):
        if src == "databench":
            import harness_db as HD
            g = lambda r: HD.grade({**r, "expected": r["expected"]})
        else:
            import gen
            g = gen.grade
        out = []
        for r in recs:
            ok = False if (r.get("error") or r.get("actual") is None) else bool(g(r))
            out.append({**r, "isCorrect": ok, "isCorrectLenient": ok})
        f.with_suffix(".graded.jsonl").write_text("".join(json.dumps(r) + "\n" for r in out))
    else:
        env = {**os.environ, "TOON_REPO": str(P / "data" / "toon-repo")}
        subprocess.run(["node", str(P.parent / "bench" / "grade.ts"), str(f)], check=True, env=env)
    print("graded", f)
