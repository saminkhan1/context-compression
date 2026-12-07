"""P2 gate, offline half: can lexical code recover S2 labels on held-out family B?
Trains (a) multinomial naive Bayes on family-A unigrams+bigrams and (b) a top-k discriminative keyword list on A,
tests on family B. Gate passes if both stay <= 80% accuracy (5 balanced classes; chance 20%).
Also confirms S1 is regex-recoverable (keyword rule >= 95%)."""
import math, re, random, collections, sys
sys.path.insert(0, ".")
from semantic_bank import CLASSES, S1, S2_A, S2_B, ITEMS
rnd = random.Random(0)
def fill(t): return t.format(d=rnd.randint(3, 20), item=rnd.choice(ITEMS))
def toks(s):
    w = re.findall(r"[a-z']+", s.lower()); return w + [a + "_" + b for a, b in zip(w, w[1:])]
def expand(bank, k=8): return [(fill(t), c) for c in CLASSES for t in bank[c] for _ in range(k)]
A, B = expand(S2_A), expand(S2_B)
# (a) naive Bayes
cnt = {c: collections.Counter() for c in CLASSES}; V = set()
for s, c in A:
    for w in toks(s): cnt[c][w] += 1; V.add(w)
tot = {c: sum(cnt[c].values()) for c in CLASSES}
def nb(s): return max(CLASSES, key=lambda c: sum(math.log((cnt[c][w] + 1) / (tot[c] + len(V))) for w in toks(s)))
acc_nb = sum(nb(s) == c for s, c in B) / len(B)
acc_nb_A = sum(nb(s) == c for s, c in A) / len(A)
# (b) keyword lists: 15 most class-specific tokens from A, first match wins, fallback 'happy'
kw = {}
for c in CLASSES:
    sc = {w: (cnt[c][w] + 1) / (sum(cnt[o][w] for o in CLASSES) + 5) for w in cnt[c] if "_" not in w and len(w) > 3}
    kw[c] = [w for w, _ in sorted(sc.items(), key=lambda x: -x[1])[:15]]
def kwc(s):
    t = set(toks(s))
    hits = {c: len(t & set(kw[c])) for c in CLASSES}
    b = max(hits.values()); return max(hits, key=hits.get) if b else "happy"
acc_kw = sum(kwc(s) == c for s, c in B) / len(B)
# S1 literal rule
lit = {"late": "late", "damaged": "damaged", "wrong": "wrong item", "overcharged": "overcharged", "happy": "happy"}
S1x = expand(S1)
acc_s1 = sum(next((c for c in CLASSES if lit[c] in s.lower()), None) == c for s, c in S1x) / len(S1x)
print(f"NB trained on A: train acc {acc_nb_A:.2f}, held-out family B acc {acc_nb:.2f}")
print(f"keyword lists from A: family B acc {acc_kw:.2f}   keywords: { {c: kw[c][:6] for c in CLASSES} }")
print(f"S1 literal-keyword rule acc {acc_s1:.2f}")
ok = acc_nb <= 0.80 and acc_kw <= 0.80 and acc_s1 >= 0.95
print("P2 OFFLINE GATE:", "PASS" if ok else "FAIL")
