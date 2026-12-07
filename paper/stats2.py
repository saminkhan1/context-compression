"""Statistics for the "Read, Reason, or Run" paper (supersedes bench/study_stats.py for new analyses).

Adds, relative to the frozen bench/study_stats.py:
  - selectable cluster definitions: legacy (set x dataset), dedup (byte-identical clusters collapsed to one),
    dataset-type (one cluster per dataset family across seeds), or any callable;
  - sign-flip tests with stated sidedness; exact enumeration when clusters <= EXACT_MAX;
  - wild-cluster bootstrap CI (Rademacher, Webb 6-point when clusters < 12);
  - Holm step-down over a declared family;
  - cluster-bootstrap fits for scaling laws (linear and log-log).

Legacy mode reproduces bench/results2/FINAL_STATS.txt bit for bit (see check_stats2.py).
Records follow the bench schema: {"id","dataset","isCorrect","calls":[{"input","output",...}],...}.
"""
from __future__ import annotations

import itertools
import json
import math
import random
from pathlib import Path
from typing import Callable

import numpy as np

REPO = Path(__file__).resolve().parents[1]
RESULTS2 = REPO / "bench" / "results2"
EXACT_MAX = 20  # enumerate all 2^G sign patterns up to this many clusters

P_IN, P_OUT, P_CACHE_READ = 1.0, 5.0, 0.1  # claude-haiku-4-5 list price ($/M), cache read multiplier


# ---------------------------------------------------------------- loading / tokens / cost
def load(set_name: str, arm: str, root: Path = RESULTS2) -> dict[str, dict]:
    f = Path(root) / set_name / f"{arm}.graded.jsonl"
    if not f.exists():
        return {}
    out = {}
    for line in open(f):
        if not line.strip():
            continue
        r = json.loads(line)
        # Frozen files have no `repeat`: key on id (identical to bench/study_stats.load).
        # harness2 files: key on (id, repeat); a successful record beats an errored attempt for the same key.
        key = r["id"] if "repeat" not in r else f'{r["id"]}#r{r["repeat"]}'
        if key in out and not out[key].get("error") and r.get("error"):
            continue
        out[key] = {**r, "set": set_name}
    return out


def load_pair(A: str, B: str, sets: list[str], root: Path = RESULTS2):
    a, b = {}, {}
    for s in sets:
        a.update({f"{s}:{i}": r for i, r in load(s, A, root).items()})
        b.update({f"{s}:{i}": r for i, r in load(s, B, root).items()})
    return a, b


def _c(c: dict, k: str) -> int:
    return c.get(k, 0) or 0


def raw_tokens(r: dict) -> int:
    return sum(_c(c, "input") + _c(c, "cache_write") + _c(c, "cache_read") + _c(c, "output") for c in r.get("calls", []))


def reasoning_tokens(r: dict) -> int:
    return sum(_c(c, "reasoning") for c in r.get("calls", []))


def cost_flat(r: dict) -> float:
    return sum((_c(c, "input") + _c(c, "cache_write") + _c(c, "cache_read")) * P_IN + _c(c, "output") * P_OUT
               for c in r["calls"]) / 1e6


def cost_cached(r: dict) -> float:
    calls, total, prev = r["calls"], 0.0, 0
    if len(calls) == 1:
        c = calls[0]
        return ((_c(c, "input") + _c(c, "cache_write")) * P_IN + _c(c, "cache_read") * P_IN * P_CACHE_READ
                + _c(c, "output") * P_OUT) / 1e6
    for c in calls:
        tot_in = _c(c, "input") + _c(c, "cache_write") + _c(c, "cache_read")
        cached = min(prev, tot_in)
        total += cached * P_IN * P_CACHE_READ + (tot_in - cached) * P_IN + _c(c, "output") * P_OUT
        prev = tot_in + _c(c, "output")
    return total / 1e6


# ---------------------------------------------------------------- cluster definitions
ClusterFn = Callable[[dict], object]


def legacy_cluster(r: dict):
    return (r["set"], r["dataset"])


def dataset_type_cluster(r: dict):
    return r["dataset"]


