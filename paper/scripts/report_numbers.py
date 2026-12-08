"""Recompute every number printed in paper/REPORT.md from the raw run files (stdlib only, no model calls).

Usage (from anywhere):  python3 paper/scripts/report_numbers.py

Conventions (same as analysis_v3.py):
  R      reasoning tokens of a record's own calls (sub-calls excluded)
  R/N    R divided by table rows; a "sweep" is R/N > threshold (2.5 unless stated)
  total  input + output tokens over all calls, sub-calls included, uncached
Medians are over questions; one run per question. Section labels match FINDINGS.md (F1-F10) and REPORT.md.
"""
from __future__ import annotations

import itertools
import json
import math
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

PAPER = Path(__file__).resolve().parent.parent
RUNS = PAPER / "runs"


# ---------------------------------------------------------------- helpers
def load(rel: str) -> list[dict]:
    with open(RUNS / rel) as fh:
        return [json.loads(line) for line in fh if line.strip()]


def reas(r: dict) -> int:
    return sum(c.get("reasoning", 0) or 0 for c in r["calls"] if not c.get("sub"))


def tot(r: dict) -> int:
    return sum((c.get("input", 0) or 0) + (c.get("output", 0) or 0) for c in r["calls"])


def outp(r: dict) -> int:
    return sum(c.get("output", 0) or 0 for c in r["calls"])


def inp(r: dict) -> int:
    return sum(c.get("input", 0) or 0 for c in r["calls"])


def rn(r: dict) -> float:
    return reas(r) / r["rows"]


def med(x):
    return statistics.median(x) if x else float("nan")


def gmean(x):
    return math.exp(sum(math.log(v) for v in x) / len(x))


def truthy(v) -> bool:
    return v in (True, "True", "true")


def signflip(d: list[float]) -> float:
    """Exact one-sided sign-flip p-value for mean(d) > 0 (all 2^n sign patterns)."""
    obs = sum(d)
    hits = total = 0
    for s in itertools.product((1, -1), repeat=len(d)):
        total += 1
        hits += sum(a * b for a, b in zip(s, d)) >= obs - 1e-12
    return hits / total


def frac(k, n) -> str:
    return f"{k}/{n}"


def head(title: str) -> None:
    print(f"\n## {title}")


