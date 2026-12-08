"""Merge paired gen-style sets into one source directory, interleaved by base table (PREREGISTRATION_v3 §2 session rule).

Study A: the pop-out and in-vocab needle builds share base tables (same seed; the in-vocab draws come after).
Merging them, with questions ordered pop-out t, in-vocab t, pop-out t+1, ..., means that one harness call with 2
workers runs each pair side by side in the same session.

Usage: .venv/bin/python scripts/merge_sets.py OUT_DIR SET_A SET_B
"""
import json
import shutil
import sys
from pathlib import Path


def main(out: Path, a: Path, b: Path) -> None:
    (out / "tables").mkdir(parents=True, exist_ok=True)
    qa, qb = (json.loads((d / "questions.json").read_text()) for d in (a, b))
    ma, mb = (json.loads((d / "manifest.json").read_text()) for d in (a, b))
    if len(ma) != len(mb):
        sys.exit("paired sets differ in table count")
    for d in (a, b):
        for f in (d / "tables").iterdir():
            dst = out / "tables" / f.name
            if dst.exists():
                sys.exit(f"duplicate table id {f.name}")
            shutil.copyfile(f, dst)
    by_a, by_b = {}, {}
    for q in qa:
        by_a.setdefault(q["table"], []).append(q)
    for q in qb:
        by_b.setdefault(q["table"], []).append(q)
    qs, man = [], []
    for ta, tb in zip(ma, mb):
        qs += by_a.get(ta["table"], []) + by_b.get(tb["table"], [])
        man += [ta, tb]
    (out / "questions.json").write_text(json.dumps(qs, indent=0))
    (out / "manifest.json").write_text(json.dumps(man, indent=1))
    print(f"merged {len(man)} tables, {len(qs)} questions into {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
