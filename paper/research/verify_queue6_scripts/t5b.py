import sys; sys.path.insert(0, sys.argv[1]); from common import *
which=sys.argv[2]; ids=sys.argv[3:]
T={r['id']:r for r in loadgz(f'{which}/traces/read-csv.jsonl.gz')}
for i in ids:
    t=T[i]['calls'][-1]['reasoning']
    print('=====',i,'chars',len(t)); print(t[:1500]); print('   ...   '); print(t[-700:])