# ---------------------------------------------------------------- F3b salience (paired in-vocab vs pop-out)
def f3b():
    head("F3b: salience switches the verification sweep (48 pairs, 18 tables)")
    pop = {r["id"]: r for f in ("p6/read-csv", "p6b/k0/read-csv", "p6b/k1/read-csv") for r in load(f + ".graded.jsonl")}
    iv = {r["id"]: r for k in ("k0", "k1", "k5") for r in load(f"p6iv/{k}/read-csv.graded.jsonl")}

    def popid(i):
        t, op = i.split(":")
        return t.replace("-iv", "").replace("-k5", "") + ":" + op

    pairs = [(iv[i], pop[popid(i)]) for i in iv]
    assert len(pairs) == 48
    print("threshold | in-vocab sweeps | pop-out sweeps | absent: iv / pop | discordant iv-only/pop-only | "
          "tables +/0/- | table-level sign-flip p (all 18) | p (6 absent tables)")
    for th in (1.0, 1.5, 2.0, 2.5, 3.0, 3.5):
        sw = lambda r: rn(r) > th  # noqa: E731
        a = sum(sw(x) for x, _ in pairs)
        b = sum(sw(y) for _, y in pairs)
        d1 = sum(sw(x) and not sw(y) for x, y in pairs)
        d2 = sum(sw(y) and not sw(x) for x, y in pairs)
        k0 = [(x, y) for x, y in pairs if x["matched"] == 0]
        tabs = defaultdict(list)
        for x, y in pairs:
            tabs[x["table"]].append(sw(x) - sw(y))
        dm = [sum(v) / len(v) for v in tabs.values()]
        dm0 = [sum(v) / len(v) for t, v in tabs.items() if "-k0" in t]
        print(f"R/N>{th} | {frac(a, 48)} | {frac(b, 48)} | {frac(sum(sw(x) for x, _ in k0), 12)} / "
              f"{frac(sum(sw(y) for _, y in k0), 12)} | {d1}/{d2} | "
              f"{sum(d > 0 for d in dm)}/{sum(d == 0 for d in dm)}/{sum(d < 0 for d in dm)} | "
              f"{signflip(dm):.5f} | {signflip(dm0):.4f}")
    n = 19
    mc = sum(math.comb(n, j) for j in range(18, n + 1)) / 2 ** n
    print(f"per-question exact McNemar at 2.5 (18/1, not used: questions share tables): one-sided p = {mc:.2g}")

    # threshold-free: per-table mean log cost ratio
    tabs = defaultdict(list)
    for x, y in pairs:
        tabs[x["table"]].append(math.log(reas(x) / reas(y)))
    dm = [sum(v) / len(v) for v in tabs.values()]
    dm0 = [sum(v) / len(v) for t, v in tabs.items() if "-k0" in t]
    print(f"THRESHOLD-FREE table-level test (per-table mean log R ratio, in-vocab/pop-out): "
          f"{sum(d > 0 for d in dm)}/{len(dm)} tables positive, one-sided sign-flip p = {signflip(dm):.2g}; "
          f"absent tables {sum(d > 0 for d in dm0)}/{len(dm0)}, p = {signflip(dm0):.4f}")

    sw = lambda r: rn(r) > 2.5  # noqa: E731
    for k in (0, 1, 5):
        tabs = defaultdict(list)
        for x, y in pairs:
            if x["matched"] == k:
                tabs[x["table"]].append(sw(x) - sw(y))
        dm = [sum(v) / len(v) for v in tabs.values()]
        rat = [reas(x) / reas(y) for x, y in pairs if x["matched"] == k]
        print(f"k={k}: per-k table-level p = {signflip(dm):.4f}; paired cost ratio iv/pop n={len(rat)} "
              f"median {med(rat):.2f}, geomean {gmean(rat):.2f}, range {min(rat):.2f}-{max(rat):.1f}")
    k0pop = [reas(y) for x, y in pairs if x["matched"] == 0]
    print(f"absent targets, pop-out reasoning on the paired items: {min(k0pop)}-{max(k0pop)} tokens")
    print("absent-target R/N by item (in-vocab, pop-out):")
    for x, y in pairs:
        if x["matched"] == 0:
            print(f"   {x['id']}: {rn(x):.2f}, {rn(y):.2f}")
    print(f"accuracy with reasoning: in-vocab {frac(sum(x['isCorrect'] for x, _ in pairs), 48)}, "
          f"pop-out {frac(sum(y['isCorrect'] for _, y in pairs), 48)}")
    print(f"session check (harness fingerprints): in-vocab {sorted({x['harness'] for x, _ in pairs})}, "
          f"pop-out {sorted({y['harness'] for _, y in pairs})}")
    return pop, iv


