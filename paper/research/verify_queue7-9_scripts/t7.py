import json,ast,statistics as st,itertools,collections
def calls(r): return r['calls'] if isinstance(r['calls'],list) else ast.literal_eval(r['calls'])
def tot(r): return sum((c.get('input') or 0)+(c.get('output') or 0) for c in calls(r))
for f in ['runs/oolong/read-csv.graded.jsonl','runs/oolong/agent-final.graded.jsonl','runs/oolong-llmfix/agent-llm.graded.jsonl','runs/oolong/slice-read.graded.jsonl']:
    S=[r for r in map(json.loads,open(f)) if r['sel']=='semantic']
    print(f,'median total tokens (in+out, incl sub)',st.median(tot(r) for r in S),'max',max(tot(r) for r in S),'budget_noted',sum(bool(r.get('budget_noted')) for r in S))
# realdev 41/43?
R=[json.loads(l) for l in open('runs/realdev/read-csv.graded.jsonl')]
print('realdev isCorrect',sum(r['isCorrect'] for r in R),'lenient',sum(r['isCorrectLenient'] for r in R))
def reas(r): return sum(c.get('reasoning') or 0 for c in r['calls'])
sc=[r for r in R if r['op']!='lookup']
print('scans',len(sc),'R/N in [3,12]',sum(3<=reas(r)/r['rows']<=12 for r in sc))
print('sum R/N sweep runs',sorted(round(reas(r)/r['rows'],1) for r in sc if r['op']=='sum'))
# sign flip with per-table mean
def load(f): return {r['id']:r for r in map(json.loads,open(f)) if r['repeat']==0}
P=[]
for k,fi,fp,suf in [('k5','runs/p6iv/k5/read-csv.graded.jsonl','runs/p6/read-csv.graded.jsonl','-k5-iv'),('k1','runs/p6iv/k1/read-csv.graded.jsonl','runs/p6b/k1/read-csv.graded.jsonl','-iv'),('k0','runs/p6iv/k0/read-csv.graded.jsonl','runs/p6b/k0/read-csv.graded.jsonl','-iv')]:
    I=load(fi);Pp=load(fp)
    for i,r in I.items():
        t,op=i.split(':'); P.append((k,r,Pp[t[:-len(suf)]+':'+op]))
T=collections.defaultdict(list)
for k,a,b in P: T[(k,b['id'].split(':')[0])].append((reas(a)/a['rows']>2.5)-(reas(b)/b['rows']>2.5))
d=[sum(v)/len(v) for v in T.values()]; obs=sum(d)
ge=sum(sum(s*x for s,x in zip(sg,d))>=obs-1e-12 for sg in itertools.product([1,-1],repeat=len(d)))
print('mean-stat signflip: mean',round(obs/len(d),3),'one-sided p',ge/2**len(d))
# median of paired ratios
for k in ['k5','k1','k0']:
    v=[reas(a)/reas(b) for kk,a,b in P if kk==k]; print(k,'median paired ratio',round(st.median(v),2),'ratio of medians',round(st.median(reas(a) for kk,a,b in P if kk==k)/st.median(reas(b) for kk,a,b in P if kk==k),2))
import math
for k in ['k5','k1','k0']:
    pr=[(a,b) for kk,a,b in P if kk==k]
    rn=lambda r: reas(r)/r['rows']
    print(k,'ratio of median R/N',round(st.median(rn(a) for a,b in pr)/st.median(rn(b) for a,b in pr),2),
          'geo-mean ratio',round(math.exp(st.mean(math.log(reas(a)/reas(b)) for a,b in pr)),2),
          'mean ratio',round(st.mean(reas(a)/reas(b) for a,b in pr),2),
          'sum ratio',round(sum(reas(a) for a,b in pr)/sum(reas(b) for a,b in pr),2))
