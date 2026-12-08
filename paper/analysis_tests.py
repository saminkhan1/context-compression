"""Confirmatory tests of PREREGISTRATION_v3 §5 (H1, H2, H3b, H3c, H4-H8, Holm, kill criteria). H3a: analysis_h3a.py.

Written and validated on dev files BEFORE the freeze, then frozen with it. Every rule below transcribes §5 and
§7. Where §5 leaves an operational detail open, the choice is fixed here and marked "op:" (operational).

Conventions:
- Outcomes are averaged within (question, arm) over repeats, then within table (the cluster), then tested.
- Sign-flip tests: stats2.signflip (exact enumeration up to 20 clusters, else 1e5 Monte Carlo draws, seed 2).
- Bootstrap CIs: pairs-cluster bootstrap, 5,000 draws, seed 3, percentile.
- Accuracy: isCorrect, with truncated harness calls counted as 0. Probe answers that do not finish cleanly
  (finish != "stop") count as incorrect (§4). OOLONG uses analysis_v3.oolong_score.
- Total tokens = sum of input + output over all calls, including sub-calls (output includes reasoning tokens).

Usage: .venv/bin/python analysis_tests.py [RUN_ROOT]      (default runs/v3: the runs/confirm.sh layout)
       .venv/bin/python analysis_tests.py --dev           (validation on dev runs mapped onto the same tests)
"""
from __future__ import annotations

import json
import math
import random
import re
import statistics as st
import sys
from pathlib import Path

import numpy as np

import analysis_h3a as H3A
from analysis_v3 import SWEEP_THRESHOLDS, is_nonanswer, oolong_score, reasoning, sweep
from stats2 import holm, signflip

N_BOOT, SEED = 5000, 3
HOLM_FAMILY = ["H2", "H5", "H6a", "H6b", "H6c", "H7", "H8a", "H8b"]


# ---------------------------------------------------------------- loading and aggregation
def L(path) -> list[dict]:
    p = Path(path)
    if not p.exists():
        return []
    return [r for r in map(json.loads, open(p)) if not r.get("error")]


def ok(r: dict) -> float:
    if r.get("truncated"):
        return 0.0
    if "sample" in r or "frac" in r:  # probe record
        return float(bool(r.get("isCorrect")) and r.get("finish") == "stop")
    return float(bool(r.get("isCorrect")))


def tokens(r: dict) -> int:
    return sum((c.get("input") or 0) + (c.get("output") or 0) for c in r.get("calls", []))


def table_of(r: dict) -> str:
    return r.get("table") or r["id"].split(":")[0]


def base_table(t: str) -> str:
    """Study A pairing key: drop the -iv suffix and the -k{k} suffix -> (N, t) base table."""
    return re.sub(r"-k\d+$", "", re.sub(r"-iv$", "", t))


def qmean(recs, f) -> dict:
    """question id -> mean of f over repeats/samples."""
    by: dict = {}
    for r in recs:
        by.setdefault(r["id"], []).append(f(r))
    return {k: sum(v) / len(v) for k, v in by.items()}


def tmean(qvals: dict, tab: dict) -> dict:
    """question-level values -> table means. tab: question id -> cluster key."""
    by: dict = {}
    for q, v in qvals.items():
        by.setdefault(tab[q], []).append(v)
    return {k: sum(v) / len(v) for k, v in by.items()}


def boot_ci(clusters: dict, stat, level=0.90, n=N_BOOT, seed=SEED):
    """clusters: key -> list of items; stat: list of items -> float. Percentile CI."""
    keys = list(clusters)
    rnd = random.Random(seed)
    draws = []
    for _ in range(n):
        items = [x for _ in keys for x in clusters[rnd.choice(keys)]]
        try:
            draws.append(stat(items))
        except (ZeroDivisionError, ValueError):
            continue
    draws.sort()
    a = (1 - level) / 2
    return draws[int(a * len(draws))], draws[min(len(draws) - 1, int((1 - a) * len(draws)))]


def mean_diff_ci(d: dict, level=0.90):
    """CI of the mean of per-cluster values d (cluster -> value)."""
    return boot_ci({k: [v] for k, v in d.items()}, lambda xs: sum(xs) / len(xs), level)


