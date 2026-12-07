import json,re
A={(r['id'],r['cond']):r for r in map(json.loads,open('runs/probes/surgery.jsonl'))}
B={(r['id'],r['cond']):r for r in map(json.loads,open('runs/probes/surgery2.jsonl'))}
for k in sorted(A):
    a,b=A[k],B[k]
    print(k[0][4:],k[1][:4],'cut',a['cut_chars'],b['cut_chars'],'cont',a['cont_chars'],b['cont_chars'],'ment',a['mentions_line'],b['mentions_line'],'st',a['total_stated_before_cut'],b['total_stated_before_cut'],'d',a['delta'],b['delta'],'ans',a['actual'],b['actual'],'exp',a['expected'])
