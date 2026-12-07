import json,collections
for f in ['runs/probes/zero-needle.jsonl','runs/probes/zero-needle-iv.jsonl']:
    R=[json.loads(l) for l in open(f)]
    print('==',f,len(R),'errors',sum('error' in r for r in R), 'ids sample',sorted({r['id'] for r in R})[:3])
    g=collections.defaultdict(list)
    for r in R:
        if 'error' in r: continue
        k=r['id'].split(':')[0]; kk='k5' if not ('-k' in k) else k.split('-k')[1].split('-')[0]
        g[(kk,r['op'],r['rows'])].append(r)
    for key in sorted(g):
        v=g[key]
        print(key,'n',len(v),'correct',sum(r['isCorrect'] for r in v),'answers',dict(collections.Counter(r['actual'][:12] for r in v)), 'gold',sorted({str(r['expected'])[:12] for r in v}))
