import json,glob,os,re
pairs=[('k5','data/gen/dev-needle-iv/k5','data/gen/dev-needle','-k5-iv',''),
       ('k1','data/gen/dev-needle-iv/k1','data/gen/dev-needle-k1','-k1-iv','-k1'),
       ('k0','data/gen/dev-needle-iv/k0','data/gen/dev-needle-k0','-k0-iv','-k0')]
for k,ivd,pod,ivs,pos in pairs:
    M={m['table']:m for m in json.load(open(ivd+'/manifest.json'))}
    PM={m['table']:m for m in json.load(open(pod+'/manifest.json'))}
    for f in sorted(glob.glob(ivd+'/tables/*.json')):
        tid=os.path.basename(f)[:-5]; base=tid[:-len(ivs)]+pos
        pf=f'{pod}/tables/{base}.json'
        if not os.path.exists(pf): print(k,tid,'NO POP PAIR',pf); continue
        A=json.load(open(f)); B=json.load(open(pf))
        cols=list(A[0]); c20=[c for c in cols if any(str(r[c])!=str(s[c]) for r,s in zip(A,B))]
        ndiffrows=sum(any(r[c]!=s[c] for c in cols) for r,s in zip(A,B))
        mk=M[tid].get('marker'); pmk=[m for m in ('City99','SKU-199','node-99')]
        print(k,tid,'n',len(A),len(B),'diffcols',c20,'diffrows',ndiffrows,'iv marker',mk,'pos same',M[tid]['positions']==PM[base]['positions'],
              'iv marker count',sum(mk in [str(v) for v in r.values()] for r in A),
              'pop marker count', sum(any(str(v) in pmk for v in r.values()) for r in B),
              'mk count in pop table',sum(mk in [str(v) for v in r.values()] for r in B))
