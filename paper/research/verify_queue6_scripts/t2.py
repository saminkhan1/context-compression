import sys; sys.path.insert(0, sys.argv[1]); from common import *
for f in ['zero-p3','zero-needle','zero-maj']:
    rs=load(f'runs/probes/{f}.jsonl')
    print(f'\n== {f} n={len(rs)} finish={dict(collections.Counter(r["finish"] for r in rs))} errors={sum(1 for r in rs if "error" in r)}')
    keyf=(lambda r:(r['op'],r['rows'],r['margin'])) if f=='zero-maj' else (lambda r:(r['op'],r['rows'],r.get('matched') if f=='zero-needle' else None))
    g=collections.defaultdict(list)
    for r in rs: g[keyf(r)].append(r)
    for k in sorted(g, key=lambda k: tuple(str(x) for x in k)):
        c=g[k]; s=[r for r in c if r['finish']=='stop']
        nq=len(set(r['id'] for r in c))
        print(f'  {str(k):40s} nq={nq} all {acc(c):6s} stop-only {acc(s) if s else "0/0":6s} len={len(c)-len(s)}')
    # per op aggregate
    g2=collections.defaultdict(list)
    for r in rs: g2[(r['op'],r['rows'])].append(r)
    print('  -- by op x rows')
    for k in sorted(g2):
        c=g2[k]; s=[r for r in c if r['finish']=='stop']
        print(f'  {str(k):30s} all {acc(c):7s} stop-only {acc(s) if s else "0/0":7s}')
    L=[r for r in rs if r['finish']=='length']
    print('  sample length outputs:')
    for r in L[:6]: print('    ', r['op'], r['rows'], 'exp',r['expected'], repr(r['actual'][:160]))
