import sys,json,re; sys.path.insert(0, sys.argv[1]); from common import *
Q=json.load(open(P+'data/gen/dev-p3/questions.json'))
Z=load('runs/probes/zero-p3.jsonl')
for q in Q:
    if q['op']!='max' or q['rows']!=400: continue
    t=json.load(open(P+f"data/gen/dev-p3/tables/{q['table']}.json"))
    rows=t if isinstance(t,list) else t.get('rows') or list(t.values())[0]
    m=re.match(r'What is the highest (\S+) among \S+ with (\S+) equal to (\S+)\?',q['prompt']); num,col,val=m.groups()
    vals=sorted((r[num] for r in rows),reverse=True)
    filt=max(r[num] for r in rows if str(r[col])==val)
    rank=vals.index(q['gold'])+1
    top5=vals[:5]
    owners=[(r[col]) for r in sorted(rows,key=lambda r:-r[num])[:5]]
    z=[r for r in Z if r['id']==q['id']]
    print(f"{q['id']:22s} gold {q['gold']} (recomputed {filt}) global rank {rank}/{len(rows)} in top5={rank<=5} top1={rank==1}; top5 {top5}; top5 {col}s {owners}; zero-think {sum(r['isCorrect'] for r in z)}/{len(z)} answers {[r['actual'] for r in z]}")