# ---------------------------------------------------------------- hypotheses
def h1(lookup_recs, exists_recs):
    """Slope of log R on log N (question level, repeat-averaged), 90% cluster CI upper bound < 0.5, for both."""
    out = {}
    for name, recs in (("lookup", lookup_recs), ("exists-popout", exists_recs)):
        q = qmean(recs, lambda r: math.log(max(reasoning(r), 1)))
        meta = {r["id"]: (r["rows"], table_of(r)) for r in recs}
        cl: dict = {}
        for qid, y in q.items():
            cl.setdefault(meta[qid][1], []).append((math.log(meta[qid][0]), y))

        def slope(items):
            x = np.array([i[0] for i in items]); y = np.array([i[1] for i in items])
            if np.ptp(x) == 0:
                raise ValueError
            return float(np.polyfit(x, y, 1)[0])

        pts = [i for v in cl.values() for i in v]
        lo, hi = boot_ci(cl, slope)
        out[name] = {"slope": round(slope(pts), 3), "ci90": (round(lo, 3), round(hi, 3)), "n_q": len(q), "pass": hi < 0.5}
    out["supported"] = all(v["pass"] for k, v in out.items() if isinstance(v, dict))
    return out


def h2(zero_recs):
    """Pop-out k=5, N=50, zero reasoning: P(ids correct) - P(count correct) > 0 over tables; point estimate >= 0.3."""
    recs = [r for r in zero_recs if r["rows"] == 50 and not table_of(r).endswith("-iv")]
    by: dict = {}
    for r in recs:
        by.setdefault(table_of(r), {}).setdefault(r["op"], []).append(ok(r))
    d = {t: st.mean(v["needle-ids"]) - st.mean(v["needle-count"]) for t, v in by.items()
         if v.get("needle-ids") and v.get("needle-count")}
    if not d:
        return {"n_tables": 0, "supported": False, "p": 1.0}
    est = st.mean(d.values()); p = signflip(list(d.values()), "greater")
    return {"n_tables": len(d), "estimate": round(est, 3), "p": p, "supported": p <= 0.05 and est >= 0.3}


def h3b(obs, n_boot=300):
    """Sweep-component elasticity of R on N (beta in analysis_h3a), 90% cluster-bootstrap CI inside [0.7, 1.3].
    op: clusters are tables; 300 refits (each EM fit takes seconds)."""
    D = H3A.Design(obs)
    beta = float(H3A.best_mixture(D, obs)[2][-1])
    cl: dict = {}
    for o in obs:
        cl.setdefault(o["table"], []).append(o)

    def stat(items):
        Db = H3A.Design(items)
        return float(H3A.best_mixture(Db, items)[2][-1])

    lo, hi = boot_ci(cl, stat, n=n_boot)
    return {"beta": round(beta, 3), "ci90": (round(lo, 3), round(hi, 3)), "supported": 0.7 <= lo and hi <= 1.3}


def price_list(c_recs, n_ref=400):
    """Per-op median R/N at N=400 (all widths); lookup: constant median R at N=400."""
    by: dict = {}
    for r in c_recs:
        if r["rows"] == n_ref:
            by.setdefault(r["op"], []).append(reasoning(r) if r["op"] == "lookup" else reasoning(r) / r["rows"])
    return {op: st.median(v) for op, v in by.items()}


def h3c(c_recs, f_recs):
    """Out of sample: predicted median R per Study F (N, op) cell within x2 in >= 70% of cells (x1.5 secondary)."""
    P = price_list(c_recs)
    cells: dict = {}
    for r in f_recs:
        cells.setdefault((r["rows"], r["op"]), []).append(reasoning(r))
    rows = []
    for (n, op), v in sorted(cells.items()):
        if op not in P:
            continue
        pred = P[op] if op == "lookup" else P[op] * n
        obs = st.median(v)
        ratio = max(pred, 1) / max(obs, 1)
        rows.append({"N": n, "op": op, "pred": round(pred), "obs": round(obs), "ratio": round(ratio, 3),
                     "x2": 0.5 <= ratio <= 2, "x1.5": 1 / 1.5 <= ratio <= 1.5})
    k2 = sum(r["x2"] for r in rows); k15 = sum(r["x1.5"] for r in rows)
    return {"cells": rows, "within2": f"{k2}/{len(rows)}", "within1.5": f"{k15}/{len(rows)}",
            "supported": bool(rows) and k2 / len(rows) >= 0.70}


