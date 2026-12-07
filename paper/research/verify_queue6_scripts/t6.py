import sys,math; sys.path.insert(0, sys.argv[1]); from common import *
J={r['id']:r for r in load('runs/format/read-json-compact.graded.jsonl')}
p3=load('runs/p3/read-csv.graded.jsonl')
print('p3 repeats',collections.Counter(r['repeat'] for r in p3), 'json repeats', collections.Counter(r['repeat'] for r in J.values()))
C={r['id']:r for r in p3 if r['repeat']==0}
ids=sorted(J); print('paired ids',sum(i in C for i in ids),'/',len(ids))
def stats(x):
    m=sum(x)/len(x); sd=math.sqrt(sum((v-m)**2 for v in x)/(len(x)-1)) if len(x)>1 else float('nan'); return m,sd,sd/math.sqrt(len(x))
rows=[]
for i in ids:
    j,c=J[i],C[i]; n=j['rows']
    rows.append((j['op'],i,reas(j),reas(c),(reas(j)-reas(c))/n,inp(j),inp(c),j['isCorrect'],c['isCorrect']))
for r in rows: print(f'  {r[0]:7s} {r[1][-22:]:22s} json_reas {r[2]:5d} csv_reas {r[3]:5d} diff/row {r[4]:+.2f}  in json {r[5]} csv {r[6]}  ok json {r[7]} csv {r[8]}')
for name,sel in [('non-lookup',lambda r:r[0]!='lookup'),('all',lambda r:True)]+[(o,(lambda o:lambda r:r[0]==o)(o)) for o in ['lookup','count','sum','max']]:
    x=[r[4] for r in rows if sel(r)]
    m,sd,se=stats(x); print(f'{name:10s} n={len(x)} mean diff/row {m:+.3f} sd {sd:.3f} SE {se:.3f}  median {med(x):+.3f}  #json>csv {sum(v>0 for v in x)}')
ij=[r[5] for r in rows]; ic=[r[6] for r in rows]
print('input tokens json median',med(ij),'csv median',med(ic),'ratio',round(med(ij)/med(ic),3), 'mean ratio', round(sum(a/b for a,b in zip(ij,ic))/len(ij),3))
print('acc json',acc(list(J.values())),'csv same ids',acc([C[i] for i in ids]))
# csv repeat variability, to compare: per-id sd of csv reasoning across repeats
by=collections.defaultdict(list)
for r in p3:
    if r['id'] in J: by[r['id']].append(reas(r)/r['rows'])
print('csv repeats per id:',collections.Counter(len(v) for v in by.values()))
sds=[stats(v)[1] for v in by.values() if len(v)>1 and J[list(by.keys())[0]]]
if sds: print('within-id sd of csv reasoning/row across repeats: median',round(med(sds),3))
