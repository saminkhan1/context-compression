"""U0 check: harness2 sends byte-identical prompts to the pilot scripts (which mirror the frozen harness).
Monkeypatches the model call in both, captures every prompt for 20 questions per arm, compares."""
import json, sys
from pathlib import Path
P = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(P), str(P / "pilots")]
import harness2 as H2, pilot, pilot_db
cap = {}
def fake(tag):
    def f(prompt, effort, max_tokens, *a, **k):
        cap.setdefault(tag, []).append(prompt)
        return {"content": "FINAL: 0", "finish": "stop", "usage": {"input": 1, "output": 1, "reasoning": 0, "finish": "stop", "latency": 0},
                "latency": 0.0, "message": {"content": "FINAL: 0"}}
    return f
bad = 0
src = H2.Toon(str(P / "data" / "sets" / "small-9001"))
sd = P / "data" / "sets" / "small-9001"
ds = {d["name"]: d for d in json.loads((sd / "accuracy-datasets.json").read_text()) if not d["corruption"]}
fm = json.loads((sd / "formats.json").read_text())
qs = list(src.qs.values())[::12][:20]
for arm2, arm1 in (("read-toon", "toon"), ("agent", "agent"), ("agent-nopreview", "agent-nopreview")):
    cap.clear(); H2.call = fake("new"); pilot.call = fake("old")
    for q in qs:
        H2.run_arm(src, arm2, q, "minimal", 100); pilot.run_arm(arm1, q, ds[q["dataset"]], fm, "minimal", 100)
    ok = cap["new"] == cap["old"] and len(cap["new"]) == 20; bad += not ok
    print(f"{'OK ' if ok else 'BAD'} toon {arm2}: {len(cap['new'])} prompts identical={cap['new'] == cap['old']}")
db = H2.DataBench(); dq = list(db.qs.values())[::80][:20]
for arm in ("agent", "agent-nopreview", "agent-forced"):
    cap.clear(); H2.call = fake("new"); pilot_db.call = fake("old")
    for q in dq:
        H2.run_arm(db, arm, q, "minimal", 100); pilot_db.run_arm(arm, q, "minimal", 100)
    ok = cap["new"] == cap["old"] and len(cap["new"]) >= 20; bad += not ok
    print(f"{'OK ' if ok else 'BAD'} databench {arm}: {len(cap['new'])} prompts identical={cap['new'] == cap['old']}")
print("ALL CHECKS PASS" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
