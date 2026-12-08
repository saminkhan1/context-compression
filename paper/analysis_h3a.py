"""H3a of PREREGISTRATION_v3: does a latent two-component mixture predict reasoning cost better than one line?

Frozen with the pre-registration (hashed by scripts/freeze.sh). The sweep label s is never used in any likelihood;
it is used only to choose one of the EM starting points.

Observations: one per read-csv run (repeats kept separate) at N >= 200, R = reasoning tokens of the reading call.
Records with R = 0 or an infrastructure error are dropped (reported in the output).

Mixture (on y = log R):
  component 0 (no sweep):  y ~ Normal(mu0[op], s0)
  component 1 (sweep):     y ~ Normal(a1[op,width] + beta * log N, s1)
  pi(x) = logistic(t0 + t[op] + tk*log(k+1) + tn*log N + ts*salience + tp*presence)
Baseline (one log-normal line, same covariates):
  y ~ Normal(a[op,width] + beta*log N + g*log(k+1) + d*salience + p*presence, s)
Covariates: salience = 1 for in-vocabulary needle targets, else 0; presence = 1 if k > 0 (non-needle questions:
presence 1, k = 0, so their k term is absorbed by the op effect).

Fitting:
  - EM, up to 500 iterations, stopping when the log-likelihood gains less than 1e-7 per observation.
  - Two starts: (i) responsibilities = s at 2.5; (ii) a median split of y within op. The start with the higher
    training log-likelihood is kept.
  - Weighted least squares for the components with ridge 1e-6. The weighted logistic for pi takes 25 Newton steps
    per M-step, with an L2 ridge of 1.0 on every non-intercept coefficient, so that a fold where an op is never or
    always sweeping stays finite.
  - Each sigma has a floor of 0.05.
  - Censored calls (finish_reason "length" on the reading call) are given responsibility 1 for the sweep component.
    Their likelihood is pi * P(y1 > log c), and they enter the component-1 regression at the truncated-normal
    conditional mean E[y | y > log c], which is recomputed each iteration. The baseline uses the same censored
    likelihood and imputation.

Test (leave-one-N-out):
  - Over the N >= 200 sizes present in the data (confirmatory: 200, 400, 800, 1600), fit both models on the other
    sizes and score the held-out size's y by log density. The censored density is log S(log c).
  - Supported iff the summed held-out log-likelihood favours the mixture AND the mixture wins in >= ceil(0.6*folds)
    folds (3 of 4, or 3 of 5).
  - Op levels or (op, width) levels unseen in training cannot occur in the confirmatory design. If they do, the
    fold is reported as invalid and counts as a loss for the mixture.

Usage: .venv/bin/python analysis_h3a.py RUN.jsonl [RUN.jsonl ...]    (salience is read from the "-iv" table suffix)
       .venv/bin/python analysis_h3a.py --dev                     (dev self-check on queue 6-7 runs)
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np

from analysis_v3 import reasoning, sweep

LOG_SQRT_2PI = 0.5 * math.log(2 * math.pi)
DEV_FILES = ["runs/p6/read-csv.jsonl", "runs/p6b/k0/read-csv.jsonl", "runs/p6b/k1/read-csv.jsonl",
             "runs/p6iv/k5/read-csv.jsonl", "runs/p6iv/k1/read-csv.jsonl", "runs/p6iv/k0/read-csv.jsonl",
             "runs/p3/read-csv.jsonl", "runs/p1/read-csv.jsonl"]


def _phi(z):
    return np.exp(-0.5 * z * z) / math.sqrt(2 * math.pi)


def _logsf(z):
    from math import erfc
    return np.log(np.maximum(np.array([0.5 * erfc(v / math.sqrt(2)) for v in np.atleast_1d(z)]), 1e-300))


def load(files):
    obs, dropped = [], 0
    for f in files:
        for line in open(f):
            r = json.loads(line)
            n = r.get("rows") or 0
            R = reasoning(r)
            if r.get("error") or n < 200 or R <= 0:
                dropped += 1 if n >= 200 else 0
                continue
            k = r.get("matched") if r.get("sel") == "needle" else 0
            calls = [c for c in r.get("calls", []) if not c.get("sub")]
            cens = bool(calls) and calls[-1].get("finish") == "length"
            obs.append({"y": math.log(R), "n": n, "op": r["op"], "w": r.get("width") or "na", "k": k or 0,
                        "sal": int(str(r["table"]).endswith("-iv")), "pres": int(r.get("sel") != "needle" or (k or 0) > 0),
                        "cens": cens, "s": sweep(r) or 0, "table": r["table"]})
    return obs, dropped


class Design:
    """Fixed level lists from the training fold; unseen levels in a held-out fold raise KeyError."""

    def __init__(self, train):
        self.ops = sorted({o["op"] for o in train})
        self.opw = sorted({(o["op"], o["w"]) for o in train})

    def _onehot(self, keys, levels):
        idx = {l: i for i, l in enumerate(levels)}
        M = np.zeros((len(keys), len(levels)))
        for i, k in enumerate(keys):
            M[i, idx[k]] = 1.0
        return M

    def X0(self, d):  # no-sweep component: op means
        return self._onehot([o["op"] for o in d], self.ops)

    def X1(self, d):  # sweep component: (op, width) intercepts + log N
        return np.hstack([self._onehot([(o["op"], o["w"]) for o in d], self.opw), np.log([[o["n"]] for o in d])])

    def Xp(self, d):  # gate: intercept + op (drop first) + log(k+1) + log N + salience + presence
        oh = self._onehot([o["op"] for o in d], self.ops)[:, 1:]
        extra = np.array([[math.log(o["k"] + 1), math.log(o["n"]), o["sal"], o["pres"]] for o in d])
        return np.hstack([np.ones((len(d), 1)), oh, extra])

    def Xb(self, d):  # baseline line
        extra = np.array([[math.log(o["n"]), math.log(o["k"] + 1), o["sal"], o["pres"]] for o in d])
        return np.hstack([self._onehot([(o["op"], o["w"]) for o in d], self.opw), extra])


def _wls(X, y, w, ridge=1e-6):
    A = X.T @ (X * w[:, None]) + ridge * np.eye(X.shape[1])
    return np.linalg.solve(A, X.T @ (w * y))


def _sigma(X, y, w, b):
    r = y - X @ b
    return max(math.sqrt(float((w * r * r).sum() / max(w.sum(), 1e-9))), 0.05)


def _logistic(X, t, w1, ridge=1.0, steps=25):
    """Weighted logistic regression of soft targets w1 in [0,1], L2 on non-intercept terms."""
    P = np.eye(X.shape[1]) * ridge
    P[0, 0] = 0.0
    for _ in range(steps):
        p = 1 / (1 + np.exp(-np.clip(X @ t, -30, 30)))
        g = X.T @ (w1 - p) - P @ t
        H = X.T @ (X * (p * (1 - p))[:, None]) + P + 1e-9 * np.eye(X.shape[1])
        t = t + np.linalg.solve(H, g)
    return t


def _comp_ll(y, mu, s, cens):
    z = (y - mu) / s
    ll = -0.5 * z * z - math.log(s) - LOG_SQRT_2PI
    if cens.any():
        ll[cens] = _logsf(z[cens])
    return ll


def _impute(y, mu, s, cens):
    yi = y.copy()
    if cens.any():
        z = (y[cens] - mu[cens]) / s
        sf = np.exp(_logsf(z))
        yi[cens] = mu[cens] + s * _phi(z) / np.maximum(sf, 1e-300)
    return yi


def fit_mixture(D, d, init):
    y = np.array([o["y"] for o in d]); cens = np.array([o["cens"] for o in d])
    X0, X1, Xp = D.X0(d), D.X1(d), D.Xp(d)
    g = init.astype(float).copy(); g[cens] = 1.0
    t = np.zeros(Xp.shape[1]); ll_old = -np.inf
    b0 = _wls(X0, y, 1 - g + 1e-9); s0 = _sigma(X0, y, 1 - g + 1e-9, b0)
    b1 = _wls(X1, y, g + 1e-9); s1 = _sigma(X1, y, g + 1e-9, b1)
    for _ in range(500):
        t = _logistic(Xp, t, g)
        yi = _impute(y, X1 @ b1, s1, cens)
        b0 = _wls(X0, y, 1 - g + 1e-9); s0 = _sigma(X0, y, 1 - g + 1e-9, b0)
        b1 = _wls(X1, yi, g + 1e-9); s1 = _sigma(X1, yi, g + 1e-9, b1)
        ll, g = mixture_ll(D, d, (b0, s0, b1, s1, t), resp=True)
        if ll - ll_old < 1e-7 * len(d):
            break
        ll_old = ll
    return (b0, s0, b1, s1, t), ll


def mixture_ll(D, d, params, resp=False):
    b0, s0, b1, s1, t = params
    y = np.array([o["y"] for o in d]); cens = np.array([o["cens"] for o in d])
    p = 1 / (1 + np.exp(-np.clip(D.Xp(d) @ t, -30, 30)))
    l0 = np.log(np.maximum(1 - p, 1e-300)) + _comp_ll(y, D.X0(d) @ b0, s0, np.zeros_like(cens))
    l1 = np.log(np.maximum(p, 1e-300)) + _comp_ll(y, D.X1(d) @ b1, s1, cens)
    l0[cens] = -np.inf  # censored calls belong to the sweep component
    m = np.maximum(l0, l1)
    tot = m + np.log(np.exp(l0 - m) + np.exp(l1 - m))
    if resp:
        return float(tot.sum()), np.exp(l1 - tot)
    return float(tot.sum())


def fit_line(D, d):
    y = np.array([o["y"] for o in d]); cens = np.array([o["cens"] for o in d]); X = D.Xb(d)
    w = np.ones(len(d)); b = _wls(X, y, w); s = _sigma(X, y, w, b)
    for _ in range(100):
        yi = _impute(y, X @ b, s, cens)
        b_new = _wls(X, yi, w); s = _sigma(X, yi, w, b_new)
        if np.abs(b_new - b).max() < 1e-8:
            b = b_new; break
        b = b_new
    return b, s


def line_ll(D, d, params):
    b, s = params
    y = np.array([o["y"] for o in d]); cens = np.array([o["cens"] for o in d])
    return float(_comp_ll(y, D.Xb(d) @ b, s, cens).sum())


def best_mixture(D, d):
    s_init = np.array([o["s"] for o in d])
    med = {}
    for o in d:
        med.setdefault(o["op"], []).append(o["y"])
    med = {k: float(np.median(v)) for k, v in med.items()}
    m_init = np.array([float(o["y"] > med[o["op"]]) for o in d])
    fits = [fit_mixture(D, d, s_init), fit_mixture(D, d, m_init)]
    return max(fits, key=lambda f: f[1])[0]


def h3a(obs):
    sizes = sorted({o["n"] for o in obs})
    folds, tot_m, tot_l, wins = [], 0.0, 0.0, 0
    for n in sizes:
        tr = [o for o in obs if o["n"] != n]; te = [o for o in obs if o["n"] == n]
        D = Design(tr)
        try:
            lm = mixture_ll(D, te, best_mixture(D, tr)); ll = line_ll(D, te, fit_line(D, tr)); valid = True
        except KeyError:
            lm, ll, valid = float("-inf"), 0.0, False
        win = valid and lm > ll
        wins += win; tot_m += lm; tot_l += ll
        folds.append({"N": n, "n_test": len(te), "ll_mixture": round(lm, 2), "ll_line": round(ll, 2), "mixture_wins": win, "valid": valid})
    need = math.ceil(0.6 * len(sizes))
    return {"folds": folds, "sum_ll_mixture": round(tot_m, 2), "sum_ll_line": round(tot_l, 2), "wins": wins,
            "folds_needed": need, "supported": bool(tot_m > tot_l and wins >= need)}


def main():
    files = DEV_FILES if sys.argv[1:] == ["--dev"] else sys.argv[1:]
    obs, dropped = load(files)
    print(f"{len(obs)} observations at N>=200 ({dropped} dropped: error or R=0); sizes {sorted({o['n'] for o in obs})}; "
          f"censored {sum(o['cens'] for o in obs)}")
    res = h3a(obs)
    for f in res["folds"]:
        print(f"  fold N={f['N']:>5} n={f['n_test']:>3}  mixture {f['ll_mixture']:>9}  line {f['ll_line']:>9}  "
              f"{'MIXTURE' if f['mixture_wins'] else 'line'}{'' if f['valid'] else ' (invalid fold)'}")
    print(f"  sum: mixture {res['sum_ll_mixture']}  line {res['sum_ll_line']}; wins {res['wins']}/{len(res['folds'])} "
          f"(need {res['folds_needed']}) -> H3a {'SUPPORTED' if res['supported'] else 'NOT supported'}")


if __name__ == "__main__":
    main()
