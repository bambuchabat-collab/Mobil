# Заполняет cache.json дебютными ответами: первые ходы за белых и ответы чёрных на все первые ходы белых.
import sys,os,json
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
from intl import *
C=os.path.join(H,'cache.json'); T=float(sys.argv[1]) if len(sys.argv)>1 else 6
try: cache=json.load(open(C))
except Exception: cache={}
def store(seq):
    b=start(); side=1
    for s in seq: b=make(b,parse(b,side,s),side); side=-side
    k=' '.join(seq)
    if k in cache: return cache[k]
    TT.clear(); m,_,_,_=think(b,side,T); cache[k]=fmt(m); json.dump(cache,open(C,'w')); return cache[k]
w1=store([])
b=start()
for m in moves(b,1)[0]:
    store([fmt(m)])
b1=make(start(),parse(start(),1,w1),1)
for m in moves(b1,-1)[0]:
    store([w1,fmt(m)])
print(len(cache),'positions cached')
