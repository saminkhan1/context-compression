import json,collections,re
A=[json.loads(l) for l in open('runs/probes/zero-needle.jsonl')]
B=[json.loads(l) for l in open('runs/probes/zero-needle-iv.jsonl')]
A=[r for r in A if r['rows'] in (200,800)]
def key(r): return r['id'].replace('-k5-iv','')
for lab,R in [('pop',A),('iv',B)]:
    tot=sum(r['isCorrect'] for r in R); print(lab,'n',len(R),'correct',tot)
    for op in ['needle-count','needle-ids','needle-max','needle-sum']:
        v=[r for r in R if r['op']==op]
        ex=[]
        if op=='needle-ids':
            ex=[len(set(map(int,re.findall(r'\d+',r['actual'].split('?')[0]))) & set(r['expected'])) for r in v]
        print('  ',op,'n',len(v),'correct',sum(r['isCorrect'] for r in v),'by rows',{n:sum(r['isCorrect'] for r in v if r['rows']==n) for n in (200,800)}, 'ids overlap mean' if ex else '', (sum(ex)/len(ex)) if ex else '')
    cd=[r['delta'] for r in R if r['op']=='needle-count' and r['delta'] is not None]
    print('  count deltas',sorted(cd),'mean abs',sum(map(abs,cd))/len(cd))
# paired by id+sample
P={(key(r),r['sample']):r for r in A}
pairs=[(P[(key(b),b['sample'])],b) for b in B if (key(b),b['sample']) in P]
print('paired',len(pairs),'pop+iv-',sum(a['isCorrect'] and not b['isCorrect'] for a,b in pairs),'iv+pop-',sum(b['isCorrect'] and not a['isCorrect'] for a,b in pairs))
