import sys; sys.path.insert(0, sys.argv[1]); from common import *
rs=load('runs/probes/surgery.jsonl')
print('n',len(rs),'ids',len(set(r['id'] for r in rs)),'cont_finish',collections.Counter(r['cont_finish'] for r in rs))
for n in sorted(set(r['rows'] for r in rs)):
  for c in ['control','corrupt']:
    x=[r for r in rs if r['rows']==n and r['cond']==c]
    print(f'{n:4d} {c:8s} correct {acc(x)} deltas {collections.Counter(r["delta"] for r in x)} mentions_line {sum(r["mentions_line"] for r in x)}')
for r in rs:
    print(f"  {r['id'][-22:]:22s} {r['cond']:8s} rep{r['rep']} exp {r['expected']} act {r['actual']!r:8s} d={r['delta']} orig={r['orig_line']!r} bad={r['bad_line']!r} cont_chars={r['cont_chars']} stated={r['total_stated_before_cut']}")
# surgery2 too, briefly
r2=load('runs/probes/surgery2.jsonl'); print('surgery2 keys',sorted(r2[0].keys()))
for n in sorted(set(r['rows'] for r in r2)):
  for c in sorted(set(r['cond'] for r in r2)):
    x=[r for r in r2 if r['rows']==n and r['cond']==c]
    if x: print('surgery2',n,c,acc(x),collections.Counter(r['delta'] for r in x))
