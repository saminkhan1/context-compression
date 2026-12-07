import sys,re,json; sys.path.insert(0, sys.argv[1]); from common import *
# classify recall-first vs found-during-scan for k=5 needle traces (p6)
Q={q['id']:q for q in json.load(open(P+'data/gen/dev-needle/questions.json'))}
G={r['id']:r for r in load('runs/p6/read-csv.graded.jsonl')}
tab=collections.Counter(); rows=[]
for r in loadgz('runs/p6/traces/read-csv.jsonl.gz'):
    q=Q[r['id']]; t=r['calls'][-1]['reasoning']; n=q['rows']
    pos=[];rel=[]
    for mid in q['match_ids']:
        m=re.search(rf'(?<!\d){mid}(?!\d)',t)
        if m: pos.append(m.start()/len(t)); rel.append(mid/n)
    span_pos=max(pos)-min(pos); span_id=max(rel)-min(rel)
    ratio=span_pos/span_id if span_id else 0
    # also: does it open with listing (first target mention before first "1 " enumeration line)?
    e=re.search(r'(?m)^\s*(?:[Rr]ow\s*)?1\b[ ,:;]',t)
    first_target=min(pos)
    first_enum=e.start()/len(t) if e else None
    sweep=reas(G[r['id']])/n>1
    cls='recall-first' if ratio<0.35 else ('found-in-scan' if ratio>0.6 else 'mixed')
    tab[(n,cls,'sweep' if sweep else 'nosweep')]+=1
    rows.append((n,q['op'],r['id'][-22:],round(ratio,2),round(first_target,2),None if first_enum is None else round(first_enum,2),sweep,cls))
for x in sorted(rows): print(x)
for k in sorted(tab): print(k,tab[k])
