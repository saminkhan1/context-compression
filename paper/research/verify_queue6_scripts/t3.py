import sys; sys.path.insert(0, sys.argv[1]); from common import *
rs=load('runs/probes/truncate.jsonl')
print('n',len(rs),'finish',collections.Counter(r['finish'] for r in rs), 'errors',sum('error' in r for r in rs))
ops=sorted(set(r['op'] for r in rs)); rows=sorted(set(r['rows'] for r in rs)); fr=sorted(set(r['frac'] for r in rs))
print('op rows | '+' '.join(f'f={f}' for f in fr))
for o in ops:
    for n in rows:
        c=[r for r in rs if r['op']==o and r['rows']==n]
        if not c: continue
        print(f'{o:7s} {n:4d} | '+'  '.join(acc([r for r in c if r['frac']==f]) for f in fr), ' len-finish:',sum(r['finish']=='length' for r in c))
# compare frac=1 to the original read-csv run correctness
p3=load('runs/p3/read-csv.graded.jsonl'); P3={r['id']:r for r in p3 if r['repeat']==0}
ids=set(r['id'] for r in rs)
print('ids in p3 rep0:',sum(i in P3 for i in ids),'/',len(ids))
agree=[(r['isCorrect'],P3[r['id']]['isCorrect']) for r in rs if r['frac']==1.0 and r['id'] in P3]
print('frac=1 vs original run correctness (trunc,orig):',collections.Counter(agree))
print('orig acc on these ids by op/rows:')
for o in ops:
  for n in rows:
    c=[P3[i] for i in ids if i in P3 and P3[i]['op']==o and P3[i]['rows']==n]
    if c: print('  ',o,n,acc(c))
