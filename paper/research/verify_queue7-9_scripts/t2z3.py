import json,collections,re
def first_ok(r):
    nums=[float(x.replace(',','')) for x in re.findall(r'-?\d[\d,]*\.?\d*',r['actual'])] if r['op']!='needle-ids' else [float(x) for x in re.findall(r'\d+',r['actual'])]
    g=r['expected']
    if isinstance(g,list): return nums[:len(g)]==[float(x) for x in g]
    if isinstance(g,str): return r['actual'].strip().lower().startswith(g)
    return bool(nums) and abs(nums[0]-float(g))<1e-6
for f,flt in [('runs/probes/zero-needle.jsonl',lambda r:r['rows'] in (200,800)),('runs/probes/zero-needle-iv.jsonl',lambda r:True),('runs/probes/zero-needle.jsonl',lambda r:True)]:
    R=[json.loads(l) for l in open(f)]; R=[r for r in R if flt(r)]
    print(f,len(R),'strict',sum(r['isCorrect'] for r in R),'first-answer-correct',sum(first_ok(r) for r in R),'finish',dict(collections.Counter(r['finish'] for r in R)))
    for op in ['needle-count','needle-ids','needle-max','needle-sum']:
        for n in sorted({r['rows'] for r in R}):
            v=[r for r in R if r['op']==op and r['rows']==n]
            print('   ',op,n,'n',len(v),'strict',sum(r['isCorrect'] for r in v),'first-ok',sum(first_ok(r) for r in v))
