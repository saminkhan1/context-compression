import json
G=json.load(open('<scratchpad>/verify2/gold_counts.json'))
A={'abbr':'abbreviation','ent':'entity','loc':'location','desc':'description and abstract concept','hum':'human being','num':'numeric value'}
T=[ # (window, source, tally) transcribed from transcripts
 ('oolong-spam-8192-w10009','llmfix 113010012 call2',{'ham':74,'spam':55}),
 ('oolong-spam-8192-w10009','llmfix 113010012 call3',{'ham':73,'spam':56}),
 ('oolong-spam-8192-w10009','llmfix 113010011',{'ham':73,'spam':56}),
 ('oolong-spam-8192-w10009','llmfix 113010009 (terse prompt)',{'spam':67,'ham':62}),
 ('oolong-spam-32768-w10016','llmfix 115010019 call1',{'spam':347,'ham':192}),
 ('oolong-spam-32768-w10016','llmfix 115010019 call2 (answered)',{'spam':349,'ham':190}),
 ('oolong-spam-32768-w10016','llmfix 115010019 call3 l2',{'spam':351,'ham':188}),
 ('oolong-spam-32768-w10016','llmfix 115010018',{'spam':361,'ham':178}),
 ('oolong-spam-32768-w10016','llmfix 115010016',{'spam':371,'ham':168}),
 ('oolong-trec_coarse-8192-w9','llmfix 13000023',{'ent':57,'desc':42,'loc':33,'num':28,'hum':21,'abbr':7}),
 ('oolong-trec_coarse-8192-w9','llmfix 13000010 call2',{'ent':59,'desc':37,'loc':34,'num':27,'hum':21,'abbr':10}),
 ('oolong-trec_coarse-16384-w12','llmfix 14000013',{'ent':109,'desc':78,'num':70,'loc':59,'hum':55,'abbr':17}),
 ('oolong-trec_coarse-16384-w12','llmfix 14000012 call4 (answered)',{'ent':115,'num':69,'desc':67,'hum':56,'loc':56,'abbr':25}),
 ('oolong-trec_coarse-8192-w9','agent-final 13000010 hand-typed list (185 labels)',{'abbr':41,'ent':36,'loc':35,'num':30,'desc':27,'hum':16}),
]
for w,src,t in T:
    t={A.get(k,k):v for k,v in t.items()}; g=G[w]; n=sum(g.values())
    l1=sum(abs(t.get(k,0)-g.get(k,0)) for k in set(g)|set(t))
    per={k:t.get(k,0)-g[k] for k in g}
    print(f"{w[7:]:24s} {src:45s} n_lab={sum(t.values())}/{n} L1/2(min mislabeled)={l1/2:.1f} ({l1/2/n:.1%}) per-class(pred-gold)={per}")
