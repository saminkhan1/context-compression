import json, gzip, statistics as st, collections
import os; P=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')+'/'
def load(f): return [json.loads(l) for l in open(P+f) if l.strip()]
def loadgz(f): return [json.loads(l) for l in gzip.open(P+f,'rt')]
def tot(r, sub=True): return sum(c.get('input',0)+c.get('output',0) for c in r.get('calls') or [] if sub or not c.get('sub'))
def outp(r, sub=True): return sum(c.get('output',0) for c in r.get('calls') or [] if sub or not c.get('sub'))
def inp(r, sub=True): return sum(c.get('input',0) for c in r.get('calls') or [] if sub or not c.get('sub'))
def reas(r, sub=False): return sum(c.get('reasoning',0) for c in r.get('calls') or [] if sub or not c.get('sub'))
def med(x): return st.median(x) if x else None
def acc(rs): return f"{sum(r['isCorrect'] for r in rs)}/{len(rs)}"
