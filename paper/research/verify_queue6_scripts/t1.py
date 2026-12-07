import sys; sys.path.insert(0, sys.argv[1]); from common import *
import re
arms=['read-csv','agent','agent-llm','slice-read']
D={a:load(f'runs/oolong/{a}.graded.jsonl') for a in arms}
print('ids identical across arms:', all(sorted(r['id'] for r in D[a])==sorted(r['id'] for r in D['read-csv']) for a in arms))
for a in arms:
    rs=D[a]
    print(f'\n== {a} overall {acc(rs)}  errors={sum(1 for r in rs if r.get("error"))} truncated={sum(1 for r in rs if r.get("truncated"))}')
    for s in ['structured','hybrid','semantic']:
        c=[r for r in rs if r['sel']==s]
        print(f'  {s:10s} acc {acc(c):6s} median total tok (incl sub) {med([tot(r) for r in c])}  (excl sub) {med([tot(r,False) for r in c])}  med output {med([outp(r) for r in c])}')
    print(f'  ALL median total {med([tot(r) for r in rs])}')
# agent-llm usage of llm
rs=D['agent-llm']
nsub=[sum(1 for c in r['calls'] if c.get('sub')) for r in rs]
imp=[bool(re.search(r'from llm import|import llm|ask_many\(|\bask\(', r.get('transcript') or '')) for r in rs]
print('\nagent-llm: runs with >=1 sub call:', sum(1 for n in nsub if n>0), '/', len(rs), ' sub-call counts:', [n for n in nsub if n])
print('agent-llm: transcript mentions llm import/ask:', sum(imp))
for r,n,i in zip(rs,nsub,imp):
    if n or i: print('   ', r['id'], r['sel'], 'subcalls',n,'imp',i,'correct',r['isCorrect'], 'tot',tot(r),'exclsub',tot(r,False))
# misc fields
for a in ['agent','agent-llm']:
    rs=D[a]
    print(a,'code_as_final',sum(1 for r in rs if r.get('code_as_final')),'hit_limit',sum(1 for r in rs if r.get('hit_limit')),'execs dist',collections.Counter(r.get('executions') for r in rs))
