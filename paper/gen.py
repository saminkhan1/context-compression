"""Decoupled table generator for the price-list study (C1).

Factors varied independently:
  rows N, width (narrow 6 cols / wide 10 cols), schema family (employees / orders / events),
  rows touched (whole table or a contiguous id range of N/4), selectivity (~5% / ~17% / ~40%),
  operator (lookup, count, count2, sum, max, top3, argmax-group), predicate count (1 / 2).
Gold answers are computed by code. Ties are avoided by construction (re-draw).

Build:  .venv/bin/python gen.py build OUT_DIR --split dev|test --sizes 50 100 ... --widths narrow wide --tables 6
        -> OUT_DIR/tables/<tid>.json (records), OUT_DIR/questions.json, OUT_DIR/manifest.json (exact Inkling token counts)
Source for harness2: gen:OUT_DIR. Reading prompts use the frozen TOON-benchmark inline prompt and primers
(bench/harness.py legacy.inline_prompt + formats.json of small-9001), so wording matches the frozen study.
"""
from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import io
import json
import random
import sys
from pathlib import Path

P = Path(__file__).resolve().parent
SPLIT_BASE = {"dev": 1_000_000, "test": 2_000_000}

FIRST = ["James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael", "Linda", "David", "Elizabeth", "William",
         "Barbara", "Richard", "Susan", "Joseph", "Jessica", "Thomas", "Sarah", "Carlos", "Karen", "Daniel", "Lisa", "Wei",
         "Nancy", "Ahmed", "Sandra", "Mark", "Ashley", "Kenji", "Emily", "Paul", "Donna", "Ivan", "Michelle", "Omar", "Carol"]
LAST = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez", "Lopez",
        "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson", "White", "Harris",
        "Clark", "Lewis", "Robinson", "Walker", "Young", "Allen", "King", "Wright", "Scott", "Nguyen", "Hill", "Flores", "Green"]

# Each family names the same abstract roles, so operators are comparable across families.
FAMILIES = {
    "employees": dict(entity="employee", entities="employees", id="id", key="name",
                      cat6=("dept", ["Sales", "Engineering", "Marketing", "Finance", "Support", "Legal"]),
                      cat20=("city", [f"City{i:02d}" for i in range(20)]),
                      num=("salary", (30000, 200000)), flag="active",
                      wide=[("level", "int7"), ("rating", "float"), ("hired", "date"), ("team", "cat30")]),
    "orders": dict(entity="order", entities="orders", id="order_id", key="customer",
                   cat6=("region", ["North", "South", "East", "West", "Central", "Online"]),
                   cat20=("product", [f"SKU-{i:03d}" for i in range(100, 120)]),
                   num=("amount", (5, 5000)), flag="paid",
                   wide=[("quantity", "int7"), ("discount", "float"), ("ordered", "date"), ("warehouse", "cat30")]),
    "events": dict(entity="event", entities="events", id="event_id", key="user",
                   cat6=("service", ["auth", "billing", "search", "upload", "email", "api"]),
                   cat20=("host", [f"node-{i:02d}" for i in range(20)]),
                   num=("latency_ms", (1, 9000)), flag="ok",
                   wide=[("retries", "int7"), ("cpu", "float"), ("day", "date"), ("region", "cat30")]),
}
FLAG_P = 0.4


def seed_of(split: str, *parts) -> int:
    h = hashlib.sha256(json.dumps([split, *parts]).encode()).hexdigest()
    return SPLIT_BASE[split] + int(h[:8], 16) % 900_000


def make_table(n: int, width: str, family: str, rnd: random.Random) -> tuple[list[dict], dict]:
    F = FAMILIES[family]
    cols = [F["id"], F["key"], F["cat6"][0], F["cat20"][0], F["num"][0], F["flag"]]
    rows = []
    lo, hi = F["num"][1]
    for i in range(n):
        r = {F["id"]: i + 1, F["key"]: f"{rnd.choice(FIRST)} {rnd.choice(LAST)}",
             F["cat6"][0]: rnd.choice(F["cat6"][1]), F["cat20"][0]: rnd.choice(F["cat20"][1]),
             F["num"][0]: rnd.randint(lo, hi), F["flag"]: rnd.random() < FLAG_P}
        if width == "wide":
            for name, kind in F["wide"]:
                r[name] = {"int7": lambda: rnd.randint(1, 7), "float": lambda: round(rnd.uniform(0, 1), 2),
                           "date": lambda: f"2025-{rnd.randint(1, 12):02d}-{rnd.randint(1, 28):02d}",
                           "cat30": lambda: f"T{rnd.randint(1, 30):02d}"}[kind]()
        rows.append(r)
    return rows, F


