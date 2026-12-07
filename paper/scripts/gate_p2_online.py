"""P2 gate, online half: Inkling reads single held-out (family B) notes and names the issue class. Gate: >= 90%."""
import random, sys, json
sys.path[:0] = [".", "pilots"]
from semantic_bank import CLASSES, S2_B, ITEMS
from harness2 import call
rnd = random.Random(1)
items = [(t.format(d=rnd.randint(3, 20), item=rnd.choice(ITEMS)), c) for c in CLASSES for t in rnd.sample(S2_B[c], 12)]
ok = 0; out = []
for s, c in items:
    p = (f"Customer note: \"{s}\"\n\nWhich issue does the note describe? Choose exactly one of: late (arrived late or not yet), "
         f"damaged (arrived broken or damaged), wrong (wrong item sent), overcharged (billing or payment problem), happy (no problem).\n"
         f"Answer with only the label.")
    d = call(p, "minimal", 4000)
    a = (d.get("content") or "").strip().lower().strip(".")
    ok += a == c; out.append({"note": s, "gold": c, "got": a, "reasoning": d.get("usage", {}).get("reasoning")})
print(f"Inkling single-note accuracy on family B: {ok}/{len(items)} = {ok/len(items):.2f}")
for r in out:
    if r["got"] != r["gold"]: print("  miss:", r)
json.dump(out, open("runs/p2_online.json", "w"), indent=1)
print("P2 ONLINE GATE:", "PASS" if ok / len(items) >= 0.9 else "FAIL")
