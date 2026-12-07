import sys,json,re,glob; sys.path.insert(0, sys.argv[1]); from common import *
# (a) needle-max gold global rank
Q=json.load(open(P+'data/gen/dev-needle/questions.json'))
for q in Q:
    if q['op']!='needle-max': continue
    t=json.load(open(P+f"data/gen/dev-needle/tables/{q['table']}.json")); rows=t if isinstance(t,list) else list(t.values())[0]
    m=re.match(r'What is the highest (\S+) among \S+ with (\S+) equal to (\S+)\?',q['prompt'])
    if not m: print('prompt?',q['prompt']); continue
    num=m.group(1); vals=sorted((r[num] for r in rows),reverse=True)
    print('needle-max',q['id'],'rows',q['rows'],'gold rank',vals.index(q['gold'])+1)
# (b) quote "row 230"
for f in glob.glob(P+'runs/p6*/**/traces/read-csv.jsonl.gz',recursive=True)+glob.glob(P+'runs/p6/traces/read-csv.jsonl.gz'):
    for r in loadgz(f.replace(P,'')):
        t=' '.join(c['reasoning'] for c in r['calls'])
        if 'row 230' in t or 'appears once' in t:
            i=t.find('appears once'); print('QUOTE', f.replace(P,''), r['id'], repr(t[max(0,i-80):i+80]))
# (c) choice regret & wall
A={a:{r['id']:r for r in load(f'runs/choice/tiny/{a}.graded.jsonl')} for a in ['read-csv','agent','choice','choice-price']}
for a in ['agent','choice','choice-price']:
    rt=[tot(A[a][i])-min(tot(A['read-csv'][i]),tot(A['agent'][i])) for i in A['read-csv']]
    ro=[outp(A[a][i])-min(outp(A['read-csv'][i]),outp(A['agent'][i])) for i in A['read-csv']]
    print(a,'regret total: median',med(rt),'mean',round(sum(rt)/len(rt)),' regret output: median',med(ro),'mean',round(sum(ro)/len(ro)),' median wall',med([A[a][i]['wall'] for i in A[a]]))
print('read-csv median wall',med([r['wall'] for r in A['read-csv'].values()]))
# lookup50
for a in ['choice','choice-price']:
    rs=load(f'runs/choice/lookup50/{a}.graded.jsonl'); print('lookup50',a,len(rs),acc(rs),collections.Counter(r['choice'] for r in rs), collections.Counter(r['op'] for r in rs), collections.Counter(r['rows'] for r in rs))
# (d) surgery cross-tab and surgery2 ids
for f in ['surgery','surgery2']:
    rs=load(f'runs/probes/{f}.jsonl')
    cor=[r for r in rs if r['cond']=='corrupt']
    print(f,'corrupt (correct,mentions):',collections.Counter((r['isCorrect'],r['mentions_line']) for r in cor))
    print(f,'propagated ids:',[r['id'] for r in cor if r['delta']==1])
    print(f,'yes-marked bad lines:',sorted(set(r['id'] for r in cor if re.search(r'\byes\b',r['bad_line']))))
# (e) agent-llm non-answers that hit the llm error
rs=load('runs/oolong/agent-llm.graded.jsonl')
na=[r for r in rs if r['sel']=='semantic' and not r['isCorrect'] and '```' in (r['actual'] or '')]
print('agent-llm semantic non-answers:',len(na),'of which tried llm:',sum('from llm import' in r['transcript'] for r in na))
