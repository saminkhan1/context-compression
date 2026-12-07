import sys; sys.path.insert(0, sys.argv[1]); from common import *
for f in ['runs/p6/read-csv.graded.jsonl','runs/p6b/k0/read-csv.graded.jsonl','runs/p6b/k1/read-csv.graded.jsonl']:
    rs=load(f); print('\n==',f,'n',len(rs),'trunc',sum(r['truncated'] for r in rs),'matched',collections.Counter(r['matched'] for r in rs))
    allpr=[]
    for op in sorted(set(r['op'] for r in rs)):
        for n in sorted(set(r['rows'] for r in rs)):
            c=[r for r in rs if r['op']==op and r['rows']==n]
            if not c: continue
            pr=[round(reas(r)/n,2) for r in c]; allpr+= [(op,n,x) for x in pr]
            print(f'  {op:13s} {n:4d} acc {acc(c)} reasoning {[reas(r) for r in c]} per-row {pr} expected {[r["expected"] for r in c]}')
    print('  sorted per-row:', sorted(x for _,_,x in allpr))
