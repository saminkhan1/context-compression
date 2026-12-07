"""Align reading-arm reasoning traces to table rows (C2, trace anatomy).

A trace line mentions row i when (1) it starts with i (optionally after "row", "id", "#", "-", "*" or "(") followed
by a non-digit, and (2) it contains, as a whole word, at least one other field value of row i (a categorical value,
the numeric value, the boolean flag value, or a name token). Condition (2) guards precision against numbers that are
values, not ids. Lines are first split into segments at ", <digit>" so inline lists ("1 false, 2 false") count.

Per record: enumerated rows, coverage of the touched rows, recall of the qualifying rows (match_ids), the strategy
class (enumerate >= 90% of touched rows; partial 20-90%; selective < 20% with >= 1 qualifying row; none) and, for
wrong count answers, the missed and extra qualifying rows.

Usage: .venv/bin/python trace_align.py GEN_DIR RUN_DIR/read-csv.graded.jsonl [--sample 30 --show]
"""
from __future__ import annotations

import argparse
import gzip
import json
import random
import re
from pathlib import Path

SPLIT = re.compile(r"[,;]\s+(?=\d)")  # "1 false, 2 false, 3 true" -> one segment per row (CSV echoes have no space)
LINE = re.compile(r"^\s*(?:[-*•]\s*)?(?:\(|#|row\s*|id\s*[:=]?\s*)?(\d{1,5})(?=\D|$)(.*)$", re.I)


def row_tokens(row: dict, idc: str) -> set[str]:
    toks = set()
    for k, v in row.items():
        if k == idc:
            continue
        s = str(v).lower() if isinstance(v, bool) else str(v)
        toks.add(s.lower())
        if " " in s:
            toks.update(t.lower() for t in s.split() if len(t) > 2)
    return toks


def align(trace: str, rows: list[dict], idc: str) -> dict:
    by_id = {r[idc]: r for r in rows}
    toks = {}
    hits: dict[int, list[str]] = {}
    segs = (seg for line in trace.splitlines() for seg in SPLIT.split(line))
    for line in segs:
        m = LINE.match(line)
        if not m:
            continue
        i = int(m.group(1))
        if i not in by_id:
            continue
        rest = m.group(2).lower()
        if i not in toks:
            toks[i] = row_tokens(by_id[i], idc)
        if any(re.search(r"(?<![\w-])" + re.escape(t) + r"(?![\w-])", rest) for t in toks[i]):
            hits.setdefault(i, []).append(line.strip()[:160])
    return hits


def analyse(gen_dir: Path, graded: Path, sample: int = 0, show: bool = False):
    qs = {q["id"]: q for q in json.loads((gen_dir / "questions.json").read_text())}
    tr = {}
    tfile = graded.parent / "traces" / (graded.name.replace(".graded.jsonl", ".jsonl.gz"))
    for l in gzip.open(tfile, "rt"):
        t = json.loads(l)
        tr[(t["id"], t["repeat"])] = t["calls"][-1]["reasoning"]
    out = []
    for l in open(graded):
        r = json.loads(l)
        q = qs.get(r["id"])
        if q is None or q.get("match_ids") is None or (r["id"], r["repeat"]) not in tr:
            continue
        rows = json.loads((gen_dir / "tables" / f"{q['table']}.json").read_text())
        idc = next(iter(rows[0]))
        hits = align(tr[(r["id"], r["repeat"])], rows, idc)
        if q["op"] in ("count-range", "sum-range"):
            m = re.search(r"from (\d+) to (\d+)", q["prompt"])
            touched = set(range(int(m.group(1)), int(m.group(2)) + 1))
        elif q["op"] == "lookup":
            touched = set(q["match_ids"])
        else:
            touched = {x[idc] for x in rows}
        mids = set(q["match_ids"])
        cov = len(set(hits) & touched) / len(touched)
        rec = len(set(hits) & mids) / len(mids) if mids else None
        strat = ("enumerate" if cov >= 0.9 else "partial" if cov >= 0.2 else
                 "selective" if (rec or 0) > 0 else "none")
        out.append({"id": r["id"], "repeat": r["repeat"], "op": q["op"], "rows": q["rows"], "touched": len(touched),
                    "correct": r["isCorrect"], "truncated": r.get("truncated"), "coverage": round(cov, 3),
                    "qual_recall": None if rec is None else round(rec, 3), "strategy": strat,
                    "missed": sorted(mids - set(hits))[:20], "n_hits": len(hits), "_hits": hits})
    if sample:
        rnd = random.Random(7)
        for o in rnd.sample(out, min(sample, len(out))):
            ex = rnd.sample(sorted(o["_hits"].items()), min(3, len(o["_hits"]))) if o["_hits"] else []
            print(f"{o['id']} cov={o['coverage']} rec={o['qual_recall']} {o['strategy']}")
            if show:
                for i, lines in ex:
                    print(f"    row {i}: {lines[0]}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gen_dir"); ap.add_argument("graded"); ap.add_argument("--sample", type=int, default=0)
    ap.add_argument("--show", action="store_true"); ap.add_argument("--out")
    a = ap.parse_args()
    res = analyse(Path(a.gen_dir), Path(a.graded), a.sample, a.show)
    from collections import Counter
    print(f"{len(res)} records; strategies {Counter(o['strategy'] for o in res)}")
    for op in sorted({o["op"] for o in res}):
        rs = [o for o in res if o["op"] == op]
        print(f"  {op:12s} n={len(rs):3d} mean coverage {sum(o['coverage'] for o in rs)/len(rs):.2f}  "
              f"mean qualifying recall {sum((o['qual_recall'] or 0) for o in rs)/len(rs):.2f}  acc {sum(o['correct'] for o in rs)/len(rs):.2f}")
    if a.out:
        Path(a.out).write_text("".join(json.dumps({k: v for k, v in o.items() if k != "_hits"}) + "\n" for o in res))


if __name__ == "__main__":
    main()