def h4(csv_recs, json_recs):
    """Paired json-compact - csv reasoning tokens per row on sweep runs (N >= 200), table cluster, 90% CI.
    CI inside [-1, 1] -> supported; CI entirely beyond +-1 -> refuted; otherwise inconclusive.
    op: a question enters if both arms have >= 1 sweep run; its value is the mean R/N over its sweep runs."""
    def per_q(recs):
        by: dict = {}
        for r in recs:
            if sweep(r) == 1:
                by.setdefault(r["id"], []).append(reasoning(r) / r["rows"])
        return {k: st.mean(v) for k, v in by.items()}
    a, b = per_q(json_recs), per_q(csv_recs)
    tab = {r["id"]: table_of(r) for r in csv_recs}
    d = tmean({q: a[q] - b[q] for q in a.keys() & b.keys()}, tab)
    if len(d) < 2:
        return {"n_tables": len(d), "verdict": "inconclusive (too few paired sweep questions)"}
    lo, hi = mean_diff_ci(d)
    verdict = "supported" if (lo >= -1 and hi <= 1) else "refuted" if (lo > 1 or hi < -1) else "inconclusive"
    return {"n_tables": len(d), "mean": round(st.mean(d.values()), 3), "ci90": (round(lo, 3), round(hi, 3)), "verdict": verdict}


def h5(read_recs, agent_recs, choice_recs):
    """Tiny tables: choice regret vs the cheaper equally-accurate arm (per question, repeat-averaged) > 0.
    op: 'equally accurate' = the arm(s) whose repeat-averaged accuracy equals the better of read/agent; among them
    the one with lower mean total tokens is the reference."""
    acc = {a: qmean(rs, ok) for a, rs in (("read", read_recs), ("agent", agent_recs))}
    tok = {a: qmean(rs, tokens) for a, rs in (("read", read_recs), ("agent", agent_recs), ("choice", choice_recs))}
    tab = {r["id"]: table_of(r) for r in choice_recs}
    reg = {}
    for q in tok["choice"]:
        if q not in acc["read"] or q not in acc["agent"]:
            continue
        best = max(acc["read"][q], acc["agent"][q])
        ref = min((a for a in ("read", "agent") if acc[a][q] >= best - 1e-9), key=lambda a: tok[a][q])
        reg[q] = tok["choice"][q] - tok[ref][q]
    d = tmean(reg, tab)
    p = signflip(list(d.values()), "greater")
    return {"n_q": len(reg), "n_tables": len(d), "median_regret": round(st.median(reg.values())), "p": p, "supported": p <= 0.05}


def _win(recs, regime):
    return [r for r in recs if r.get("sel") == regime]


def _score_by_window(recs):
    q = qmean(recs, oolong_score)
    tab = {r["id"]: table_of(r) for r in recs}
    return q, tab


def h6(E: dict):
    """E: arm -> graded records (OOLONG test). Returns H6a-d."""
    out = {}
    # (a) agent without forced final, semantic: non-answer rate > 0.2 (exact binomial, one-sided, repeat 0)
    ag = [r for r in _win(E.get("agent", []), "semantic") if r["repeat"] == 0]
    k, n = sum(is_nonanswer(r) for r in ag), len(ag)
    p_a = sum(math.comb(n, i) * 0.2 ** i * 0.8 ** (n - i) for i in range(k, n + 1)) if n else 1.0
    out["H6a"] = {"nonanswer": f"{k}/{n}", "p": p_a, "supported": n > 0 and p_a <= 0.05}
    # (b) agent-final non-inferior to read-csv at 0.15 margin (semantic; window cluster; 90% CI lower > -0.15)
    out["H6b"] = _noninf(_win(E.get("agent-final", []), "semantic"), _win(E.get("read-csv", []), "semantic"), 0.15)
    # (c) slice-read on hybrid: tokens <= 0.5 x read (95% upper bound of the ratio of means) and accuracy NI at 0.05
    sl, rd = _win(E.get("slice-read", []), "hybrid"), _win(E.get("read-csv", []), "hybrid")
    acc = _noninf(sl, rd, 0.05)
    ts, tr = qmean(sl, tokens), qmean(rd, tokens)
    tab = {r["id"]: table_of(r) for r in rd}
    qs = sorted(ts.keys() & tr.keys())
    cl: dict = {}
    for q in qs:
        cl.setdefault(tab[q], []).append((ts[q], tr[q]))
    if cl:
        _, ub = boot_ci(cl, lambda it: sum(a for a, _ in it) / sum(b for _, b in it), level=0.90)  # 95% one-sided upper
        ratio = sum(ts[q] for q in qs) / sum(tr[q] for q in qs)
        dtok = tmean({q: 0.5 * tr[q] - ts[q] for q in qs}, tab)
        p_tok = signflip(list(dtok.values()), "greater")
    else:
        ub, ratio, p_tok = float("inf"), float("nan"), 1.0
    out["H6c"] = {"token_ratio": round(ratio, 3), "ratio_ub95": round(ub, 3), "accuracy": acc,
                  "p": max(p_tok, acc["p"]), "supported": ub <= 0.5 and acc["supported"]}
    # (d) agent-llm-final vs read-csv, semantic, two-sided sign-flip over windows (not in the Holm family)
    a, tab_a = _score_by_window(_win(E.get("agent-llm-final", []), "semantic"))
    b, _ = _score_by_window(_win(E.get("read-csv", []), "semantic"))
    d = tmean({q: a[q] - b[q] for q in a.keys() & b.keys()}, tab_a)
    out["H6d"] = ({"n_windows": len(d), "mean_diff": round(st.mean(d.values()), 3), "p_two_sided": signflip(list(d.values()), "two")}
                  if d else {"n_windows": 0})
    nsem = len({r["id"] for r in _win(E.get("read-csv", []), "semantic")})
    out["underpowered"] = nsem < 100
    return out


