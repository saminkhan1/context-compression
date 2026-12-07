import json,re,collections
PH=['more common than','less common than','same frequency as']
def norm(s): return re.sub(r'\s+',' ',re.sub(r'[\'"`.*:]','',str(s).strip().lower())).strip()
def atype(r):
    op=r['op'].split(':')[1]
    return 'numeric' if op.startswith('NUMERIC') else ('comparison' if op=='RELATIVE_FREQ' else 'label')
def nonanswer(a):
    a=str(a)
    return a is None or a=='None' or '```' in a or 'import ' in a or len(a)>60
def score(r):
    a=r['actual']; g=r['expected']; t=atype(r)
    if a is None or nonanswer(a): return 0.0, False
    if t=='numeric':
        s=norm(a).replace(',','')
        if not re.fullmatch(r'-?\d+(\.\d+)?',s): return 0.0, False
        return 0.75**abs(float(s)-float(g)), True
    if t=='comparison':
        n=norm(a); hits=[p for p in PH if p in n]
        return (1.0 if len(hits)==1 and hits[0]==g else 0.0), True
    return (1.0 if norm(a)==norm(g) else 0.0), True
fs={'read-csv':'runs/oolong/read-csv.graded.jsonl','slice-read':'runs/oolong/slice-read.graded.jsonl','agent':'runs/oolong/agent.graded.jsonl',
    'agent-final':'runs/oolong/agent-final.graded.jsonl','agent-llm(llmfix)':'runs/oolong-llmfix/agent-llm.graded.jsonl','agent-llm(orig)':'runs/oolong/agent-llm.graded.jsonl'}
D={k:{r['id']:r for r in map(json.loads,open(f)) if r['sel']=='semantic'} for k,f in fs.items()}
S={}
for k,R in D.items():
    sc={i:score(r) for i,r in R.items()}; S[k]=sc
    tot=sum(s for s,_ in sc.values()); ans=[i for i,(s,a) in sc.items() if a]
    bt=collections.defaultdict(list)
    for i,r in R.items(): bt[atype(r)].append(sc[i][0])
    strict=sum(r['isCorrect'] for r in R.values())
    print(f"{k:18s} n={len(R)} OOLONG score sum={tot:.3f} mean={tot/len(R):.3f} | strict exact {strict}/{len(R)} | answered {len(ans)}/{len(R)} | by type "+
          ', '.join(f"{t}: {sum(v):.3f}/{len(v)}" for t,v in sorted(bt.items())))
    for i,r in sorted(R.items()):
        if atype(r)=='numeric': print('     numeric',i.split(':')[0][7:],'gold',r['expected'],'ans',repr(str(r['actual'])[:12]),'score',round(sc[i][0],4))
# answered-only comparisons on same ids: llmfix vs read-csv vs agent-final
L=S['agent-llm(llmfix)']; ans=[i for i,(s,a) in L.items() if a]
print('\nllmfix answered ids',len(ans))
for k in ['agent-llm(llmfix)','read-csv','agent-final','slice-read','agent']:
    print(f"  on llmfix-answered ids: {k:18s} score={sum(S[k][i][0] for i in ans):.3f}/{len(ans)} strict={sum(D[k][i]['isCorrect'] for i in ans)}")
A=S['agent-final']; ansF=[i for i,(s,a) in A.items() if a]
both=[i for i in ans if i in ansF]
print('ids answered by both llmfix and agent-final',len(both))
for k in ['agent-llm(llmfix)','read-csv','agent-final']:
    print(f"  on both-answered: {k:18s} score={sum(S[k][i][0] for i in both):.3f}/{len(both)} strict={sum(D[k][i]['isCorrect'] for i in both)}")
json.dump({k:{i:v[0] for i,v in s.items()} for k,s in S.items()},open('<scratchpad>/verify2/oolong_scores.json','w'),indent=1)