def signature_map(sets: list[str], arm: str = "agent", root: Path = RESULTS2) -> dict:
    """(set, dataset) -> canonical cluster id; clusters with identical (question id, gold) signatures collapse.
    The first set in `sets` order that holds a signature owns it."""
    canon, m = {}, {}
    for s in sets:
        by: dict[str, list] = {}
        for i, r in load(s, arm, root).items():
            by.setdefault(r["dataset"], []).append((i, json.dumps(r["expected"], sort_keys=True)))
        for d, v in by.items():
            sig = (d, tuple(sorted(v)))
            canon.setdefault(sig, f"{d}@{s}")
            m[(s, d)] = canon[sig]
    return m


def dedup_filter(a: dict, b: dict, sigmap: dict):
    """Keep only records whose (set,dataset) is the canonical owner of its signature (drops replicates)."""
    keep = {k for k, r in a.items() if sigmap.get((r["set"], r["dataset"])) == f'{r["dataset"]}@{r["set"]}'}
    return {k: v for k, v in a.items() if k in keep}, {k: v for k, v in b.items() if k in keep}


def clusters(a: dict, b: dict, cfn: ClusterFn = legacy_cluster) -> dict:
    ids = sorted(set(a) & set(b), key=str)
    by: dict = {}
    for i in ids:
        by.setdefault(cfn(a[i]), []).append(i)
    return by


# ---------------------------------------------------------------- paired comparisons
def boot(a: dict, b: dict, key: str = "isCorrect", cfn: ClusterFn = legacy_cluster, n_boot: int = 5000, seed: int = 1):
    """Pairs cluster bootstrap. Same RNG stream as bench/study_stats.boot for legacy clusters."""
    by = clusters(a, b, cfn)
    keys = list(by)
    stat = {k: (
        sum(a[i][key] for i in by[k]), sum(b[i][key] for i in by[k]), len(by[k]),
        sum(raw_tokens(a[i]) for i in by[k]), sum(raw_tokens(b[i]) for i in by[k]),
        sum(cost_flat(a[i]) for i in by[k]), sum(cost_flat(b[i]) for i in by[k]),
        sum(cost_cached(a[i]) for i in by[k]), sum(cost_cached(b[i]) for i in by[k]),
    ) for k in keys}
    rnd = random.Random(seed)
    out = {"dacc": [], "tok": [], "flat": [], "cached": []}
    for _ in range(n_boot):
        s = [stat[rnd.choice(keys)] for _ in keys]
        n = sum(x[2] for x in s)
        out["dacc"].append((sum(x[0] for x in s) - sum(x[1] for x in s)) / n)
        out["tok"].append(sum(x[4] for x in s) / sum(x[3] for x in s))
        out["flat"].append(sum(x[6] for x in s) / sum(x[5] for x in s))
        out["cached"].append(sum(x[8] for x in s) / sum(x[7] for x in s))
    return out


def cluster_diffs(a: dict, b: dict, key: str = "isCorrect", cfn: ClusterFn = legacy_cluster, shift: float = 0.0):
    by = clusters(a, b, cfn)
    return [sum(a[i][key] - b[i][key] for i in v) / len(v) + shift for v in by.values()]


def signflip(d: list[float], sided: str = "two", n_perm: int = 100000, seed: int = 2, exact: bool | None = None) -> float:
    """Cluster sign-flip test on per-cluster mean differences (unweighted mean, as in the frozen study).
    sided: 'two' | 'greater' (H1: mean > 0) | 'less'. Exact enumeration when len(d) <= EXACT_MAX unless exact=False."""
    n = len(d)
    obs = sum(d) / n
    exact = (n <= EXACT_MAX) if exact is None else exact

    def hit(m: float) -> bool:
        if sided == "two":
            return abs(m) >= abs(obs) - 1e-12
        if sided == "greater":
            return m >= obs - 1e-12
        return m <= obs + 1e-12

    if exact:
        tot = hits = 0
        for signs in itertools.product((1, -1), repeat=n):
            tot += 1
            hits += hit(sum(s * x for s, x in zip(signs, d)) / n)
        return hits / tot
    rnd = random.Random(seed)
    hits = sum(hit(sum(x * rnd.choice((-1, 1)) for x in d) / n) for _ in range(n_perm))
    return (hits + 1) / (n_perm + 1)