def _noninf(A, B, margin):
    a, tab = _score_by_window(A)
    b, _ = _score_by_window(B)
    d = tmean({q: a[q] - b[q] for q in a.keys() & b.keys()}, tab)
    if not d:
        return {"n_windows": 0, "p": 1.0, "supported": False}
    lo, hi = mean_diff_ci(d)
    p = signflip([v + margin for v in d.values()], "greater")
    return {"n_windows": len(d), "mean_diff": round(st.mean(d.values()), 3), "ci90": (round(lo, 3), round(hi, 3)),
            "margin": margin, "p": p, "supported": lo > -margin}


def h7(trunc_recs, rows=400):
    """AUC of P(correct | f) over f in [0,1] (trapezoid): lookup > count and lookup > sum, paired over tables.
    op: intersection-union, p = max of the two one-sided sign-flip p-values."""
    by: dict = {}
    for r in trunc_recs:
        if r["rows"] == rows:
            by.setdefault(table_of(r), {}).setdefault(r["op"], {}).setdefault(r["frac"], []).append(ok(r))

    def auc(curve):
        fs = sorted(curve)
        ys = [st.mean(curve[f]) for f in fs]
        return sum((fs[i + 1] - fs[i]) * (ys[i] + ys[i + 1]) / 2 for i in range(len(fs) - 1))

    res = {}
    for other in ("count", "sum"):
        d = [auc(v["lookup"]) - auc(v[other]) for v in by.values() if "lookup" in v and other in v]
        res[other] = {"n_tables": len(d), "mean": round(st.mean(d), 3) if d else None,
                      "p": signflip(d, "greater") if d else 1.0}
    p = max(v["p"] for v in res.values())
    return {**res, "p": p, "supported": p <= 0.05}


def h8(a_recs):
    """In-vocab sweep rate > pop-out on paired base tables, N >= 200; must hold at 1.5, 2.5 and 3.5.
    H8a pooled over k (and ops, repeats); H8b k=0 only. p = max over thresholds."""
    out = {}
    for name, keep in (("H8a", lambda r: True), ("H8b", lambda r: r.get("matched") == 0)):
        per_thr = {}
        for thr in SWEEP_THRESHOLDS:
            by: dict = {}
            for r in a_recs:
                s = sweep(r, thr)
                if s is None or not keep(r):
                    continue
                t = table_of(r)
                by.setdefault(base_table(t), {}).setdefault("iv" if t.endswith("-iv") else "pop", []).append(s)
            d = [st.mean(v["iv"]) - st.mean(v["pop"]) for v in by.values() if v.get("iv") and v.get("pop")]
            per_thr[thr] = {"n_tables": len(d), "mean_diff": round(st.mean(d), 3) if d else None,
                            "p": signflip(d, "greater") if d else 1.0}
        p = max(v["p"] for v in per_thr.values())
        out[name] = {"by_threshold": per_thr, "p": p, "supported": p <= 0.05}
    return out


def spread_kill(obs):
    """§7: within the sweep component (posterior > 0.5 under the full-data mixture), p90/p10 of R/N > 3 in more
    than half of the (op, N >= 200) cells with >= 3 sweep runs -> no per-operator rho is claimed."""
    D = H3A.Design(obs)
    params = H3A.best_mixture(D, obs)
    _, g = H3A.mixture_ll(D, obs, params, resp=True)
    cells: dict = {}
    for o, gi in zip(obs, g):
        if gi > 0.5:
            cells.setdefault((o["op"], o["n"]), []).append(math.exp(o["y"]) / o["n"])
    rows = {k: np.percentile(v, 90) / np.percentile(v, 10) for k, v in cells.items() if len(v) >= 3}
    bad = sum(r > 3 for r in rows.values())
    return {"cells": len(rows), "cells_over_3": bad, "kill": bool(rows) and bad > len(rows) / 2}


