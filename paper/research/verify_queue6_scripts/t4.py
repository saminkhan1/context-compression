import sys; sys.path.insert(0, sys.argv[1]); from common import *
rs=load('runs/maj/read-csv.graded.jsonl')
print('n',len(rs),'trunc',sum(r['truncated'] for r in rs),'turns',collections.Counter(len(r['calls']) for r in rs))
sels=sorted(set(r['sel'] for r in rs), key=lambda s: float(s[1:]))
for n in [200,800]:
  for op in ['majority','maj-count']:
    for s in sels:
        c=[r for r in rs if r['rows']==n and r['op']==op and r['sel']==s]
        print(f'{n:4d} {op:9s} {s:6s} acc {acc(c)}  reasoning {[reas(r) for r in c]} median {med([reas(r) for r in c])}  trunc {sum(r["truncated"] for r in c)}')
    c=[r for r in rs if r['rows']==n and r['op']==op]
    print(f'{n:4d} {op:9s} ALL    acc {acc(c)} median reasoning {med([reas(r) for r in c])}')
# majority answers vs expected
print(collections.Counter((r['rows'],r['sel'],str(r['expected']),(r['actual'] or 'NONE')[:5]) for r in rs if r['op']=='majority'))