def signflip_legacy(a: dict, b: dict, key: str = "isCorrect", cfn: ClusterFn = legacy_cluster) -> float:
    """Exactly bench/study_stats.signflip_p (two-sided Monte Carlo, seed 2, 1e5 draws)."""
    return signflip(cluster_diffs(a, b, key, cfn), "two", 100000, 2, exact=False)


WEBB = (-math.sqrt(1.5), -1.0, -math.sqrt(0.5), math.sqrt(0.5), 1.0, math.sqrt(1.5))


def wild_cluster_ci(a: dict, b: dict, key: str = "isCorrect", cfn: ClusterFn = legacy_cluster,
                    n_boot: int = 9999, seed: int = 3, level: float = 0.95):
    """Wild-cluster bootstrap CI for the question-weighted accuracy difference A-B.
    Cluster totals are perturbed by Rademacher (G >= 12) or Webb 6-point weights (G < 12)."""
    by = clusters(a, b, cfn)
    n_g = np.array([len(v) for v in by.values()], float)
    s_g = np.array([sum(a[i][key] - b[i][key] for i in v) for v in by.values()], float)
    est = s_g.sum() / n_g.sum()
    e_g = s_g - est * n_g
    G = len(n_g)
    rng = np.random.default_rng(seed)
    if G < 12:
        v = rng.choice(np.array(WEBB), size=(n_boot, G))
    else:
        v = rng.choice(np.array([-1.0, 1.0]), size=(n_boot, G))
    draws = est + (v * e_g).sum(1) / n_g.sum()
    lo, hi = np.quantile(draws, [(1 - level) / 2, 1 - (1 - level) / 2])
    return float(est), float(lo), float(hi), G


def holm(pvals: dict[str, float], alpha: float = 0.05) -> list[tuple[str, float, float, bool]]:
    """Holm step-down. Returns [(name, p, threshold, rejected)] in test order."""
    order = sorted(pvals, key=pvals.get)
    m, out, stop = len(order), [], False
    for k, name in enumerate(order):
        thr = alpha / (m - k)
        rej = (not stop) and pvals[name] <= thr
        stop = stop or not rej
        out.append((name, pvals[name], thr, rej))
    return out


def pct(v, lo=2.5, hi=97.5):
    v = sorted(v)
    return v[int(len(v) * lo / 100)], v[min(len(v) - 1, int(len(v) * hi / 100))]


def wilson(k: int, n: int, z: float = 1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


# ---------------------------------------------------------------- scaling fits
def fit(x, y, model: str = "linear"):
    """OLS. model='linear': y = a + b x (x may be 2-D for several regressors); 'loglog': log y = a + b log x."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    if model == "loglog":
        m = (x > 0).all(axis=1) if x.ndim == 2 else x > 0
        m &= y > 0
        x, y = np.log(x[m]), np.log(y[m])
    X = np.column_stack([np.ones(len(y)), x])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    return coef


def cluster_boot_fit(rows: list[dict], xkey, ykey: str, ckey: str, model: str = "linear",
                     n_boot: int = 2000, seed: int = 4, level: float = 0.95):
    """Fit plus pairs-cluster-bootstrap CIs. xkey: str or list[str] (several regressors).
    Returns {'coef': [...], 'lo': [...], 'hi': [...], 'clusters': G, 'n': N}."""
    xk = [xkey] if isinstance(xkey, str) else list(xkey)

    def design(rs):
        x = np.array([[r[k] for k in xk] for r in rs], float)
        return (x[:, 0] if len(xk) == 1 else x), np.array([r[ykey] for r in rs], float)

    x, y = design(rows)
    coef = fit(x, y, model)
    by: dict = {}
    for r in rows:
        by.setdefault(r[ckey], []).append(r)
    keys = list(by)
    rnd = random.Random(seed)
    draws = []
    for _ in range(n_boot):
        rs = [r for _ in keys for r in by[rnd.choice(keys)]]
        bx, byy = design(rs)
        try:
            draws.append(fit(bx, byy, model))
        except np.linalg.LinAlgError:
            continue
    d = np.array(draws)
    lo, hi = np.quantile(d, [(1 - level) / 2, 1 - (1 - level) / 2], axis=0)
    return {"coef": coef.tolist(), "lo": lo.tolist(), "hi": hi.tolist(), "clusters": len(keys), "n": len(rows)}
