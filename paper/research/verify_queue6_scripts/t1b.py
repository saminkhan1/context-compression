import sys; sys.path.insert(0, sys.argv[1]); from common import *
def cls(r):
    a=r['actual']
    if r['truncated'] or a is None: return 'truncation'
    if '```' in a or a.strip()=='' or a.strip().lower() in ('unknown',): return 'non-answer'
    return 'wrong'
for a in ['read-csv','agent','agent-llm','slice-read']:
    rs=load(f'runs/oolong/{a}.graded.jsonl')
    for s in ['structured','hybrid','semantic']:
        m=[r for r in rs if r['sel']==s and not r['isCorrect']]
        c=collections.Counter(cls(r) for r in m)
        print(a,s,'misses',len(m),dict(c), 'execs of non-answers:',[r.get('executions') for r in m if cls(r)=='non-answer'])