# ---------------------------------------------------------------- F3a pop-out sweep rates
def f3a(pop):
    head("F3a: pop-out sweep rates and the bimodal per-row cost (p6 + p6b)")
    allpop = list(pop.values())
    cells = [
        ("exists", lambda r: "exists" in r["op"]),
        ("count k=0", lambda r: r["op"] == "needle-count" and r["matched"] == 0),
        ("count k=1", lambda r: r["op"] == "needle-count" and r["matched"] == 1),
        ("count k=1 N=200", lambda r: r["op"] == "needle-count" and r["matched"] == 1 and r["rows"] == 200),
        ("count k=1 N=800", lambda r: r["op"] == "needle-count" and r["matched"] == 1 and r["rows"] == 800),
        ("count k=5 N>=200", lambda r: r["op"] == "needle-count" and r["matched"] == 5 and r["rows"] >= 200),
        ("max k=5 N=800", lambda r: r["op"] == "needle-max" and r["rows"] == 800),
    ]
    for th in (1.0, 2.5, 3.5):
        parts = []
        for name, f in cells:
            s = [r for r in allpop if f(r)]
            parts.append(f"{name} {frac(sum(rn(r) > th for r in s), len(s))}")
        print(f"R/N>{th}: " + "; ".join(parts))
    v = sorted(rn(r) for r in allpop)
    lo = [x for x in v if x <= 2.5]
    hi = [x for x in v if x > 2.5]
    print(f"bimodal per-row cost: no-sweep {min(lo):.2f}-{max(lo):.2f} (n={len(lo)}) vs sweep "
          f"{min(hi):.2f}-{max(hi):.2f} (n={len(hi)})")
    k01 = [r for r in allpop if r["matched"] in (0, 1)]
    print(f"accuracy k in {{0,1}}: {frac(sum(r['isCorrect'] for r in k01), len(k01))}")
    k5 = [r for r in allpop if r["matched"] == 5]
    for th in (2.5, 1.0):
        ns = [r for r in k5 if rn(r) <= th]
        ss = [r for r in k5 if rn(r) > th]
        print(f"k=5 errors at R/N>{th}: no-sweep {frac(sum(not r['isCorrect'] for r in ns), len(ns))} wrong, "
              f"sweep {frac(sum(not r['isCorrect'] for r in ss), len(ss))} wrong")
    needle_runs = [r for r in allpop if r["op"].startswith("needle")]
    print(f"needle errors: {frac(sum(not r['isCorrect'] for r in needle_runs), len(needle_runs))}")
    a800 = [reas(r) for r in allpop if r["matched"] == 0 and r["rows"] == 800]
    print(f"absent pop-out targets at N=800: mean {sum(a800) / len(a800):.0f}, median {med(a800):.0f} tokens "
          f"(n={len(a800)})")


def gap_runs(pop, iv):
    head("Runs at N>=200 between the modes (2.0 < R/N <= 2.8), read arms")
    files = ["p6/read-csv", "p6b/k0/read-csv", "p6b/k1/read-csv", "p6iv/k0/read-csv", "p6iv/k1/read-csv",
             "p6iv/k5/read-csv", "p3/read-csv", "maj/read-csv", "realdev/read-csv"]
    found = []
    for f in files:
        for r in load(f + ".graded.jsonl"):
            if r["rows"] >= 200 and 2.0 < rn(r) <= 2.8:
                found.append((f.split("/")[0], round(rn(r), 2)))
    print(f"{len(found)} runs: {sorted(found)}  (count depends on pooling; REPORT says 'several')")


