import sys,re; sys.path.insert(0, sys.argv[1]); from common import *
sys.path.insert(0,P); import gen
def lead(a):
    m=re.match(r'\s*([\-\d,\.\s]*\d)',a)
    return m.group(1).strip().rstrip(',') if m else None
for f in ['zero-p3','zero-needle','zero-maj']:
    rs=load(f'runs/probes/{f}.jsonl')
    L=[r for r in rs if r['finish']=='length']
    reasoning=sum(1 for r in L if re.search(r'\b(need|Need|Let\'s|let\'s|scan|compute|count)\b',r['actual']))
    lc=collections.Counter()
    for r in L:
        ld=lead(r['actual'])
        ok = ld is not None and gen.grade({'actual':ld,'expected':r['expected']})
        lc[(r['op'],r['rows'],'lead-correct' if ok else ('lead-num' if ld else 'no-lead'))]+=1
    print(f,'length n=',len(L),'with reasoning-like words:',reasoning)
    for k in sorted(lc): print('   ',k,lc[k])
# majority answer bias
rs=load('runs/probes/zero-maj.jsonl')
c=collections.Counter((r['rows'],r['margin'],str(r['expected']),r['actual'].strip().lower()[:5]) for r in rs if r['op']=='majority')
for k in sorted(c): print('maj',k,c[k])
# count stop deltas
for f in ['zero-p3','zero-needle']:
    rs=load(f'runs/probes/{f}.jsonl')
    for op in ['count','needle-count','count2']:
        d=[r['delta'] for r in rs if r['op']==op and r['finish']=='stop' and r['delta'] is not None]
        if d: print(f,op,'n',len(d),'median delta',med(d),'mean',round(sum(d)/len(d),1))
