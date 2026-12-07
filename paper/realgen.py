"""Real-table generator for Study 3 (H2b): DataBench tables, row-subsampled, with templated questions whose gold
answers are computed by code. Operators match gen.py, so the Study 1 model predicts these cells without refitting.

Table selection (pre-registered rule): the 10 DataBench dev tables, plus 10 test tables drawn by sha256(name)
order among eligible tables. Eligible: >= 1,600 complete rows on the chosen columns, >= 2 categorical columns
(2-30 distinct values) and >= 1 integer-valued numeric column, after projection.
Projection: row_id (added, 1-based) + 2 categorical + up to 2 integer columns + up to 3 short other columns
(mean string length <= 24), in original column order. Rows with nulls in the chosen columns are dropped.

Build: .venv/bin/python realgen.py build OUT_DIR --split dev|test [--sizes 200 800 1600]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

import pandas as pd

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P))
import gen  # noqa: E402

DB = P / "data" / "databench" / "data"
SPLIT = json.loads((P.parent / "bench" / "databench" / "split.json").read_text())


def project(df: pd.DataFrame):
    cats, ints, other = [], [], []
    for c in df.columns:
        s = df[c].dropna()
        if len(s) < 0.9 * len(df):
            continue
        try:
            nun = s.nunique()
        except TypeError:          # list/array-valued cells (e.g. category lists): not a scalar column
            continue
        if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
            if (s == s.round()).all() and nun > 30 and s.abs().max() < 1e9:
                ints.append(c)
            elif 2 <= nun <= 30:
                cats.append(c)
        elif pd.api.types.is_object_dtype(s) or pd.api.types.is_string_dtype(s) or pd.api.types.is_bool_dtype(s):
            try:
                st = s.astype(str)
            except Exception:
                continue
            if 2 <= nun <= 30 and st.str.len().mean() <= 24:
                cats.append(c)
            elif st.str.len().mean() <= 24:
                other.append(c)
    if len(cats) < 2 or not ints:
        return None
    keep = set(cats[:2] + ints[:2] + other[:3])
    cols = [c for c in df.columns if c in keep]
    sub = df[cols].dropna()
    for c in ints[:2]:
        sub = sub.assign(**{c: sub[c].astype("int64")})
    for c in cols:
        if c not in ints[:2]:
            sub = sub.assign(**{c: sub[c].astype(str)})
    return sub, cats[:2], ints[:2]


def eligible_tables(split: str):
    names = SPLIT["dev"] if split == "dev" else sorted(SPLIT["test"], key=lambda n: hashlib.sha256(n.encode()).hexdigest())
    out = []
    for n in names:
        pr = project(pd.read_parquet(DB / n / "all.parquet"))
        if pr is None:
            continue
        sub, cats, ints = pr
        if len(sub) >= 1600 or split == "dev":
            out.append((n, sub, cats, ints))
        if split == "test" and len(out) == 10:
            break
    return out


def questions_for(rows, cats, ints, rnd, tid):
    n = len(rows)
    c1, c2 = cats
    num = ints[0]
    out = []

    def add(op, text, gold, touched, matched, preds, sel, at, ids):
        out.append({"id": f"{tid}:{op}", "table": tid, "op": op, "prompt": text, "gold": gold, "rows": n, "touched": touched,
                    "matched": matched, "preds": preds, "sel": sel, "answerType": at, "match_ids": ids})

    def freqs(c):
        f = {}
        for r in rows:
            f[r[c]] = f.get(r[c], 0) + 1
        return f
    # low-selectivity predicate on the categorical with more levels; ~40% predicate on a value distinct from it
    if len(freqs(c2)) > len(freqs(c1)):
        c1, c2 = c2, c1
    f1 = freqs(c1)
    v = sorted(f1, key=lambda x: abs(f1[x] / n - 0.12))[0]                 # ~12% selectivity value
    hi_col, fh = c1, f1
    cand = [x for x in sorted(f1, key=lambda x: abs(f1[x] / n - 0.4)) if x != v]
    if not cand or abs(f1[cand[0]] / n - 0.4) > 0.25:
        hi_col, fh = c2, freqs(c2)
        cand = sorted(fh, key=lambda x: abs(fh[x] / n - 0.4))
    hi = cand[0]
    w = rnd.choice(sorted({r[c2] for r in rows}))
    r0 = rows[rnd.randrange(n)]
    add("lookup", f"What is the {num} of the row with row_id {r0['row_id']}?", r0[num], 1, 1, 0, "key", "integer", [r0["row_id"]])
    s = [r for r in rows if r[c1] == v]
    add("count", f"How many rows have {c1} equal to {v}?", len(s), n, len(s), 1, "low", "integer", [r["row_id"] for r in s])
    s = [r for r in rows if r[hi_col] == hi]
    add("count-hi", f"How many rows have {hi_col} equal to {hi}?", len(s), n, len(s), 1, "high", "integer", [r["row_id"] for r in s])
    s = [r for r in rows if r[c1] == v and r[c2] == w]
    add("count2", f"How many rows have {c1} equal to {v} and {c2} equal to {w}?", len(s), n, len(s), 2, "mid", "integer", [r["row_id"] for r in s])
    s = [r for r in rows if r[c1] == v]
    add("sum", f"What is the total {num} of rows with {c1} equal to {v}?", int(sum(r[num] for r in s)), n, len(s), 1, "low", "integer", [r["row_id"] for r in s])
    mx = [r[num] for r in s]
    if mx and mx.count(max(mx)) == 1:
        add("max", f"What is the highest {num} among rows with {c1} equal to {v}?", int(max(mx)), n, len(s), 1, "low", "integer", [r["row_id"] for r in s])
    q = max(1, n // 4)
    a0 = rnd.randrange(0, n - q + 1)
    rng = rows[a0:a0 + q]
    s = [r for r in rng if r[hi_col] == hi]
    add("count-range", f"Among rows with row_id from {rng[0]['row_id']} to {rng[-1]['row_id']} inclusive, how many have {hi_col} equal to {hi}?",
        len(s), q, len(s), 1, "high", "integer", [r["row_id"] for r in s])
    add("sum-range", f"Among rows with row_id from {rng[0]['row_id']} to {rng[-1]['row_id']} inclusive, what is the total {num} of those with {hi_col} equal to {hi}?",
        int(sum(r[num] for r in s)), q, len(s), 1, "high", "integer", [r["row_id"] for r in s])
    return out


def build(out: Path, split: str, sizes):
    (out / "tables").mkdir(parents=True, exist_ok=True)
    tok = gen.tokenizer()
    allq, manifest = [], []
    for name, sub, cats, ints in eligible_tables(split):
        for n in sizes:
            if len(sub) < n:
                continue
            seed = gen.seed_of(split, "real", name, n)
            idx = sorted(random.Random(seed).sample(range(len(sub)), n))
            df = sub.iloc[idx].reset_index(drop=True)
            df.insert(0, "row_id", range(1, n + 1))
            rows = json.loads(df.to_json(orient="records"))
            tid = f"{split}-real-{name}-n{n}"
            (out / "tables" / f"{tid}.json").write_text(json.dumps(rows, separators=(",", ":")))
            ct = len(tok.encode(gen.to_csv(rows)).ids) if tok else None
            if ct and ct > 90_000:
                continue
            manifest.append({"table": tid, "source": name, "rows": n, "cols": list(rows[0]), "cats": cats, "ints": ints,
                             "csv_tokens": ct, "seed": seed})
            qs = questions_for(rows, cats, ints, random.Random(seed + 1), tid)
            for q in qs:
                q.update(width="real", family=name, csv_tokens=ct)
            allq += qs
    (out / "questions.json").write_text(json.dumps(allq, indent=0, default=str))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, default=str))
    print(f"built {len(manifest)} tables, {len(allq)} questions in {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build"]); ap.add_argument("out")
    ap.add_argument("--split", default="dev"); ap.add_argument("--sizes", type=int, nargs="+", default=[200, 800, 1600])
    a = ap.parse_args()
    build(Path(a.out), a.split, a.sizes)


if __name__ == "__main__":
    main()
