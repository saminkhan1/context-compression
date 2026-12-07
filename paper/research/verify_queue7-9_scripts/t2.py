import json,itertools,statistics as st,collections
def load(f): return {r['id']:r for r in map(json.loads,open(f)) if r['repeat']==0}
def reas(r): return sum(c.get('reasoning') or 0 for c in r['calls'])
sets=[('k5','runs/p6iv/k5/read-csv.graded.jsonl','runs/p6/read-csv.graded.jsonl','-k5-iv',''),
      ('k1','runs/p6iv/k1/read-csv.graded.jsonl','runs/p6b/k1/read-csv.graded.jsonl','-iv',''),
      ('k0','runs/p6iv/k0/read-csv.graded.jsonl','runs/p6b/k0/read-csv.graded.jsonl','-iv','')]
P=[]
for k,fi,fp,suf,_ in sets:
    I=load(fi); Pp=load(fp)
    for i,r in I.items():
        t,op=i.split(':'); bid=t[:-len(suf)]+':'+op
        assert bid in Pp, (i,bid)
        P.append((k,r,Pp[bid]))
print('pairs',len(P),collections.Counter(p[0] for p in P))
def table(r): return r['table'] if 'table' in r else r['id'].split(':')[0]
for thr in (1.0,2.5,3.5):
    print(f'\n=== sweep threshold {thr}')
    groups=collections.defaultdict(list)
    for k,a,b in P:
        groups[(k,)].append((a,b)); groups[(k,a['rows'])].append((a,b)); groups[('all',)].append((a,b))
        groups[(k,a['op'])].append((a,b))
    for g in sorted(groups,key=str):
        v=groups[g]; n=len(v)
        sw=lambda r: reas(r)/r['rows']>thr
        ai=sum(a['isCorrect'] for a,b in v); ap=sum(b['isCorrect'] for a,b in v)
        si=sum(sw(a) for a,b in v); sp=sum(sw(b) for a,b in v)
        d10=sum(sw(a) and not sw(b) for a,b in v); d01=sum(sw(b) and not sw(a) for a,b in v)
        c10=sum(a['isCorrect'] and not b['isCorrect'] for a,b in v); c01=sum(b['isCorrect'] and not a['isCorrect'] for a,b in v)
        mi=st.median(reas(a) for a,b in v); mp=st.median(reas(b) for a,b in v)
        print(g,'n',n,'acc iv/pop',ai,ap,'acc disc iv+/pop+',c10,c01,'| sweep iv/pop',si,sp,'disc ivOnly/popOnly',d10,d01,'| med reas iv/pop',mi,mp)
# cluster sign-flip test: per table, mean(sweep_iv - sweep_pop)
def signflip(v,thr):
    T=collections.defaultdict(list)
    for k,a,b in v: T[(k,table(b))].append((reas(a)/a['rows']>thr)-(reas(b)/b['rows']>thr))
    d=[sum(x) for x in T.values()]  # sum per cluster
    obs=sum(d); cnt=0; tot=0; ge=0
    for s in itertools.product([1,-1],repeat=len(d)):
        val=sum(si*di for si,di in zip(s,d)); tot+=1
        if abs(val)>=abs(obs)-1e-9: cnt+=1
        if val>=obs-1e-9: ge+=1
    return len(d),d,obs,cnt/tot,ge/tot
for thr in (1.0,2.5,3.5):
    for lab,v in [('all',P),('k0',[p for p in P if p[0]=='k0']),('k5',[p for p in P if p[0]=='k5']),('k1',[p for p in P if p[0]=='k1'])]:
        n,d,obs,p2,p1=signflip(v,thr)
        print(f'signflip thr={thr} {lab}: clusters={n} per-cluster sums={d} obs={obs} two-sided p={p2:.4f} one-sided(iv>pop) p={p1:.4f}')
# continuous reasoning
print()
for k,a,b in sorted(P,key=lambda p:(p[0],p[1]['id'])):
    print(k,a['id'],'iv',reas(a),round(reas(a)/a['rows'],2),a['isCorrect'],repr(a['actual'])[:20],'| pop',reas(b),round(reas(b)/b['rows'],2),b['isCorrect'],repr(b['actual'])[:20])