def questions_for(rows: list[dict], F: dict, rnd: random.Random, tid: str) -> list[dict]:
    """Ten questions per table: one keyed lookup and nine scans that vary operator, selectivity and rows touched."""
    n = len(rows)
    idc, keyc, c6, c20, num, flag = F["id"], F["key"], F["cat6"][0], F["cat20"][0], F["num"][0], F["flag"]
    E, Es = F["entity"], F["entities"]
    out = []

    def add(op, text, gold, touched, matched, preds, sel, answer_type, ids=None):
        # match_ids / range are for trace alignment only; harness2 never shows them to the model
        out.append({"id": f"{tid}:{op}", "table": tid, "op": op, "prompt": text, "gold": gold, "rows": n,
                    "touched": touched, "matched": matched, "preds": preds, "sel": sel, "answerType": answer_type,
                    "match_ids": ids})

    # 1 keyed lookup (touched = 1)
    r = rows[rnd.randrange(n)]
    add("lookup", f"What is the {num} of the {E} with {idc} {r[idc]}?", r[num], 1, 1, 0, "key", "integer", [r[idc]])
    # range for rows-touched decoupling: contiguous quarter of the id space
    q = max(1, n // 4)
    a0 = rnd.randrange(0, n - q + 1)
    rng = rows[a0:a0 + q]
    v6 = rnd.choice(F["cat6"][1])
    v20 = rnd.choice(F["cat20"][1])
    m = lambda rs, f: [x for x in rs if f(x)]
    # 2 count, low selectivity (~5%), whole table
    s = m(rows, lambda x: x[c20] == v20)
    add("count", f"How many {Es} have {c20} equal to {v20}?", len(s), n, len(s), 1, "low", "integer", [x[idc] for x in s])
    # 3 count, high selectivity (~40%), whole table
    s = m(rows, lambda x: x[flag])
    add("count-hi", f"How many {Es} have {flag} equal to true?", len(s), n, len(s), 1, "high", "integer", [x[idc] for x in s])
    # 4 count, mid selectivity (~17%), range (touched N/4)
    s = m(rng, lambda x: x[c6] == v6)
    add("count-range", f"Among {Es} with {idc} from {rng[0][idc]} to {rng[-1][idc]} inclusive, how many have {c6} equal to {v6}?",
        len(s), q, len(s), 1, "mid", "integer", [x[idc] for x in s])
    # 5 two-predicate count, whole table
    s = m(rows, lambda x: x[c6] == v6 and x[flag])
    add("count2", f"How many {Es} have {c6} equal to {v6} and {flag} equal to true?", len(s), n, len(s), 2, "mid", "integer", [x[idc] for x in s])
    # 6 sum over low-selectivity predicate, whole table
    s = m(rows, lambda x: x[c20] == v20)
    add("sum", f"What is the total {num} of all {Es} with {c20} equal to {v20}?", sum(x[num] for x in s), n, len(s), 1, "low", "integer", [x[idc] for x in s])
    # 7 sum over range
    s = m(rng, lambda x: x[c6] == v6)
    add("sum-range", f"Among {Es} with {idc} from {rng[0][idc]} to {rng[-1][idc]} inclusive, what is the total {num} of those with {c6} equal to {v6}?",
        sum(x[num] for x in s), q, len(s), 1, "mid", "integer", [x[idc] for x in s])
    # 8 max over mid selectivity (unique max enforced by re-draw of the value set)
    s = m(rows, lambda x: x[c6] == v6)
    add("max", f"What is the highest {num} among {Es} with {c6} equal to {v6}?", max((x[num] for x in s), default=0), n, len(s), 1, "mid", "integer", [x[idc] for x in s])
    # 9 top-3 ids by num among low-selectivity matches (ties broken away by construction below)
    s = sorted(m(rows, lambda x: x[c20] == v20), key=lambda x: -x[num])
    add("top3", f"Which 3 {Es} with {c20} equal to {v20} have the highest {num}? Give their {idc} values in descending order of {num}, comma-separated.",
        [x[idc] for x in s[:3]], n, len(s), 1, "low", "array", [x[idc] for x in s])
    # 10 group argmax over the 6-level category, whole table
    counts = {v: 0 for v in F["cat6"][1]}
    for x in rows:
        counts[x[c6]] += 1
    best = max(counts.values())
    add("argmax", f"Which {c6} value has the most {Es}?", [k for k, v in counts.items() if v == best][0], n, n, 0, "all", "string")
    return out, (v6, v20, counts, best)


def valid(qs: list[dict], rows: list[dict], F: dict, extra) -> bool:
    v6, v20, counts, best = extra
    num, c20, c6 = F["num"][0], F["cat20"][0], F["cat6"][0]
    if sum(1 for v in counts.values() if v == best) > 1:
        return False                                        # argmax tie
    s = sorted((x[num] for x in rows if x[c20] == v20), reverse=True)
    if len(s) < 4 or len(set(s[:4])) < 4:
        return False                                        # top-3 needs >= 4 distinct leading values
    mx = [x[num] for x in rows if x[c6] == v6]
    if not mx or mx.count(max(mx)) > 1:
        return False                                        # unique max
    if any(q["op"] == "count-range" and q["gold"] == 0 for q in qs):
        return False
    return True


def tokenizer():
    from tokenizers import Tokenizer
    f = glob.glob(str(Path.home() / ".cache/huggingface/hub/models--thinkingmachines--Inkling-2-Mini/snapshots/*/tokenizer.json"))
    return Tokenizer.from_file(f[0]) if f else None


def to_csv(rows: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows([{k: (str(v).lower() if isinstance(v, bool) else v) for k, v in r.items()} for r in rows])
    return buf.getvalue()


def to_json_compact(rows: list[dict]) -> str:
    return json.dumps(rows, separators=(",", ":"))


def build(out: Path, split: str, sizes: list[int], widths: list[str], tables: int) -> None:
    (out / "tables").mkdir(parents=True, exist_ok=True)
    tok = tokenizer()
    fams = list(FAMILIES)
    allq, manifest = [], []
    for n in sizes:
        for width in widths:
            for k in range(tables):
                family = fams[k % len(fams)]
                tid = f"{split}-n{n}-{width}-{k}"
                rnd = random.Random(seed_of(split, n, width, k))
                for _attempt in range(200):
                    rows, F = make_table(n, width, family, rnd)
                    qs, extra = questions_for(rows, F, rnd, tid)
                    if valid(qs, rows, F, extra):
                        break
                else:
                    raise SystemExit(f"could not build a tie-free table for {tid}")
                (out / "tables" / f"{tid}.json").write_text(json.dumps(rows, separators=(",", ":")))
                csv_text = to_csv(rows)
                m = {"table": tid, "rows": n, "width": width, "family": family, "seed": seed_of(split, n, width, k),
                     "csv_tokens": len(tok.encode(csv_text).ids) if tok else None,
                     "json_tokens": len(tok.encode(to_json_compact(rows)).ids) if tok else None}
                manifest.append(m)
                for q in qs:
                    q.update(width=width, family=family, csv_tokens=m["csv_tokens"])
                allq += qs
    (out / "questions.json").write_text(json.dumps(allq, indent=0))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(f"built {len(manifest)} tables, {len(allq)} questions in {out}")


# ---------------------------------------------------------------- harness2 source + grading
class Source:
    file = "data.json"

    def __init__(self, gen_dir: str):
        sys.path.insert(0, str(P.parent / "bench"))
        import harness as H
        self.H = H
        self.dir = Path(gen_dir)
        self.name = f"gen-{self.dir.name}"
        self.qs = {q["id"]: q for q in json.loads((self.dir / "questions.json").read_text())}
        self.formats = json.loads((P / "data" / "sets" / "small-9001" / "formats.json").read_text())
        self._rows = {}

    def rows(self, tid):
        if tid not in self._rows:
            self._rows[tid] = json.loads((self.dir / "tables" / f"{tid}.json").read_text())
        return self._rows[tid]

    def meta(self, q):
        keep = ("table", "op", "rows", "touched", "matched", "preds", "sel", "width", "family", "csv_tokens", "answerType")
        return {"dataset": q["table"], "type": q["op"], "expected": q["gold"], **{k: q[k] for k in keep}}

    def read_prompt(self, q, fmt):
        rows = self.rows(q["table"])
        if fmt == "csv":
            text = to_csv(rows)
        elif fmt == "json-compact":
            text = to_json_compact(rows)
        elif fmt == "toon":
            text = toon_encode(rows, q["table"], self.dir)
        else:
            return None
        f = self.formats[fmt]
        return self.H.legacy.inline_prompt(f["primer"], fmt, f["fence"], text, q["prompt"])

    def stage(self, q, tmp):
        Path(tmp, self.file).write_text(self.H.file_text(self.rows(q["table"])))

    def agent_prompt(self, q, preview: bool):
        rows = self.rows(q["table"])
        return self.H.agent_prompt(self.H.preview(rows) if preview else None, q["prompt"])


def toon_encode(rows, tid, gen_dir: Path) -> str:
    """Official TOON encoder (toon@22caca3) via node; cached per table."""
    cache = gen_dir / "toon" / f"{tid}.toon"
    if not cache.exists():
        import subprocess
        cache.parent.mkdir(exist_ok=True)
        js = ("const {encode}=await import(process.argv[1]);"
              "let s='';for await (const c of process.stdin) s+=c;process.stdout.write(encode(JSON.parse(s)))")
        lib = P / "data" / "toon-repo" / "packages" / "toon" / "src" / "index.ts"
        r = subprocess.run(["node", "--input-type=module", "-e", js, str(lib)], input=json.dumps(rows),
                           capture_output=True, text=True, check=True)
        cache.write_text(r.stdout)
    return cache.read_text()


def _num(s):
    s = str(s).strip().replace(",", "").replace("$", "")
    try:
        return float(s)
    except ValueError:
        return None


def grade(rec: dict) -> bool:
    """Exact grading. Numbers: equal after removing thousands separators. Strings: case-insensitive.
    Arrays: same elements in the same order (the question asks for descending order)."""
    a, g = rec.get("actual"), rec["expected"]
    if a is None:
        return False
    a = str(a).strip().strip("`").strip()
    a = a.splitlines()[-1].strip() if a else a
    if isinstance(g, list):
        parts = [p.strip() for p in a.replace(";", ",").split(",") if p.strip()]
        return [_num(p) for p in parts] == [float(x) for x in g]
    if isinstance(g, (int, float)) and not isinstance(g, bool):
        v = _num(a)
        return v is not None and abs(v - g) < 1e-6
    return a.lower().rstrip(".") == str(g).lower()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "needle", "majority"]); ap.add_argument("out")
    ap.add_argument("--split", default="dev"); ap.add_argument("--sizes", type=int, nargs="+", default=[50, 100, 200, 400, 800, 1600, 2400, 3200])
    ap.add_argument("--widths", nargs="+", default=["narrow", "wide"]); ap.add_argument("--tables", type=int, default=6)
    ap.add_argument("--k", type=int, default=5); ap.add_argument("--base-k", type=int, default=None)
    ap.add_argument("--invocab", action="store_true")
    a = ap.parse_args()
    if a.cmd == "majority":
        build_majority(Path(a.out), a.split, a.sizes, a.tables, [0.10, 0.35, 0.47, 0.53, 0.65, 0.90]); return
    if a.cmd == "needle":
        build_needle(Path(a.out), a.split, a.sizes, a.tables, a.k, a.base_k, a.invocab)
    else:
        build(Path(a.out), a.split, a.sizes, a.widths, a.tables)



