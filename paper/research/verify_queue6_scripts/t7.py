import sys; sys.path.insert(0, sys.argv[1]); from common import *
A={a:{r['id']:r for r in load(f'runs/choice/tiny/{a}.graded.jsonl')} for a in ['read-csv','agent','choice','choice-price']}
for a,d in A.items():
    rs=list(d.values())
    print(f'{a:12s} acc {acc(rs)} trunc {sum(r["truncated"] for r in rs)} choice {dict(collections.Counter(r.get("choice") for r in rs))} med out {med([outp(r) for r in rs])} med total {med([tot(r) for r in rs])} med reas {med([reas(r) for r in rs])}')
for a in ['choice','choice-price']:
    print(a,'tools_used patterns',collections.Counter(tuple(r.get('tools_used') or []) for r in A[a].values()))
    print(a,'acc by choice',{c:acc([r for r in A[a].values() if r['choice']==c]) for c in set(r['choice'] for r in A[a].values())})
    print(a,'choice by rows',collections.Counter((r['rows'],r['choice']) for r in A[a].values()))
    print(a,'choice by op',collections.Counter((r['op'],r['choice']) for r in A[a].values()))
ids=sorted(A['read-csv'])
co=collections.Counter(); ct=collections.Counter()
for i in ids:
    r,g=A['read-csv'][i],A['agent'][i]
    if r['isCorrect']!=g['isCorrect']:
        co['unequal correctness (read %s, agent %s)'%(r['isCorrect'],g['isCorrect'])]+=1; continue
    co['read cheaper' if outp(r)<outp(g) else 'agent cheaper' if outp(g)<outp(r) else 'tie']+=1
    ct['read cheaper' if tot(r)<tot(g) else 'agent cheaper' if tot(g)<tot(r) else 'tie']+=1
    print(f'  {i[-28:]:28s} ok={r["isCorrect"]} out read {outp(r):5d} agent {outp(g):5d} | total read {tot(r):6d} agent {tot(g):6d} | choice={A["choice"][i]["choice"]} price={A["choice-price"][i]["choice"]}')
print('output-token cheaper:',dict(co)); print('total-token cheaper:',dict(ct))
# does choice pick the cheaper option? 
for a in ['choice','choice-price']:
    good=0;n=0
    for i in ids:
        r,g=A['read-csv'][i],A['agent'][i]
        if r['isCorrect']!=g['isCorrect']: continue
        cheaper='read' if tot(r)<tot(g) else 'code'
        n+=1; good+= A[a][i]['choice']==cheaper
    print(a,'matched total-token-cheaper arm',good,'/',n)
