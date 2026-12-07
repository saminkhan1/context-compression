"""Coverage of 95% CIs for a paired, question-weighted accuracy difference with G clusters of unequal size.
Compares stats2.wild_cluster_ci (Webb for G<12, Rademacher otherwise) with the pairs cluster bootstrap (stats2.boot).
Data: cluster-specific baseline accuracy and cluster-specific effect (heterogeneous), sizes 10-60."""
import random, sys
sys.path.insert(0, ".")
import numpy as np, stats2 as S
def sim(G, reps=400, true_eff=0.03, seed=0):
    rng = np.random.default_rng(seed); cov_w = cov_b = 0; widths = [[], []]
    for rep in range(reps):
        a, b = {}, {}; tot_n = tot_d = 0
        for g in range(G):
            n = int(rng.integers(10, 61)); pa = rng.uniform(0.75, 0.97); eff = rng.normal(true_eff, 0.04)
            pb = float(np.clip(pa - eff, 0.01, 0.99))
            for i in range(n):
                k = f"{g}:{i}"; ya = rng.random() < pa; yb = rng.random() < pb
                a[k] = {"set": "s", "dataset": g, "isCorrect": int(ya), "calls": [{"input": 1, "output": 1}]}
                b[k] = {"set": "s", "dataset": g, "isCorrect": int(yb), "calls": [{"input": 1, "output": 1}]}
                tot_n += 1; tot_d += pa - pb
        truth = tot_d / tot_n  # expected question-weighted difference given clusters (conditional estimand)
        est, lo, hi, _ = S.wild_cluster_ci(a, b, n_boot=1999, seed=rep)
        cov_w += lo <= truth <= hi; widths[0].append(hi - lo)
        o = S.boot(a, b, n_boot=1000, seed=rep); l2, h2 = S.pct(o["dacc"])
        cov_b += l2 <= truth <= h2; widths[1].append(h2 - l2)
    return cov_w / reps, cov_b / reps, np.mean(widths[0]), np.mean(widths[1])
for G in (6, 8, 12, 24, 48):
    w, b, ww, bw = sim(G)
    print(f"G={G:2d}: wild-cluster coverage {w:.3f} (mean width {100*ww:.1f}pp) | pairs bootstrap coverage {b:.3f} (width {100*bw:.1f}pp)")
