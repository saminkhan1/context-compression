import json,re
def lead_list(a):
    m=re.match(r'\s*([\d\s,]+)',a); 
    return [int(x) for x in re.findall(r'\d+',m.group(1))] if m else []
for f,flt in [('runs/probes/zero-needle.jsonl',lambda r:r['rows'] in (200,800)),('runs/probes/zero-needle-iv.jsonl',lambda r:True)]:
    R=[r for r in map(json.loads,open(f)) if flt(r) and r['op']=='needle-ids']
    for n in (200,800):
        v=[r for r in R if r['rows']==n]
        ok=[lead_list(r['actual'])==r['expected'] for r in v]
        pref=[lead_list(r['actual'])[:5]==r['expected'] for r in v]
        print(f.split('/')[-1],n,'n',len(v),'strict',sum(r['isCorrect'] for r in v),'exact-leading-list',sum(ok),'gold-prefix',sum(pref))
    for r in R: print('   ',r['rows'],lead_list(r['actual']),r['expected'],r['finish'])