# ---------------------------------------------------------------- drivers
def run(paths: dict) -> dict:
    """paths: the file lists for each study (see confirm_paths / dev_paths)."""
    G = {k: [r for f in v for r in L(f)] for k, v in paths.items() if isinstance(v, list)}
    res = {}
    res["H1"] = h1([r for r in G["C_csv"] if r["op"] == "lookup"],
                   [r for r in G["A"] if r["op"] == "needle-exists" and not table_of(r).endswith("-iv")])
    res["H2"] = h2(G["zero_A"])
    obs, _ = H3A.load([f for f in paths["A"] + paths["C_csv"] if Path(f).exists()])
    res["H3a"] = H3A.h3a(obs)
    res["H3b"] = h3b(obs) if paths.get("h3b", True) else "skipped"
    res["H3c"] = h3c(G["C_csv"], G["F"])
    res["H4"] = h4(G["C_csv"], G["C_json"])
    res["H5"] = h5(G["D_read"], G["D_agent"], G["D_choice"])
    res.update(h6({a: G[f"E_{a}"] for a in ("read-csv", "slice-read", "agent", "agent-final", "agent-llm-final")}))
    res["H7"] = h7(G["trunc"])
    res.update(h8(G["A"]))
    res["kill_spread"] = spread_kill(obs)
    pv = {h: res[h]["p"] for h in HOLM_FAMILY if isinstance(res.get(h), dict) and "p" in res[h]}
    res["holm"] = holm(pv)
    return res


def confirm_paths(R: Path) -> dict:
    E = lambda a: [R / "E" / f"{a}.graded.jsonl"]
    return {"A": [R / "A" / f"k{k}" / "read-csv.graded.jsonl" for k in (0, 1, 5)],
            "C_csv": [R / "C" / "read-csv.graded.jsonl"], "C_json": [R / "C" / "read-json-compact.graded.jsonl"],
            "zero_A": [R / "probes" / "zero-A.jsonl"], "trunc": [R / "probes" / "truncate.jsonl"],
            "F": [R / "F" / "read-csv.graded.jsonl"],
            "D_read": [R / "D" / "tiny" / "read-csv.graded.jsonl"], "D_agent": [R / "D" / "tiny" / "agent.graded.jsonl"],
            "D_choice": [R / "D" / "tiny" / "choice.graded.jsonl"],
            **{f"E_{a}": E(a) for a in ("read-csv", "slice-read", "agent", "agent-final", "agent-llm-final")}}


def dev_paths() -> dict:
    """Dev validation: the closest dev analogue of each study (not a test of anything; checks the code runs and
    reproduces dev numbers quoted in FINDINGS where they exist)."""
    o = Path("runs/oolong")
    return {"A": [Path(f) for f in ("runs/p6/read-csv.graded.jsonl", "runs/p6b/k0/read-csv.graded.jsonl",
                                    "runs/p6b/k1/read-csv.graded.jsonl", "runs/p6iv/k5/read-csv.graded.jsonl",
                                    "runs/p6iv/k1/read-csv.graded.jsonl", "runs/p6iv/k0/read-csv.graded.jsonl")],
            "C_csv": [Path("runs/p3/read-csv.graded.jsonl"), Path("runs/p1/read-csv.graded.jsonl")],
            "C_json": [Path("runs/format/read-json-compact.graded.jsonl")],
            "zero_A": [Path("runs/probes/zero-needle.jsonl")], "trunc": [Path("runs/probes/truncate.jsonl")],
            "F": [Path("runs/realdev/read-csv.graded.jsonl")],
            "D_read": [Path("runs/choice/tiny/read-csv.graded.jsonl")], "D_agent": [Path("runs/choice/tiny/agent.graded.jsonl")],
            "D_choice": [Path("runs/choice/tiny/choice.graded.jsonl")],
            "E_read-csv": [o / "read-csv.graded.jsonl"], "E_slice-read": [o / "slice-read.graded.jsonl"],
            "E_agent": [o / "agent.graded.jsonl"], "E_agent-final": [o / "agent-final.graded.jsonl"],
            "E_agent-llm-final": [Path("runs/oolong-llmfix/agent-llm.graded.jsonl")], "h3b": False}


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else "runs/v3"
    res = run(dev_paths() if arg == "--dev" else confirm_paths(Path(arg)))
    print(json.dumps(res, indent=1, default=lambda x: x.item() if isinstance(x, np.generic) else str(x)))


if __name__ == "__main__":
    main()
