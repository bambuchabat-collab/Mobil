#!/usr/bin/env python3
"""Быстрый ход одной командой.
  python3 checkers/go.py new w        # новая партия, я играю белыми (b — чёрными)
  python3 checkers/go.py "20-25 14-20"  # добавить ходы (свои и соперника) и получить лучший ход
  python3 checkers/go.py ""            # просто пересчитать текущую позицию
Печатает: BEST <ход>  и путь к PNG (доска с моей стороны, стрелка).
Время на ход: env T (сек), по умолчанию 3. Кэш ответов в cache.json.
"""
import sys, os, json
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
from intl import *
from draw import render
G=os.path.join(H,'game.json'); C=os.path.join(H,'cache.json'); CL=os.path.join(H,'cache_live.json')
def load(p,d):
    try: return json.load(open(p))
    except Exception: return d
g=load(G,{'me':'w','moves':[]})
a=sys.argv[1:]
if a and a[0]=='new':
    g={'me':(a[1] if len(a)>1 else 'w'),'moves':[]}; a=a[2:]
new=a[0].split() if a else []
def replay(ml):
    b=start(); side=1
    for s in ml: b=make(b,parse(b,side,s),side); side=-side
    return b,side
# если передан только ход соперника — сам подставляю свой предложенный ход
if new and g.get('pending') and (not new or new[0]!=g['pending']):
    try: replay(g['moves']+new)
    except SystemExit: new=[g['pending']]+new
g['moves']+=new
b,side=replay(g['moves'])
json.dump(g,open(G,'w'))
if (side==1)!=(g['me']=='w'): print('WAIT: сейчас ход соперника'); sys.exit()
cache={**load(C,{}),**load(CL,{})}; k=' '.join(g['moves'])
ms,_=moves(b,side)
if not ms: print('НЕТ ХОДОВ — партия окончена'); sys.exit()
if k in cache: m=parse(b,side,cache[k]); v='cache'
else:
    m,v,d,_=think(b,side,float(os.environ.get('T','3')))
    cache[k]=('x'.join(str(num(x)) for x in m[3]) if m[2] else fmt(m)); json.dump(cache,open(CL,'w'))
out=os.path.join(H,'move.png'); render(b,m,out,g['me']=='b')
g['pending']=fmt(m) if not m[2] else 'x'.join(str(num(x)) for x in [m[0],m[1]]); json.dump(g,open(G,'w'))
print('BEST',fmt(m),'path',[num(x) for x in m[3]],'eval',v,'\nPNG',out)
