"""Compute-vs-comprehend generator (C3): orders tables with a free-text customer note.

Semantic load S: S0 the issue is a structured column `issue`; S1 the note states it with a literal keyword;
S2 the note paraphrases it without the keyword (family A notes for dev, held-out family B for test).
Compute load: table size N (reading must scan all N rows) and slice size (rows needing a semantic judgment):
  K1 one row (lookup), Ks a structured-filter slice of ~25 rows at any N, Kw the whole table.
Questions: K1 "which issue does the note on order X describe"; Ks/Kw "how many orders in <slice> report <issue>".
Gold by construction. Output layout and harness2 Source interface match gen.py.

Build: .venv/bin/python semgen.py build OUT_DIR --split dev|test --sizes 200 800 2400 --levels S0 S1 S2 --tables 3
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P))
import gen  # noqa: E402
from semantic_bank import CLASSES, ITEMS, S1, S2_A, S2_B  # noqa: E402

REGIONS = ["North", "South", "East", "West", "Central", "Online"]
PRODUCTS = [f"SKU-{i:03d}" for i in range(100, 120)]
CLASS_P = {"happy": 0.4, "late": 0.15, "damaged": 0.15, "wrong": 0.15, "overcharged": 0.15}
DESC = {"late": "a late delivery", "damaged": "a damaged item", "wrong": "a wrong item",
        "overcharged": "a billing problem (overcharged)", "happy": "no problem"}


def make(split: str, level: str, k: int, N: int):
    rnd = random.Random(gen.seed_of(split, "sem", level, k, N))
    bank = S1 if level == "S1" else (S2_A if split == "dev" else S2_B)
    rows = []
    for i in range(N):
        c = rnd.choices(list(CLASS_P), weights=list(CLASS_P.values()))[0]
        r = {"order_id": i + 1, "customer": f"{rnd.choice(gen.FIRST)} {rnd.choice(gen.LAST)}",
             "region": rnd.choice(REGIONS), "product": rnd.choice(PRODUCTS), "amount": rnd.randint(5, 5000)}
        note = rnd.choice(bank[c]).format(d=rnd.randint(3, 20), item=rnd.choice(ITEMS))
        if level == "S0":
            r["issue"] = c
            r["note"] = rnd.choice(["Order note on file.", "See ticket.", "Customer left a note.", "Logged by support."])
        else:
            r["note"] = note
        r["_class"] = c
        rows.append(r)
    return rows, rnd


def questions(rows, rnd, tid, level):
    N = len(rows)
    qs = []
    cls = [c for c in CLASSES if c != "happy"]

    def add(kind, text, gold, touched, answer_type="integer"):
        qs.append({"id": f"{tid}:{kind}", "table": tid, "op": kind, "prompt": text, "gold": gold, "rows": N,
                   "touched": touched, "sem": level, "answerType": answer_type})

    def ask_about(c):
        return f"have issue equal to {c}" if level == "S0" else f"have a note that reports {DESC[c]}"

    r = rows[rnd.randrange(N)]
    if level == "S0":
        add("K1", f"What is the issue of the order with order_id {r['order_id']}? Answer with one of: {', '.join(CLASSES)}.",
            r["_class"], 1, "string")
    else:
        add("K1", f"Which issue does the note of the order with order_id {r['order_id']} describe? Answer with one of: "
                  f"late, damaged, wrong, overcharged, happy (happy means no problem).", r["_class"], 1, "string")
    reg = rnd.choice(REGIONS)
    # slice of ~25 rows at any N: region (1/6) and amount above a threshold chosen so 6*25/N of amounts pass
    thr = int(round(5000 * max(0.0, 1 - 150 / N), -1))
    for kind, filt, where in (
        ("Ks", lambda x: x["region"] == reg and x["amount"] > thr, f"in region {reg} with amount greater than {thr}"),
        ("Kw", lambda x: True, "in the whole table"),
    ):
        sl = [x for x in rows if filt(x)]
        c = rnd.choice(cls)
        add(kind, f"How many orders {where} {ask_about(c)}?", sum(x["_class"] == c for x in sl), len(sl))
    return qs


def build(out: Path, split: str, tables: int, sizes=(200, 800, 2400), levels=("S0", "S1", "S2")):
    (out / "tables").mkdir(parents=True, exist_ok=True)
    allq, manifest = [], []
    tok = gen.tokenizer()
    for N in sizes:
      for level in levels:
        for k in range(tables):
            tid = f"{split}-sem-n{N}-{level}-{k}"
            rows, rnd = make(split, level, k, N)
            qs = questions(rows, rnd, tid, level)
            public = [{kk: v for kk, v in r.items() if kk != "_class"} for r in rows]
            (out / "tables" / f"{tid}.json").write_text(json.dumps(public, separators=(",", ":")))
            ct = len(tok.encode(gen.to_csv(public)).ids) if tok else None
            manifest.append({"table": tid, "sem": level, "rows": N, "csv_tokens": ct})
            for q in qs:
                q.update(width="sem", family="orders-notes", csv_tokens=ct, matched=None, preds=None, sel=None)
            allq += qs
    (out / "questions.json").write_text(json.dumps(allq, indent=0))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(f"built {len(manifest)} tables, {len(allq)} questions in {out}")


class Source(gen.Source):
    def meta(self, q):
        return {"dataset": q["table"], "type": q["op"], "expected": q["gold"],
                **{k: q.get(k) for k in ("table", "op", "rows", "touched", "sem", "csv_tokens", "answerType")}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build"]); ap.add_argument("out")
    ap.add_argument("--split", default="dev"); ap.add_argument("--tables", type=int, default=3)
    ap.add_argument("--sizes", type=int, nargs="+", default=[200, 800, 2400]); ap.add_argument("--levels", nargs="+", default=["S0", "S1", "S2"])
    a = ap.parse_args()
    build(Path(a.out), a.split, a.tables, a.sizes, a.levels)


if __name__ == "__main__":
    main()
