import json,collections,glob,os
R=[json.loads(l) for l in open('runs/probes/truncate.jsonl')]
print('n',len(R),'errors',sum('error' in r for r in R)); R=[r for r in R if 'error' not in r]
print('finish',collections.Counter(r['finish'] for r in R))
fr=sorted({r['frac'] for r in R}); print('fracs',fr,'rows',sorted({r['rows'] for r in R}),'ops',sorted({r['op'] for r in R}))
g=collections.defaultdict(list)
for r in R: g[(r['op'],r['rows'],r['frac'])].append(r)
# dup check
print('dups',sum(v for v in collections.Counter((r['id'],r['frac']) for r in R).values() if v>1))
# original accuracy from p3 read-csv
def load(f): return {r['id']:r for r in map(json.loads,open(f)) if r['repeat']==0}
src={}
for f in glob.glob('runs/*/read-csv.graded.jsonl'):
    for i,r in load(f).items(): src.setdefault(i,[]).append((f,r['isCorrect']))
ids={r['id'] for r in R}
print('trace sources for truncate ids:',collections.Counter(tuple(sorted(x[0] for x in src.get(i,[]))) for i in ids))
P3=load('runs/p3/read-csv.graded.jsonl')
print(f"{'op':8s}{'rows':>6s} "+' '.join(f'f={f:<5}' for f in fr)+'  orig(p3 rep0)')
for op in sorted({r['op'] for r in R}):
    for n in sorted({r['rows'] for r in R}):
        cells=[]; 
        for f in fr:
            v=g.get((op,n,f),[]); cells.append(f"{sum(r['isCorrect'] for r in v)}/{len(v)}".ljust(7))
        ids_=sorted({r['id'] for r in R if r['op']==op and r['rows']==n})
        orig=[P3[i]['isCorrect'] for i in ids_ if i in P3]
        print(f"{op:8s}{n:>6d} "+' '.join(cells)+f"  {sum(orig)}/{len(orig)}")
# f=1 vs original per item
f1={r['id']:r for r in R if r['frac']==1.0}
agree=[(P3[i]['isCorrect'],f1[i]['isCorrect']) for i in f1 if i in P3]
print('f=1 vs original paired: both',sum(a and b for a,b in agree),'orig only',sum(a and not b for a,b in agree),'f1 only',sum(b and not a for a,b in agree),'neither',sum(not a and not b for a,b in agree),'n',len(agree))
for i in sorted(f1):
    if i in P3 and P3[i]['isCorrect']!=f1[i]['isCorrect']:
        print('  mismatch',i,'orig',repr(P3[i]['actual']),'trunc?',P3[i]['truncated'],'f1',repr(f1[i]['actual'][:40]),'exp',f1[i]['expected'],'prefix/trace chars',f1[i]['prefix_chars'],f1[i]['trace_chars'])