# ---------------------------------------------------------------- F2 / F5 probes
def probes():
    head("F2/F5: zero-reasoning, truncation and trace-surgery probes")

    def cells(f, keys, filt=lambda r: True):
        c = defaultdict(lambda: [0, 0, 0, 0])
        for r in load("probes/" + f):
            if not filt(r):
                continue
            k = tuple(r[x] for x in keys)
            c[k][0] += truthy(r["isCorrect"])
            c[k][1] += 1
            if r.get("finish") == "stop":
                c[k][2] += truthy(r["isCorrect"])
                c[k][3] += 1
        return c

    zn = cells("zero-needle.jsonl", ["op", "rows"])
    print("zero reasoning, pop-out needle N=50 k=5: ids {} count {} sum {}".format(
        *[frac(*zn[(op, 50)][:2]) for op in ("needle-ids", "needle-count", "needle-sum")]))
    print("zero reasoning ids at N=200/800/3200: " + ", ".join(frac(*zn[("needle-ids", n)][:2]) for n in (200, 800, 3200)))
    zp = cells("zero-p3.jsonl", ["op"])
    print(f"zero reasoning P3 N=400: lookup {frac(*zp[('lookup',)][:2])}; count {frac(*zp[('count',)][2:])} "
          f"(stop-finished only; {frac(*zp[('count',)][:2])} of all)")
    tr = cells("truncate.jsonl", ["op", "rows", "frac"])
    print("forced answer after 25% of trace, N=400: " + ", ".join(
        f"{op} {frac(*tr[(op, 400, 0.25)][:2])}" for op in ("lookup", "max", "count", "sum")))
    print("no trace (f=0), N=400: " + ", ".join(
        f"{op} {frac(*tr[(op, 400, 0.0)][:2])}" for op in ("lookup", "max", "count", "count2", "sum")))
    ctrl = [v for k, v in tr.items() if k[2] == 1.0]
    print(f"full-trace control (f=1): {frac(sum(v[0] for v in ctrl), sum(v[1] for v in ctrl))}")
    print(f"N=50 count with no trace: {frac(*tr[('count', 50, 0.0)][:2])}")

    corrupt = control = 0
    ncorrupt = ncontrol = 0
    props = Counter()
    for f in ("surgery.jsonl", "surgery2.jsonl"):
        for r in load("probes/" + f):
            if r["cond"] == "corrupt":
                corrupt += truthy(r["isCorrect"])
                ncorrupt += 1
                if not truthy(r["isCorrect"]):
                    props[(r["id"], r["delta"])] += 1
            else:
                control += truthy(r["isCorrect"])
                ncontrol += 1
    cuts = {r["id"] for r in load("probes/surgery.jsonl")}
    repro = [k for k, v in props.items() if v == 2]
    print(f"trace surgery (two runs on the same {len(cuts)} traces): corrupt {frac(corrupt, ncorrupt)}, "
          f"control {frac(control, ncontrol)}; propagations {sum(props.values())} "
          f"(all delta +1); traces propagating in both runs: {len(repro)} {sorted(k[0] for k in repro)}")

    for f in ("zero-needle.jsonl", "zero-needle-iv.jsonl"):
        rs = [r for r in load("probes/" + f) if r["op"] == "needle-ids" and int(r["rows"]) in (200, 800)]
        lead_ok = strict = 0
        for r in rs:
            exp = [int(x) for x in re.findall(r"\d+", str(r["expected"]))]
            m = re.match(r"\s*\[?\s*(\d+(?:\s*,\s*\d+)*)", str(r["actual"]))
            lead = [int(x) for x in re.findall(r"\d+", m.group(1))] if m else []
            lead_ok += lead == exp
            strict += truthy(r["isCorrect"])
        label = "in-vocab" if "iv" in f else "pop-out"
        print(f"zero-reasoning ids N=200/800, {label}: leading-list {frac(lead_ok, len(rs))}, strict {frac(strict, len(rs))}")


# ---------------------------------------------------------------- F6 majority
def majority():
    head("F6: majority")
    mj = [r for r in load("probes/zero-maj.jsonl") if r["op"] == "majority"]
    by = {m: [r for r in mj if float(r["margin"]) == m] for m in (0.03, 0.15, 0.4)}
    yes = lambda s: sum(str(r["actual"]).strip().lower().startswith("yes") for r in s)  # noqa: E731
    narrow = by[0.03] + by[0.15]
    print(f"zero reasoning: margin 0.40 {frac(sum(truthy(r['isCorrect']) for r in by[0.4]), len(by[0.4]))}; "
          f"margins 0.03+0.15 {frac(sum(truthy(r['isCorrect']) for r in narrow), len(narrow))}, "
          f"'yes' on {frac(yes(narrow), len(narrow))}")
    for n in (200, 800):
        s = [r for r in by[0.4] if r["expected"] == "no" and int(r["rows"]) == n]
        print(f"   gold 'no' (q=0.10) at N={n}: answered 'no' {frac(sum(truthy(r['isCorrect']) for r in s), len(s))}")
    rs = load("maj/read-csv.graded.jsonl")
    for op in ("majority", "maj-count"):
        m200 = med([reas(r) for r in rs if r["op"] == op and r["rows"] == 200])
        m800 = med([reas(r) for r in rs if r["op"] == op and r["rows"] == 800])
        acc = [r["isCorrect"] for r in rs if r["op"] == op]
        print(f"with reasoning, {op}: median R {m200:.0f} -> {m800:.0f} (x{m800 / m200:.2f}), accuracy {frac(sum(acc), len(acc))}")


