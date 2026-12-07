import json,collections,statistics as st
def reas(r): return sum(c.get('reasoning') or 0 for c in r['calls'])
R=[json.loads(l) for l in open('runs/realdev/read-csv.graded.jsonl')]
P=[r for r in map(json.loads,open('runs/p3/read-csv.graded.jsonl')) if r['repeat']==0 and r['rows']==400]
pred={}
for op in ['count','sum','max']:
    v=[reas(r)/r['rows'] for r in P if r['op']==op]; pred[op]=('rate',st.median(v),len(v))
v=[reas(r) for r in P if r['op']=='lookup']; pred['lookup']=('const',st.median(v),len(v))
print('p3 rows=400 predictors:',pred)
print('p3 400 accuracy by op:',{op:f"{sum(r['isCorrect'] for r in P if r['op']==op)}/{sum(r['op']==op for r in P)}" for op in ['count','sum','max','lookup']})
print('\nrealdev: n',len(R),'acc',sum(r['isCorrect'] for r in R))
w15=w2=0; cells=0
for thr in (1.0,2.5,3.5):
    print('sweep thr',thr,'overall',sum(reas(r)/r['rows']>thr for r in R),'/',len(R))
print(f"{'op':7s}{'N':>5s} {'n':>3s} acc  medReas  sweep2.5  pred     ratio(obs/pred)")
for op in ['count','sum','max','lookup']:
    for n in (200,800):
        v=[r for r in R if r['op']==op and r['rows']==n]
        m=st.median(reas(r) for r in v)
        kind,val,_=pred[op]; p=val*n if kind=='rate' else val
        ratio=m/p; f=max(ratio,1/ratio); cells+=1; w15+=f<=1.5; w2+=f<=2
        print(f"{op:7s}{n:5d} {len(v):3d} {sum(r['isCorrect'] for r in v)}/{len(v)}  {m:7.0f}  {sum(reas(r)/r['rows']>2.5 for r in v)}/{len(v)}   {p:7.0f}  {ratio:.2f}  reas={sorted(reas(r) for r in v)}")
print('cells within x1.5:',w15,'/',cells,' within x2:',w2,'/',cells)
# tables
print('tables',sorted({r['table'] for r in R}))
for r in R:
    if not r['isCorrect']: print('wrong',r['id'],'exp',r['expected'],'act',repr(r['actual'])[:30],'reas',reas(r))
