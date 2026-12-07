import json,sys,random,collections,itertools
sys.path.insert(0,__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),"..","..","bench"))
import study_stats as S
S6=[f"{r}-{s}" for r in ("large","small") for s in ("9001","9002","9003")]
def pair(A,B,sets):
    a,b={},{}
    for s in sets:
        a.update({f"{s}:{i}":r for i,r in S.load(s,A).items()}); b.update({f"{s}:{i}":r for i,r in S.load(s,B).items()})
    return a,b
# exact cluster sign-flip (enumerate when <=16 clusters)
def cluster_d(a,b,shift=0.0):
    by=S.clusters(a,b); return [sum(a[i]["isCorrect"]-b[i]["isCorrect"] for i in v)/len(v)+shift for v in by.values()]
def exact_signflip(d,two=True):
    obs=sum(d)/len(d); n=len(d); hits=0; tot=0
    for signs in itertools.product((1,-1),repeat=n):
        m=sum(s*x for s,x in zip(signs,d))/n; tot+=1
        hits+= (abs(m)>=abs(obs)-1e-12) if two else (m>=obs-1e-12)
    return hits/tot
a,b=pair("agent","toon",["large-9001"]); d=cluster_d(a,b)
print("H1 cluster diffs:",[round(x,3) for x in d]," exact two-sided p=",exact_signflip(d))
p_H1=S.signflip_p(a,b,"isCorrect",n_perm=100000)
a,b=pair("agent","agent-nopreview",S6); p_H2b=S.signflip_p(a,b,"isCorrect",n_perm=100000)
# H3 non-inferiority: one-sided test of H0 diff<=-3pp via shifted sign-flip (Monte Carlo)
d=cluster_d(a,b,shift=0.03); rnd=random.Random(3); obs=sum(d)/len(d)
p_H3=(sum((sum(x*rnd.choice((-1,1)) for x in d)/len(d))>=obs-1e-12 for _ in range(100000))+1)/100001
a,b=pair("agent","agent-nopreview",["databench-test"]); p_H4=S.signflip_p(a,b,"isCorrect",n_perm=100000)
ps={"H1 acc":p_H1,"H2b acc":p_H2b,"H3 non-inf":p_H3,"H4 acc":p_H4}
print("raw p:",{k:round(v,5) for k,v in ps.items()})
m=len(ps); order=sorted(ps,key=ps.get); stop=False
for k,name in enumerate(order):
    thr=0.05/(m-k); rej=(not stop) and ps[name]<=thr
    if not rej: stop=True
    print(f"  Holm step {k+1}: {name:11s} p={ps[name]:.5f} threshold={thr:.4f} -> {'reject H0' if rej else 'NOT rejected'}")
# DataBench table vs agent with 6 clusters exact
a,b=pair("agent","table",["databench-test"]); d=cluster_d(a,b); print("DataBench table clusters:",[round(x,3) for x in d],"exact p=",exact_signflip(d),"(min possible",2/2**len(d),")")
a,b=pair("agent","toon-think",["small-9001"]); d=cluster_d(a,b); print("agent vs toon-think clusters:",[round(x,3) for x in d])
# Run-to-run variance from github replicates
print("\nGitHub replicate test-retest (identical prompts):")
for arm,sets in [("agent",S6),("agent-nopreview",S6),("code",S6),("code-namesonly",S6),("toon",["small-9001","small-9002","small-9003","large-9001"])]:
    reps=[]
    for s in sets:
        rs={i:r for i,r in S.load(s,arm).items() if r["dataset"]=="github"}
        reps.append(rs)
    ids=sorted(set.intersection(*[set(r) for r in reps]))
    accs=[sum(r[i]["isCorrect"] for i in ids) for r in reps]
    unstable=sum(1 for i in ids if len({r[i]["isCorrect"] for r in reps})>1)
    ans_unstable=sum(1 for i in ids if len({str(r[i]["actual"]).strip() for r in reps})>1)
    print(f"  {arm:16s} reps={len(reps)} correct per rep={accs} items with any correctness flip={unstable}/{len(ids)} items with any answer-string change={ans_unstable}/{len(ids)}")