# ---------------------------------------------------------------- F4 format and width
def fmt():
    head("F4: format (JSON-compact vs CSV, same 24 questions, N=400) and width")
    p3 = {r["id"]: r for r in load("p3/read-csv.graded.jsonl")}
    pairs = [(r, p3[r["id"]]) for r in load("format/read-json-compact.graded.jsonl")]
    print(f"accuracy: JSON {frac(sum(r['isCorrect'] for r, _ in pairs), len(pairs))}, "
          f"CSV {frac(sum(c['isCorrect'] for _, c in pairs), len(pairs))}")
    ratio = [inp(r) / inp(c) for r, c in pairs]
    print(f"input-token ratio JSON/CSV: median {med(ratio):.2f} (range {min(ratio):.2f}-{max(ratio):.2f})")
    scan = [(r, c) for r, c in pairs if r["op"] != "lookup"]
    d = [(reas(r) - reas(c)) / r["rows"] for r, c in scan]
    m = sum(d) / len(d)
    se = statistics.stdev(d) / math.sqrt(len(d))
    t17 = 2.110  # two-sided 95% t quantile, 17 df (n = 18)
    print(f"paired per-row reasoning difference JSON-CSV: {m:.2f} +/- {se:.2f} (SE, n={len(d)} scans); "
          f"95% t-interval {m - t17 * se:.1f} to {m + t17 * se:.1f}")
    tab = defaultdict(list)
    for (r, _), x in zip(scan, d):
        tab[r["table"]].append(x)
    dm = [sum(v) / len(v) for v in tab.values()]
    p2 = min(1.0, 2 * min(signflip(dm), signflip([-x for x in dm])))
    print(f"table-level ({len(dm)} tables) two-sided sign-flip p = {p2:.2f}")
    for n in (50, 400):
        for w in ("narrow", "wide"):
            s = [r for r in p3.values() if r["rows"] == n and r["width"] == w and r["op"] != "lookup"]
            v = [rn(r) for r in s]
            print(f"width N={n} {w}: median R/N {med(v):.2f} (mean {sum(v) / len(v):.2f}, n={len(v)}), "
                  f"CSV tokens/row {med([r['csv_tokens'] / n for r in s]):.1f}")


# ---------------------------------------------------------------- F1 / F10 lookups, TOON, REALDEV
def lookups_realdev():
    head("F1: lookups (P3 synthetic, TOON suite, DataBench)")
    p3 = load("p3/read-csv.graded.jsonl")
    lk = [reas(r) for r in p3 if r["op"] == "lookup"]
    m50 = med([reas(r) for r in p3 if r["op"] == "lookup" and r["rows"] == 50])
    m400 = med([reas(r) for r in p3 if r["op"] == "lookup" and r["rows"] == 400])
    print(f"P3 lookup reasoning range {min(lk)}-{max(lk)} tokens at N=50-400; medians {m50:.0f} -> {m400:.0f}; "
          f"log-log slope {math.log(m400 / m50) / math.log(8):.2f}")
    fr = []
    for reg in ("small-777", "large-777"):
        c = defaultdict(list)
        for r in load(f"u1/{reg}/read-toon.graded.jsonl"):
            c[(r["dataset"], r["type"])].append(reas(r))
        for (ds, ty), v in c.items():
            if ty == "field-retrieval" and med(v) > 0:
                fr.append((med(v), reg, ds))
        if reg == "small-777":
            print(f"TOON tabular (100 rows): aggregation median R {med(c[('tabular', 'aggregation')]):.0f}, "
                  f"filtering {med(c[('tabular', 'filtering')]):.0f} -> "
                  f"{med(c[('tabular', 'filtering')]) / 100:.2f}-{med(c[('tabular', 'aggregation')]) / 100:.2f} tok/row")
    fr.sort()
    print(f"TOON field retrieval medians {fr[0][0]:.0f} ({fr[0][1]} {fr[0][2]}) - {fr[-1][0]:.0f} ({fr[-1][1]} {fr[-1][2]}) "
          f"(event-logs large has R=0, excluded)")

    head("F10: price list transfer to DataBench real tables (dev, 43 questions)")
    rs = load("realdev/read-csv.graded.jsonl")
    print(f"accuracy {frac(sum(r['isCorrect'] for r in rs), len(rs))}")

    def p3med(op):
        return med([reas(r) for r in p3 if r["op"] == op and r["rows"] == 400])

    rho = {op: p3med(op) / 400 for op in ("count", "sum", "max")}
    lk400 = p3med("lookup")
    print(f"rho from P3 N=400: count {rho['count']:.2f}, sum {rho['sum']:.2f}, max {rho['max']:.2f} tok/row; lookup {lk400:.0f}")
    c = defaultdict(list)
    for r in rs:
        c[(r["op"], r["rows"])].append(r)
    w2 = w15 = 0
    for k in sorted(c):
        op, n = k
        R = med([reas(r) for r in c[k]])
        pred = lk400 if op == "lookup" else rho[op] * n
        f = max(R / pred, pred / R)
        w2 += f <= 2
        w15 += f <= 1.5
        print(f"   {op}@{n}: n={len(c[k])} median R {R:.0f}, predicted {pred:.0f}, ratio {R / pred:.3f}")
    print(f"within x2: {w2}/{len(c)}; within x1.5: {w15}/{len(c)}")
    look = {n: med([reas(r) for r in c[("lookup", n)]]) for n in (200, 800)}
    print(f"real lookups: {look[200]:.1f} @200, {look[800]:.0f} @800; slope {math.log(look[800] / look[200]) / math.log(4):.2f}")
    scans = [r for r in rs if r["op"] != "lookup"]
    print("real sweeps: " + ", ".join(f">{th} {frac(sum(rn(r) > th for r in scans), len(scans))}" for th in (1.0, 2.5, 3.5)))
    return p3, rs