# ---------------------------------------------------------------- needle variant (mechanism test: parallel filter vs serial scan)
def build_needle(out: Path, split: str, sizes: list[int], tables: int, k: int = 5, base_k: int | None = None,
                 invocab: bool = False) -> None:
    """Narrow tables with exactly k planted rows whose cat20 value is a unique marker (e.g. City99) at random positions.
    Questions aggregate over only those k rows, so the matched count M = k is fixed while N (rows to filter) grows.
    Flat reasoning in N => filtering happens in parallel (attention); linear => the model scans rows serially.
    invocab=True: the marker is an ordinary vocabulary value (e.g. City07, chosen per table) removed from every other
    row, so the target is rare but does not pop out (feature-vs-conjunction control). Ids get an "-iv" suffix."""
    (out / "tables").mkdir(parents=True, exist_ok=True)
    tok = tokenizer()
    fams = list(FAMILIES)
    allq, manifest = [], []
    marker = {"employees": "City99", "orders": "SKU-199", "events": "node-99"}
    for n in sizes:
        for t in range(tables):
            family = fams[t % len(fams)]
            tid = f"{split}-needle-n{n}-{t}" + ("" if k == 5 and base_k is None and not invocab else f"-k{k}") + ("-iv" if invocab else "")  # k=5 ids unchanged (P6)
            rnd = random.Random(seed_of(split, "needle", n, t, k if base_k is None else base_k))  # base_k: same base tables across a k sweep
            rows, F = make_table(n, "narrow", family, rnd)
            idc, c20, num, flag = F["id"], F["cat20"][0], F["num"][0], F["flag"]
            pos = sorted(rnd.sample(range(n), k))
            vals = rnd.sample(range(F["num"][1][0], F["num"][1][1]), k)       # distinct values: unique max
            mk = marker[family]
            if invocab:  # draws happen after the original ones, so non-invocab tables are byte-identical
                vocab = F["cat20"][1]
                mk = rnd.choice(vocab)
                others = [v for v in vocab if v != mk]
                for r in rows:
                    if r[c20] == mk: r[c20] = rnd.choice(others)
            for p, v in zip(pos, vals):
                rows[p][c20] = mk
                rows[p][num] = v
            hits = [rows[p] for p in pos]
            E, Es = F["entity"], F["entities"]
            if k <= 1:  # existence probe (present/absent x N, target position): stop-early vs exhaustive scan
                qs = [("needle-exists", f"Is there any {E} with {c20} equal to {mk}? Answer yes or no.", "yes" if k else "no", "string"),
                      ("needle-count", f"How many {Es} have {c20} equal to {mk}?", k, "integer")]
            else:
                qs = None
            qs = qs or [
                ("needle-count", f"How many {Es} have {c20} equal to {mk}?", k, "integer"),
                ("needle-sum", f"What is the total {num} of all {Es} with {c20} equal to {mk}?", sum(x[num] for x in hits), "integer"),
                ("needle-max", f"What is the highest {num} among {Es} with {c20} equal to {mk}?", max(x[num] for x in hits), "integer"),
                ("needle-ids", f"Which {Es} have {c20} equal to {mk}? Give their {idc} values in ascending order, comma-separated.",
                 [x[idc] for x in hits], "array"),
            ]
            (out / "tables" / f"{tid}.json").write_text(json.dumps(rows, separators=(",", ":")))
            ct = len(tok.encode(to_csv(rows)).ids) if tok else None
            manifest.append({"table": tid, "rows": n, "width": "narrow", "family": family, "k": k, "positions": pos, "csv_tokens": ct,
                             **({"marker": mk, "invocab": True} if invocab else {})})
            for op, text, gold, at in qs:
                allq.append({"id": f"{tid}:{op}", "table": tid, "op": op, "prompt": text, "gold": gold, "rows": n, "touched": n,
                             "matched": k, "preds": 1, "sel": "needle", "answerType": at, "match_ids": [x[idc] for x in hits],
                             "width": "narrow", "family": family, "csv_tokens": ct})
    (out / "questions.json").write_text(json.dumps(allq, indent=0))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(f"built {len(manifest)} needle tables, {len(allq)} questions in {out}")


