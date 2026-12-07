import json,sys,collections,statistics as st
sys.path.insert(0,__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),"..","..","bench"))
import study_stats as S
S6=[f"{r}-{s}" for r in ("large","small") for s in ("9001","9002","9003")]
a,b={},{}
for s in S6:
    a.update({f"{s}:{i}":r for i,r in S.load(s,"agent").items()}); b.update({f"{s}:{i}":r for i,r in S.load(s,"agent-nopreview").items()})
z=[k for k,r in a.items() if (r.get("executions") or 0)==0]
print("agent answered with 0 executions:",len(z),"/",len(a), "acc",sum(a[k]["isCorrect"] for k in z)/max(1,len(z)))
print(" by type",collections.Counter(a[k]["type"] for k in z))
zb=[k for k,r in b.items() if (r.get("executions") or 0)==0]; print("nopreview 0 exec:",len(zb))
T=lambda d,ks: sum(S.raw_tokens(d[k]) for k in ks)
allk=list(a)
print(f"overall ratio {T(b,allk)/T(a,allk):.2f}x; excluding agent-0-exec items {T(b,[k for k in allk if k not in set(z)])/T(a,[k for k in allk if k not in set(z)]):.2f}x")
# per-type ratio
for t in sorted(set(r["type"] for r in a.values())):
    ks=[k for k in allk if a[k]["type"]==t]; print(f"  {t:20s} n={len(ks)} ratio={T(b,ks)/T(a,ks):.2f}x agent execs={st.mean(a[k].get('executions') or 0 for k in ks):.2f} nopreview execs={st.mean(b[k].get('executions') or 0 for k in ks):.2f}")
# exec distribution
print("agent exec dist",sorted(collections.Counter(r.get("executions") or 0 for r in a.values()).items()))
print("nopreview exec dist",sorted(collections.Counter(r.get("executions") or 0 for r in b.values()).items()))
# DataBench
a2=S.load("databench-test","agent"); b2=S.load("databench-test","agent-nopreview")
print("DataBench agent exec dist",sorted(collections.Counter(r.get("executions") or 0 for r in a2.values()).items()))
print("DataBench nopreview exec dist",sorted(collections.Counter(r.get("executions") or 0 for r in b2.values()).items()))
# first-turn tokens: preview size cost
ft=[r["calls"][0]["input"]+r["calls"][0]["cache_write"]+r["calls"][0]["cache_read"] for r in a2.values()]
ftb=[r["calls"][0]["input"]+r["calls"][0]["cache_write"]+r["calls"][0]["cache_read"] for r in b2.values()]
print(f"DataBench first-call input tokens: agent median {st.median(ft):.0f} max {max(ft)}, nopreview median {st.median(ftb):.0f}")
