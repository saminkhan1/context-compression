import json,ast,collections
def reas(r): return sum(c.get('reasoning') or 0 for c in (r['calls'] if isinstance(r['calls'],list) else ast.literal_eval(r['calls'])) if not c.get('sub'))
src={'P3':['runs/p3/read-csv.graded.jsonl'],'REALDEV':['runs/realdev/read-csv.graded.jsonl'],'P6':['runs/p6/read-csv.graded.jsonl'],
     'IV':['runs/p6iv/k5/read-csv.graded.jsonl','runs/p6iv/k1/read-csv.graded.jsonl','runs/p6iv/k0/read-csv.graded.jsonl'],
     'P6b':['runs/p6b/k1/read-csv.graded.jsonl','runs/p6b/k0/read-csv.graded.jsonl']}
gap=[]
cells=collections.defaultdict(list)
for s,fs in src.items():
    for f in fs:
        for r in map(json.loads,open(f)):
            if r['rows']<200: continue
            x=reas(r)/r['rows']
            if 1.62<x<3.19: gap.append((s,r['id'],round(x,2)))
            if x>2.5: cells[(s,f.split('/')[-2] if s in('IV','P6b') else '',r['op'],r['rows'])].append(x)
print('runs at N>=200 with R/N strictly inside (1.62,3.19):',len(gap)); [print('  ',g) for g in gap]
ok=[k for k,v in cells.items() if len(v)>=2 and max(v)/min(v)<=3]; n=[k for k,v in cells.items() if len(v)>=2]
print('sweep-component cells (n>=2 sweeps) max/min<=3:',len(ok),'/',len(n), ' (excluding P6b:',sum(1 for k in ok if k[0]!='P6b'),'/',sum(1 for k in n if k[0]!='P6b'),')')
for k in sorted(n): v=cells[k]; print('  ',k,len(v),round(max(v)/min(v),2))
# LLMFIX throughput
R=[json.loads(l) for l in open('runs/oolong-llmfix/agent-llm.jsonl')]
out=sum(c.get('output') or 0 for r in R for c in (r['calls'] if isinstance(r['calls'],list) else ast.literal_eval(r['calls'])))
print('LLMFIX runs',len(R),'output tokens incl sub',out,'over 14:04-15:19 (4500 s) =',round(out/4500,1),'tok/s')
