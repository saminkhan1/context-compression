import json,re,ast
for f,tag in [('runs/oolong/agent-final.graded.jsonl','agent-final'),('runs/oolong-llmfix/agent-llm.graded.jsonl','llmfix')]:
  print('==',tag)
  for r in map(json.loads,open(f)):
    if r['sel']!='semantic': continue
    t=r.get('transcript') or ''
    segs=re.split(r'\n\n\[(your reply|execution output)\]\n',t)
    seen=set(); trunc=0; nout=0
    for k in range(1,len(segs),2):
        if segs[k]=='execution output':
            nout+=1; o=segs[k+1]
            if '...[truncated]' in o: trunc+=1
            for m in re.finditer(r'(?m)^\s*(\d{1,4})\s*[|\t ]\s*(?:\'|"|\||[A-Za-z0-9]{0,6}\s)?',o):
                i=int(m.group(1))
                if i<r['rows']: seen.add(i)
    calls=r['calls'] if isinstance(r['calls'],list) else ast.literal_eval(r['calls'])
    main=[c for c in calls if not c.get('sub')]
    print(r['id'].split(':')[0][7:], r['id'].split(':')[1], 'rows',r['rows'],'outputs',nout,'truncated outputs',trunc,'distinct row idx printed',len(seen),f"({len(seen)/r['rows']:.0%})",'last-call reasoning',main[-1].get('reasoning'),'ans',repr(str(r['actual'])[:20]),'gold',r['expected'])