# ---------------------------------------------------------------- price list
def price_list(p3, realdev, pop, iv):
    head("Price list: reasoning tokens per row by operation")
    print("op | R/N @400 (median) | slope 50->400 (tok/row) | DataBench R/N (N=200/800 pooled, median)")
    real = defaultdict(list)
    for r in realdev:
        real[r["op"]].append(rn(r))
    for op in sorted({r["op"] for r in p3}):
        r50 = med([reas(r) for r in p3 if r["op"] == op and r["rows"] == 50])
        r400 = med([reas(r) for r in p3 if r["op"] == op and r["rows"] == 400])
        rv = f"{med(real[op]):.2f}" if op in real else "-"
        print(f"{op:12s} | {r400 / 400:5.2f} | {(r400 - r50) / 350:5.2f} | {rv}")
    mx = [rn(r) for r in realdev if r["op"] == "max" and rn(r) > 2.5]
    print(f"DataBench max, sweeps only: median {med(mx):.1f}")
    needle = list(pop.values()) + list(iv.values())
    sweep_ops = defaultdict(list)
    for r in needle:
        if r["rows"] >= 200 and rn(r) > 2.5:
            sweep_ops[r["op"].replace("needle-", "")].append(rn(r))
    print("needle tables, sweep-mode median R/N by op: " + ", ".join(
        f"{op} {med(v):.1f} (n={len(v)})" for op, v in sorted(sweep_ops.items())))


