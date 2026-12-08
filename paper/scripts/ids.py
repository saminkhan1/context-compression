"""Write a harness IDS.json by filtering a gen-style questions.json (PREREGISTRATION_v3 study selections).

Usage: .venv/bin/python scripts/ids.py SET_DIR OUT.json [--rows N ..] [--widths W ..] [--ops OP ..] [--regimes R ..]
                                       [--not-width-rows W:N ..] [--first-windows K] [--limit N]
  --not-width-rows wide:1600   drop (width, rows) combinations, e.g. wide tables at N=1600 (Study C)
  --first-windows K            OOLONG only: keep the first K windows of each (dataset, length) cell, in manifest order
                               (the Study E noise subsample: K=2 of 8 = 25%)
  --limit N                    keep the first N ids (dry runs only)
"""
import argparse
import json
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("set_dir"); ap.add_argument("out")
    ap.add_argument("--rows", type=int, nargs="*"); ap.add_argument("--widths", nargs="*"); ap.add_argument("--ops", nargs="*")
    ap.add_argument("--regimes", nargs="*"); ap.add_argument("--not-width-rows", nargs="*", default=[])
    ap.add_argument("--first-windows", type=int); ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    d = Path(a.set_dir)
    qs = json.loads((d / "questions.json").read_text())
    drop = {(s.split(":")[0], int(s.split(":")[1])) for s in a.not_width_rows}
    keep_tables = None
    if a.first_windows is not None:
        seen, keep_tables = {}, set()
        for m in json.loads((d / "manifest.json").read_text()):
            cell = (m["dataset"], m["context_len"])
            if seen.get(cell, 0) < a.first_windows:
                keep_tables.add(m["table"]); seen[cell] = seen.get(cell, 0) + 1
    ids = [q["id"] for q in qs
           if (a.rows is None or q["rows"] in a.rows)
           and (a.widths is None or q.get("width") in a.widths)
           and (a.ops is None or q["op"] in a.ops)
           and (a.regimes is None or q.get("regime") in a.regimes)
           and (q.get("width"), q["rows"]) not in drop
           and (keep_tables is None or q["table"] in keep_tables)]
    if a.limit is not None:
        ids = ids[: a.limit]
    Path(a.out).write_text(json.dumps(ids))
    print(f"{len(ids)} ids -> {a.out}")


if __name__ == "__main__":
    main()
