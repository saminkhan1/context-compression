"""Convert an established benchmark into the gen-style layout (tables/*.json + questions.json) so the existing
harness arms run on it unchanged. External data is read with pandas only; nothing from it is executed.

OOLONG-synth (Bertsch et al., arXiv 2511.02817; HF oolongbench/oolong-synth @81d2f8d, MIT):
- Native context windows and native questions with the released gold. Windows: the first --per-cell windows by
  context_window_id per (dataset, length). Questions: a deterministic per-regime cap (--semantic/--hybrid/--structured),
  priority by task type then id; date and other unsupported answer types are skipped.
- Rows are the window's items without labels: date, user, text. The window's own header paragraph (the label
  definition) is kept verbatim in the prompt.
- Only the answer-format sentence is rewritten, to fit the harness's answer contract.
- Questions are tagged by regime:
  - semantic: whole-window label aggregation;
  - hybrid: a structured filter (user or date) plus a label aggregation;
  - structured: user/date only, exactly computable by code.
Usage: .venv/bin/python -I extgen.py oolong SRC_DIR OUT_DIR --windows spam:8192 spam:32768 trec_coarse:8192 trec_coarse:16384"""
import argparse, ast, glob, json, re, sys
from pathlib import Path
import pandas as pd

LINE = re.compile(r"^Date: (.*?) \|\| User: (\d+) \|\| Instance: (.*)$")

def regime(row) -> str:
    if row.task_group == "counting": return "semantic"
    return "hybrid" if "label" in row.question.lower() else "structured"

def rewrite(q: str, at: str) -> str | None:
    body = re.split(r"\s*Give your final answer", q)[0].strip().replace("In the above data", "In the table")
    if at == "ANSWER_TYPE.LABEL": return body + " Answer with only the label."
    if at == "ANSWER_TYPE.NUMERIC": return body + " Answer with only the number."
    if at == "ANSWER_TYPE.USER": return body + " Answer with only the user ID."
    if at == "ANSWER_TYPE.COMPARISON":
        m = re.search(r"where \[X\] is (.*?)\.?$", q)
        return body + (f" Answer with only one of: {m.group(1)}." if m else "")
    return None  # dates and other types: skipped

def oolong(src: str, out: Path, windows: list[str], per_regime: dict, per_cell: int = 1, pattern: str = "*.parquet"):
    df = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{src}/{pattern}"))]).sort_values("id")
    (out / "tables").mkdir(parents=True, exist_ok=True)
    qs, man = [], []
    for spec in windows:
        ds, ln = spec.split(":"); sub = df[(df.dataset == ds) & (df.context_len == int(ln))]
        for wid in sorted(sub.context_window_id.unique())[:per_cell]:  # first per_cell windows by context_window_id
            add_window(sub[sub.context_window_id == wid], ds, ln, wid, out, per_regime, qs, man)
    (out / "questions.json").write_text(json.dumps(qs, indent=0, ensure_ascii=False))
    (out / "manifest.json").write_text(json.dumps(man, indent=1))
    print(f"built {len(man)} OOLONG windows, {len(qs)} questions in {out}")


def add_window(w, ds, ln, wid, out, per_regime, qs, man):
    text = w.iloc[0].context_window_text
    header = text.split("\nDate:")[0].strip()
    rows = [dict(zip(("date", "user", "text"), m.groups())) for m in map(LINE.match, text.splitlines()) if m]
    tid = f"oolong-{ds}-{ln}-w{wid}"
    (out / "tables" / f"{tid}.json").write_text(json.dumps(rows, ensure_ascii=False))
    man.append({"table": tid, "dataset": ds, "context_len": int(ln), "window": int(wid), "rows": len(rows)})
    taken = {k: 0 for k in per_regime}
    pri = {"NUMERIC_ONE_CLASS": 0, "RELATIVE_FREQ": 1, "MOST_FREQ": 2, "SECOND_MOST_FREQ": 3, "REPRESENTED_N_TIMES": 4, "LEAST_FREQ": 5}
    w = w.assign(prio=w.task.str.split(".").str[-1].map(pri).fillna(9)).sort_values(["prio", "id"])
    seen = set()
    for r in w.itertuples():
        if (regime(r), r.prio) in seen and r.prio < 9 and sum(1 for x in seen if x[0] == regime(r)) < 3: continue
        rg = regime(r)
        if taken[rg] >= per_regime[rg]: continue
        p = rewrite(r.question, r.answer_type)
        try: gold = ast.literal_eval(r.answer)[0] if isinstance(r.answer, str) else list(r.answer)[0]
        except Exception: continue
        if p is None or not isinstance(gold, (int, str)): continue
        taken[rg] += 1; seen.add((rg, r.prio))
        qs.append({"id": f"{tid}:{r.id}", "table": tid, "op": f"{rg}:{r.task.split('.')[-1]}", "prompt": header + "\n\n" + p,
                   "gold": gold, "rows": len(rows), "touched": len(rows), "matched": None, "preds": None, "sel": rg,
                   "answerType": "integer" if isinstance(gold, int) else "string", "width": "oolong", "family": ds,
                   "csv_tokens": None, "regime": rg, "oolong_id": int(r.id), "oolong_task_group": r.task_group})

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["oolong"]); ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--windows", nargs="+", required=True); ap.add_argument("--semantic", type=int, default=3)
    ap.add_argument("--hybrid", type=int, default=3); ap.add_argument("--structured", type=int, default=2)
    ap.add_argument("--per-cell", type=int, default=1, help="first N windows by context_window_id per dataset:length cell")
    ap.add_argument("--pattern", default="*.parquet", help="parquet glob inside SRC_DIR, e.g. 'test-*.parquet'"); a = ap.parse_args()
    oolong(a.src, Path(a.out), a.windows, {"semantic": a.semantic, "hybrid": a.hybrid, "structured": a.structured}, a.per_cell, a.pattern)
