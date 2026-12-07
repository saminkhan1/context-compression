"""Verify stats2.py.
1. Legacy options reproduce every strict-accuracy comparison line in bench/results2/FINAL_STATS.txt (text match).
2. Corrected analyses reproduce paper/REVIEW.md section 1.2 (duplicate-aware clusters) and 1.3 (Holm, sidedness).
Usage: .venv/bin/python check_stats2.py   (exit code 1 on any mismatch)
"""
import sys

import stats2 as S

FINAL = (S.RESULTS2 / "FINAL_STATS.txt").read_text()
S6 = [f"{r}-{s}" for r in ("large", "small") for s in ("9001", "9002", "9003")]
SL, SS = S6[:3], S6[3:]
DB = ["databench-test"]
CMPS = [("agent", "agent-nopreview", S6), ("agent", "agent-nopreview", SL), ("agent", "agent-nopreview", SS),
        ("agent", "agent-nopreview", DB), ("agent", "toon", ["large-9001"]), ("agent", "toon", SS),
        ("agent", "toon-think", ["small-9001"]), ("agent", "table", DB), ("code", "agent", S6),
        ("code", "agent-nopreview", S6), ("code", "agent", DB), ("code", "agent-nopreview", DB),
        ("code-namesonly", "code", S6), ("agent", "json-pretty", ["small-9001"]), ("agent", "json-compact", ["small-9001"]),
        ("toon", "json-pretty", ["small-9001"]), ("toon", "json-compact", ["small-9001"])]
bad = 0

print("== 1. legacy reproduction of FINAL_STATS.txt")
for A, B, sets in CMPS:
    a, b = S.load_pair(A, B, sets)
    o = S.boot(a, b, "isCorrect")
    lo, hi = S.pct(o["dacc"])
    p = S.signflip_legacy(a, b)
    line = (f"acc diff A-B {100*sum(o['dacc'])/len(o['dacc']):+5.1f}pp  cluster95% [{100*lo:+.1f},{100*hi:+.1f}]  "
            f"sign-flip p={p:.4f}")
    tl, th = S.pct(o["tok"])
    tline = f"B/A raw tokens     {sum(o['tok'])/len(o['tok']):6.2f}x  cluster95% [{tl:.2f}, {th:.2f}]"
    ok = line in FINAL and tline in FINAL
    bad += not ok
    print(f"  {'OK ' if ok else 'BAD'} {A} vs {B} {sets[0]}..({len(sets)}): {line} | tok {tline.split('x')[0].split()[-1]}x")

print("\n== 2a. REVIEW 1.2: H2(b) agent vs agent-nopreview, six sets, three clusterings")
expect = {"legacy": (48, "+1.1", "+0.2", "+2.1"), "dedup": (40, "+1.2", "+0.1", "+2.4"), "dataset-type": (8, "+1.1", "-0.1", "+2.4")}
sig = S.signature_map(S6)
for mode in ("legacy", "dedup", "dataset-type"):
    a, b = S.load_pair("agent", "agent-nopreview", S6)
    cfn = S.legacy_cluster
    if mode == "dedup":
        a, b = S.dedup_filter(a, b, sig)
    if mode == "dataset-type":
        cfn = S.dataset_type_cluster
    o = S.boot(a, b, "isCorrect", cfn)
    lo, hi = S.pct(o["dacc"])
    G = len(S.clusters(a, b, cfn))
    got = (G, f"{100*sum(o['dacc'])/len(o['dacc']):+.1f}", f"{100*lo:+.1f}", f"{100*hi:+.1f}")
    w = S.wild_cluster_ci(a, b, cfn=cfn)
    ok = got == expect[mode]
    bad += not ok
    print(f"  {'OK ' if ok else 'BAD'} {mode:12s} clusters={G} dacc={got[1]} CI[{got[2]},{got[3]}]  "
          f"(wild-cluster CI [{100*w[1]:+.1f},{100*w[2]:+.1f}])  expected {expect[mode]}")

print("\n== 2b. REVIEW 1.3: Holm over H1-H4 (pre-registered family), two-sided vs one-sided")
a, b = S.load_pair("agent", "toon", ["large-9001"])
d1 = S.cluster_diffs(a, b)
p_two, p_one = S.signflip(d1, "two"), S.signflip(d1, "greater")
ok = abs(p_two - 0.03125) < 1e-9 and abs(p_one - 0.015625) < 1e-9
bad += not ok
print(f"  {'OK ' if ok else 'BAD'} H1 exact sign-flip (8 clusters): two-sided p={p_two:.5f} (exp 0.03125), one-sided p={p_one:.5f} (exp 0.015625)")
a, b = S.load_pair("agent", "agent-nopreview", S6)
p_h2b = S.signflip_legacy(a, b)
d3 = S.cluster_diffs(a, b, shift=0.03)
p_h3 = S.signflip(d3, "greater", exact=False, seed=3)
a, b = S.load_pair("agent", "agent-nopreview", DB)
p_h4 = S.signflip_legacy(a, b)
for label, p1 in (("two-sided", p_two), ("one-sided", p_one)):
    res = S.holm({"H1 acc": p1, "H2b acc": p_h2b, "H3 non-inf": p_h3, "H4 acc": p_h4})
    h1 = [r for r in res if r[0] == "H1 acc"][0]
    want = (label == "one-sided")
    ok = h1[3] == want
    bad += not ok
    print(f"  {'OK ' if ok else 'BAD'} Holm {label}: " + "; ".join(f"{n} p={p:.4f} thr={t:.4f} {'rej' if r else 'keep'}" for n, p, t, r in res))

print("\n" + ("ALL CHECKS PASS" if not bad else f"{bad} CHECK(S) FAILED"))
sys.exit(1 if bad else 0)
