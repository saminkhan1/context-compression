import json,collections,sys
for fn in ['runs/probes/surgery.jsonl','runs/probes/surgery2.jsonl']:
    R=[json.loads(l) for l in open(fn)]
    print('==',fn,len(R),'errors',sum('error' in r for r in R))
    R=[r for r in R if 'error' not in r]
    g=collections.defaultdict(list)
    for r in R: g[(r['cond'],r['rows'])].append(r)
    for k in sorted(g):
        v=g[k]; c=collections.Counter(r['delta'] for r in v)
        print(k,'n',len(v),'correct',sum(r['isCorrect'] for r in v),'deltas',dict(c),'finish',dict(collections.Counter(r['cont_finish'] for r in v)),'ids',len({r['id'] for r in v}))
    # per trace
    print('per id corrupt:')
    for i in sorted({r['id'] for r in R}):
        cc=[r for r in R if r['id']==i and r['cond']=='corrupt']
        ct=[r for r in R if r['id']==i and r['cond']=='control']
        yes=' yes' in cc[0]['bad_line'].lower() or 'yes' in cc[0]['bad_line'].lower().split() if cc else None
        print(' ',i,cc[0]['rows'] if cc else '', 'ctl',[r['delta'] for r in ct],'cor',[r['delta'] for r in cc],'| orig:',cc[0]['orig_line'][:80] if cc else '','| bad:',cc[0]['bad_line'][:80] if cc else '')
