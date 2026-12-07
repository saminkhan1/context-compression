import pandas as pd,glob,json,re,collections,sys
src=sys.argv[1]
df=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(src+'/*.parquet'))])
print(df.columns.tolist())
man=json.load(open('data/ext/oolong-dev/manifest.json'))
out={}
for m in man:
    w=df[(df.dataset==m['dataset'])&(df.context_len==m['context_len'])&(df.context_window_id==m['window'])]
    t=w.iloc[0].context_window_text_with_labels
    lines=[l for l in t.splitlines() if l.startswith('Date:')]
    labs=[re.search(r'\|\| Label: (.*)$',l).group(1).strip() for l in lines]
    c=collections.Counter(labs); out[m['table']]=dict(c)
    print(m['table'],'items',len(lines),'rows in manifest',m['rows'],dict(c))
    print('  sample:',lines[0][:200])
    # gold answers for semantic qs
    for r in w.itertuples():
        if r.task_group=='counting': print('   q',r.id,r.task.split('.')[-1],r.answer_type,r.answer)
json.dump(out,open(sys.argv[2],'w'),indent=1)
