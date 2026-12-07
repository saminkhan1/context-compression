import sys,re,json; sys.path.insert(0, sys.argv[1]); from common import *
for d,gd in [('runs/p6','dev-needle'),('runs/p6b/k1','dev-needle-k1'),('runs/p6b/k0','dev-needle-k0')]:
    Q={q['id']:q for q in json.load(open(P+f'data/gen/{gd}/questions.json'))}
    G={r['id']:r for r in load(d+'/read-csv.graded.jsonl')}
    print('==',d)
    for r in loadgz(d+'/traces/read-csv.jsonl.gz'):
        q=Q[r['id']]; t=r['calls'][-1]['reasoning']; n=q['rows']
        nums=[int(x) for x in re.findall(r'(?m)^\s*(?:-\s*)?(?:[Rr]ow\s*|id\s*)?(\d{1,4})\b',t)]
        distinct=len(set(x for x in nums if 1<=x<=n))
        # position of first mention of each target id
        firsts=[]
        for mid in q['match_ids']:
            m=re.search(rf'(?<!\d){mid}(?!\d)',t); firsts.append(round(m.start()/max(1,len(t)),2) if m else None)
        g=G[r['id']]
        print(f"  {r['id'][-26:]:26s} n={n:4d} reas={reas(g):5d} per-row={reas(g)/n:5.2f} lines-enumerated(distinct row#)={distinct:4d} ({distinct/n:.0%})  target first-mention pos={firsts} ok={g['isCorrect']}")
