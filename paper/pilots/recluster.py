import json,sys,random,collections
sys.path.insert(0,__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),"..","..","bench"))
import study_stats as S
S6=[f"{r}-{s}" for r in ("large","small") for s in ("9001","9002","9003")]
def sig_map(arm="agent"):
    # map (set,dataset) -> canonical cluster id by identical (id,expected) signature
    m={}; canon={}
    for s in S6:
        by=collections.defaultdict(list)
        for i,r in S.load(s,arm).items(): by[r["dataset"]].append((i,json.dumps(r["expected"])))
        for d,v in by.items():
            sig=(d,tuple(sorted(v)))
            canon.setdefault(sig,f"{d}@{s}")
            m[(s,d)]=canon[sig]
    return m
M=sig_map()
print("unique clusters:",len(set(M.values())),"of",len(M))
print({k:v for k,v in M.items() if k[1] in("github","nested-config")})
def loadpair(A,B,sets):
    a,b={},{}
    for s in sets:
        a.update({f"{s}:{i}":r for i,r in S.load(s,A).items()}); b.update({f"{s}:{i}":r for i,r in S.load(s,B).items()})
    return a,b
def run(A,B,sets,mode):
    a,b=loadpair(A,B,sets)
    if mode=="dedup-drop":  # keep only first replicate of each duplicated cluster
        keep=set()
        seen=set()
        for k in sorted(a, key=lambda k:(S6.index(a[k]["set"]),k)):
            c=M[(a[k]["set"],a[k]["dataset"])]
            if c==f'{a[k]["dataset"]}@{a[k]["set"]}': keep.add(k)
        a={k:v for k,v in a.items() if k in keep}; b={k:v for k,v in b.items() if k in keep}
    elif mode=="dataset-type":
        for d in (a,b):
            for r in d.values(): r["set"]="ALL"
    o=S.boot(a,b,"isCorrect"); lo,hi=S.pct(o["dacc"]); one=S.pct(o["dacc"],5,95)[0]
    p=S.signflip_p(a,b,"isCorrect",n_perm=20000)
    tl,th=S.pct(o["cached"])
    print(f"{A} vs {B} [{mode:12s}] n={len(set(a)&set(b))} clusters={len(S.clusters(a,b))} dacc={100*sum(o['dacc'])/len(o['dacc']):+.1f} CI[{100*lo:+.1f},{100*hi:+.1f}] one-sided-lo={100*one:+.1f} signflip p={p:.4f} cached-ratio CI[{tl:.2f},{th:.2f}]")
for mode in ("as-reported","dedup-drop","dataset-type"):
    run("agent","agent-nopreview",S6,mode)
for mode in ("as-reported","dedup-drop","dataset-type"):
    run("code","agent",S6,mode)