# ---------------------------------------------------------------- read-vs-code break-even
def crossover():
    head("Read-vs-code break-even (P3, read-csv vs agent on the same 120 questions)")
    rd = load("p3/read-csv.graded.jsonl")
    ag = {r["id"]: r for r in load("p3/agent.graded.jsonl")}
    print(f"accuracy: code {sum(r['isCorrect'] for r in ag.values())}/120, read {sum(r['isCorrect'] for r in rd)}/120")
    scan = [r for r in rd if r["op"] != "lookup"]

    def pooled(n, f, arm):
        s = [r for r in scan if r["rows"] == n]
        return med([f(r) if arm == "r" else f(ag[r["id"]]) for r in s])

    for basis, f in (("output", outp), ("total", tot)):
        r50, r400 = pooled(50, f, "r"), pooled(400, f, "r")
        c50, c400 = pooled(50, f, "c"), pooled(400, f, "c")
        b = (r400 - r50) / 350
        a = r50 - 50 * b
        c = (c50 + c400) / 2
        print(f"{basis} tokens: read {r50:.0f} @50 -> {r400:.0f} @400 (slope {b:.1f}/row), code {c50:.0f} / {c400:.0f} "
              f"-> break-even N* = {(c - a) / b:.0f} rows")
        for w in ("narrow", "wide"):
            sw = [r for r in scan if r["width"] == w]
            r50w = med([f(r) for r in sw if r["rows"] == 50])
            r400w = med([f(r) for r in sw if r["rows"] == 400])
            c_w = (med([f(ag[r["id"]]) for r in sw if r["rows"] == 50]) + med([f(ag[r["id"]]) for r in sw if r["rows"] == 400])) / 2
            bw = (r400w - r50w) / 350
            print(f"   {w} tables only (width-specific code cost): N* = {(c_w - (r50w - 50 * bw)) / bw:.0f}")
    pertot = []
    for op in sorted({r["op"] for r in scan}):
        g = lambda arr, n, f: med([f(r) for r in arr if r["op"] == op and r["rows"] == n])  # noqa: E731
        t50, t400 = g(rd, 50, tot), g(rd, 400, tot)
        ct = (g(list(ag.values()), 50, tot) + g(list(ag.values()), 400, tot)) / 2
        bt = (t400 - t50) / 350
        pertot.append((ct - (t50 - 50 * bt)) / bt)
    print(f"per-op N* (total basis) for scans: {min(pertot):.0f}-{max(pertot):.0f}")
    for n in (50, 400):
        s = [r for r in rd if r["rows"] == n]
        print(f"direct check N={n}: read cheaper on {frac(sum(tot(r) < tot(ag[r['id']]) for r in s), len(s))} (total), "
              f"{frac(sum(outp(r) < outp(ag[r['id']]) for r in s), len(s))} (output)")


# ---------------------------------------------------------------- F8 choice
def choice():
    head("F8: the model's read-or-code choice on 16-24-row tables (24 questions)")
    D = {a: {r["id"]: r for r in load(f"choice/tiny/{a}.graded.jsonl")} for a in ("read-csv", "agent", "choice", "choice-price")}
    ids = sorted(D["read-csv"])
    for a in ("choice", "choice-price"):
        cnt = Counter(r.get("choice") for r in D[a].values())
        print(f"{a}: chose code {cnt['code']}/24, accuracy {sum(r['isCorrect'] for r in D[a].values())}/24")
    print(f"accuracy read {sum(r['isCorrect'] for r in D['read-csv'].values())}/24, code {sum(r['isCorrect'] for r in D['agent'].values())}/24")
    print(f"read cheaper (total) on {sum(tot(D['read-csv'][i]) < tot(D['agent'][i]) for i in ids)}/24 "
          f"(median {med([tot(D['read-csv'][i]) for i in ids]):.0f} vs {med([tot(D['agent'][i]) for i in ids]):.0f}); "
          f"code cheaper on output on {sum(outp(D['agent'][i]) < outp(D['read-csv'][i]) for i in ids)}/24")
    reg = [tot(D["choice"][i]) - min(tot(D["read-csv"][i]), tot(D["agent"][i])) for i in ids]
    rego = [outp(D["choice"][i]) - min(outp(D["read-csv"][i]), outp(D["agent"][i])) for i in ids]
    print(f"choice-arm regret vs the cheaper arm: median +{med(reg):.1f} total, +{med(rego):.1f} output tokens")
    print(f"median wall time: choice {med([r['wall'] for r in D['choice'].values()]):.1f} s, "
          f"read {med([r['wall'] for r in D['read-csv'].values()]):.1f} s")
    for a in ("choice", "choice-price"):
        d = load(f"choice/lookup50/{a}.graded.jsonl")
        print(f"lookup on 50 rows, {a}: code {sum(r.get('choice') == 'code' for r in d)}/{len(d)}")


# ---------------------------------------------------------------- F7 OOLONG
def oolong_score(r: dict) -> float:
    """Official OOLONG metric as in analysis_v3.py: exact labels; numbers 0.75**|err|; non-answers 0."""
    a = str(r.get("actual") or "").strip()
    if not a or "```" in a:
        return 0.0
    gold = str(r["expected"]).strip()
    if re.fullmatch(r"-?\d+", gold):
        nums = re.findall(r"-?\d+", a.replace(",", ""))
        return 0.75 ** abs(int(nums[-1]) - int(gold)) if nums else 0.0
    return float(bool(r.get("isCorrect")))