def build_majority(out: Path, split: str, sizes: list[int], tables: int, fracs: list[float]) -> None:
    """Property-testing probe: the same base table per (n, t), with exactly round(q*n) rows having flag=true.
    "Do more than half ...?" has a 1-bit answer whose difficulty is set by the margin |q - 1/2|: a sampler needs
    O(1/margin^2) rows, independent of n; exact counting needs all n. The count question on the same table is the control."""
    (out / "tables").mkdir(parents=True, exist_ok=True)
    tok = tokenizer()
    fams = list(FAMILIES)
    allq, manifest = [], []
    for n in sizes:
        for t in range(tables):
            family = fams[t % len(fams)]
            for q in fracs:
                rnd = random.Random(seed_of(split, "maj", n, t))           # same base table for every q
                rows, F = make_table(n, "narrow", family, rnd)
                flag, Es = F["flag"], F["entities"]
                m = round(q * n)
                on = set(random.Random(seed_of(split, "maj-pos", n, t, m)).sample(range(n), m))
                for i, r in enumerate(rows):
                    r[flag] = i in on
                tid = f"{split}-maj-n{n}-q{round(q * 100):02d}-{t}"
                (out / "tables" / f"{tid}.json").write_text(json.dumps(rows, separators=(",", ":")))
                ct = len(tok.encode(to_csv(rows)).ids) if tok else None
                manifest.append({"table": tid, "rows": n, "family": family, "q": q, "m": m, "csv_tokens": ct})
                for op, text, gold, at in [
                    ("majority", f"Do more than half of the {Es} have {flag} equal to true? Answer yes or no.", "yes" if 2 * m > n else "no", "string"),
                    ("maj-count", f"How many {Es} have {flag} equal to true?", m, "integer")]:
                    allq.append({"id": f"{tid}:{op}", "table": tid, "op": op, "prompt": text, "gold": gold, "rows": n, "touched": n,
                                 "matched": m, "preds": 1, "sel": f"q{q}", "answerType": at, "width": "narrow", "family": family,
                                 "csv_tokens": ct, "margin": round(abs(q - 0.5), 3)})
    (out / "questions.json").write_text(json.dumps(allq, indent=0))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(f"built {len(manifest)} majority tables, {len(allq)} questions in {out}")


if __name__ == "__main__":
    main()