def oolong():
    head("F7: OOLONG-synth validation split (official metric; one run per question)")
    arms = {"read": "oolong/read-csv", "hybrid (slice-read)": "oolong/slice-read", "code (agent)": "oolong/agent",
            "code + forced final (agent-final)": "oolong/agent-final", "code + per-item calls (agent-llm)": "oolong-llmfix/agent-llm"}
    D = {}
    for a, f in arms.items():
        rs = load(f + ".graded.jsonl")
        D[a] = {r["id"]: r for r in rs}
        for sel in ("structured", "hybrid", "semantic"):
            s = [r for r in rs if r["sel"] == sel]
            if not s:
                continue
            T = [tot(r) for r in s]
            extra = f", official {sum(oolong_score(r) for r in s):.2f}/{len(s)}, mean total {sum(T) / len(T):.0f}" if sel == "semantic" else ""
            print(f"{a:36s} {sel:10s}: exact {sum(bool(r['isCorrect']) for r in s)}/{len(s)}, median total {med(T):.0f}{extra}")
    sem = [i for i, r in D["read"].items() if r["sel"] == "semantic"]
    code = D["code (agent)"]
    na = [i for i in sem if not bool(code[i]["isCorrect"]) and "```" in str(code[i]["actual"])]
    print(f"plain code: {len(na)} of {sum(not bool(code[i]['isCorrect']) for i in sem)} exact-match misses are non-answers (code fence returned)")
    llm = D["code + per-item calls (agent-llm)"]
    used = [r for r in (llm[i] for i in sem) if any(c.get("sub") for c in r["calls"])]
    nsub = [sum(1 for c in r["calls"] if c.get("sub")) for r in used]
    print(f"agent-llm: used sub-calls on {len(used)}/12 semantic questions; median {med(nsub):.0f} sub-call records")
    r_med = med([tot(D['read'][i]) for i in sem])
    l_med = med([tot(llm[i]) for i in sem])
    r_mean = sum(tot(D['read'][i]) for i in sem) / 12
    l_mean = sum(tot(llm[i]) for i in sem) / 12
    print(f"agent-llm tokens vs read: x{l_med / r_med:.1f} by median, x{l_mean / r_mean:.1f} by mean")
    ans = [i for i in sem if str(llm[i]["actual"]).strip() not in ("", "None") and "```" not in str(llm[i]["actual"])]
    print(f"answered-only ({len(ans)} ids): agent-llm {sum(oolong_score(llm[i]) for i in ans):.2f}, "
          f"read {sum(oolong_score(D['read'][i]) for i in ans):.2f}, "
          f"agent-final {sum(oolong_score(D['code + forced final (agent-final)'][i]) for i in ans):.2f}")
    hy = D["hybrid (slice-read)"]
    d = [tot(hy[i]) - tot(D["read"][i]) for i in sem]
    print(f"hybrid vs read, semantic: hybrid cheaper on {sum(x < 0 for x in d)}/12 paired questions "
          f"(median paired diff {med(d):+.0f}) -> the median-only 'hybrid cheaper' claim is dropped")


# ---------------------------------------------------------------- F9 semantic bank
def semantic_bank():
    head("F9: semantic bank, reading accuracy by N")
    rs = load("p5/read-csv.graded.jsonl")
    print(", ".join(f"N={n} {sum(r['isCorrect'] for r in rs if r['rows'] == n)}/{sum(r['rows'] == n for r in rs)}"
                    for n in (200, 800, 2400)))


def main():
    print("# report_numbers.py: every number in paper/REPORT.md, recomputed from paper/runs/ (no model calls)")
    pop, iv = f3b()
    f3a(pop)
    gap_runs(pop, iv)
    probes()
    majority()
    fmt()
    p3, realdev = lookups_realdev()
    price_list(p3, realdev, pop, iv)
    crossover()
    choice()
    oolong()
    semantic_bank()


if __name__ == "__main__":
    main()
