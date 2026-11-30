import sys, time
# International draughts 10x10. squares 1..50. internal idx = r*10+c, r=0 top (black side).
def rc(n): r=(n-1)//5; k=(n-1)%5; return r, (2*k+1 if r%2==0 else 2*k)
def num(i): r,c=divmod(i,10); return r*5+(c//2)+1
SQ=[r*10+c for n in range(1,51) for r,c in [rc(n)]]
D=[(-1,-1),(-1,1),(1,-1),(1,1)]
def onb(r,c): return 0<=r<10 and 0<=c<10
def caps(b,side):
    res=[]
    for i in SQ:
        p=b[i]
        if p*side<=0: continue
        b[i]=0; dfs(b,side,i,abs(p)==2,[],i,[i],res); b[i]=p
    if not res: return []
    mx=max(len(m[2]) for m in res)
    return [m for m in res if len(m[2])==mx]
def dfs(b,side,cur,king,capd,start,path,res):
    r,c=divmod(cur,10); found=False
    for dr,dc in D:
        if king:
            cr,cc=r+dr,c+dc
            while onb(cr,cc) and b[cr*10+cc]==0: cr+=dr;cc+=dc
            if not onb(cr,cc): continue
            t=cr*10+cc
            if b[t]*side>=0 or t in capd: continue
            lr,lc=cr+dr,cc+dc
            while onb(lr,lc) and b[lr*10+lc]==0:
                found=True; l=lr*10+lc
                if not dfs(b,side,l,True,capd+[t],start,path+[l],res):
                    res.append((start,l,capd+[t],path+[l]))
                lr+=dr;lc+=dc
        else:
            lr,lc=r+2*dr,c+2*dc
            if not onb(lr,lc): continue
            t=(r+dr)*10+c+dc; l=lr*10+lc
            if b[t]*side<0 and t not in capd and b[l]==0:
                found=True
                if not dfs(b,side,l,False,capd+[t],start,path+[l],res):
                    res.append((start,l,capd+[t],path+[l]))
    return found
def moves(b,side):
    c=caps(b,side)
    if c:
        seen=set(); out=[]
        for m in c:
            k=(m[0],m[1],tuple(sorted(m[2])))
            if k not in seen: seen.add(k); out.append(m)
        return out,True
    out=[]; fwd=-1 if side==1 else 1
    for i in SQ:
        p=b[i]
        if p*side<=0: continue
        r,c=divmod(i,10)
        if abs(p)==2:
            for dr,dc in D:
                cr,cc=r+dr,c+dc
                while onb(cr,cc) and b[cr*10+cc]==0:
                    out.append((i,cr*10+cc,[],[i,cr*10+cc])); cr+=dr;cc+=dc
        else:
            for dc in (1,-1):
                cr,cc=r+fwd,c+dc
                if onb(cr,cc) and b[cr*10+cc]==0: out.append((i,cr*10+cc,[],[i,cr*10+cc]))
    return out,False
def make(b,m,side):
    nb=b[:]; p=nb[m[0]]; nb[m[0]]=0
    for t in m[2]: nb[t]=0
    r=m[1]//10
    if abs(p)==1 and ((side==1 and r==0) or (side==-1 and r==9)): p=2*side
    nb[m[1]]=p
    return nb
def ev(b,side):
    s=0
    for i in SQ:
        p=b[i]
        if not p: continue
        r,c=divmod(i,10)
        if abs(p)==2: v=320
        else:
            adv = (9-r) if p>0 else r
            v=100+2*adv+(4 if 3<=c<=6 else 0)
            if (p>0 and r==9) or (p<0 and r==0): v+=4
            # support: friendly men behind
            br = r+1 if p>0 else r-1
            if 0<=br<10:
                for dc in (-1,1):
                    if 0<=c+dc<10 and b[br*10+c+dc]==p: v+=2
        s+= v if p>0 else -v
    return s*side
TT={}
class TO(Exception): pass
nodes=0
def mkey(m): return (m[0],m[1],tuple(m[2]))
def search(b,side,d,a,be,ply,dl):
    global nodes
    nodes+=1
    if nodes&1023==0 and time.time()>dl: raise TO
    ms,isc=moves(b,side)
    if not ms: return -100000+ply
    if d<=0 and not isc: return ev(b,side)
    key=(tuple(b),side); e=TT.get(key); bf=None
    if e:
        ed,v_,fl,bm=e; bf=bm
        if ed>=d:
            if fl==0: return v_
            if fl==1 and v_>=be: return v_
            if fl==2 and v_<=a: return v_
    if bf: ms.sort(key=lambda m:mkey(m)!=bf)
    a0=a; bv=-10**9; bk=None
    nd=max(0,d-1) if not (isc and len(ms)==1) else max(0,d)
    if isc and d<=0: nd=0
    for m in ms:
        v=-search(make(b,m,side),-side,nd,-be,-a,ply+1,dl)
        if v>bv: bv=v; bk=mkey(m)
        if v>a: a=v
        if a>=be: break
    fl=0 if a0<bv<be else (1 if bv>=be else 2)
    TT[key]=(d,bv,fl,bk); return bv
def fmt(m): return ('x' if m[2] else '-').join(str(num(s)) for s in ([m[0],m[1]] ))
def think(b,side,tl):
    global nodes
    nodes=0; dl=time.time()+tl
    ms,_=moves(b,side)
    if len(ms)<=1: return (ms[0] if ms else None),0,0,[]
    best=ms[0]; bv=0; dd=0; scores=[]
    for d in range(1,40):
        try:
            a=-10**9; cb=None; sc=[]
            ms.sort(key=lambda m:mkey(m)!=mkey(best))
            for m in ms:
                v=-search(make(b,m,side),-side,d-1,-10**9,-a+1 if a>-10**9 else 10**9,1,dl)
                sc.append((v,fmt(m)))
                if v>a: a=v; cb=m
            best,bv,dd=cb,a,d; scores=sc
            if abs(a)>90000: break
        except TO: break
    return best,bv,dd,scores
def start():
    b=[0]*100
    for n in range(1,21): b[SQ[n-1]]=-1
    for n in range(31,51): b[SQ[n-1]]=1
    return b
def parse(b,side,s):
    s=s.strip(); ms,_=moves(b,side)
    if 'x' in s:
        parts=[int(x) for x in s.split('x')]
        cand=[m for m in ms if num(m[0])==parts[0] and num(m[1])==parts[-1] and m[2]]
        if len(parts)>2: cand=[m for m in cand if [num(x) for x in m[3]]==parts] or cand
    else:
        f,t=[int(x) for x in s.split('-')]
        cand=[m for m in ms if num(m[0])==f and num(m[1])==t]
    if not cand: raise SystemExit('ILLEGAL '+s)
    if len(cand)>1: print('AMBIG',s,[[num(x) for x in m[3]] for m in cand])
    return cand[0]
def show(b):
    ch={0:'.',1:'w',2:'W',-1:'b',-2:'B'}
    for r in range(10):
        print(' '.join(ch[b[r*10+c]] if (r+c)%2==1 else ' ' for c in range(10)))
if __name__=='__main__':
    mv=sys.argv[1].split() if len(sys.argv)>1 else []; tl=float(sys.argv[2]) if len(sys.argv)>2 else 10
    b=start(); side=1
    for s in mv: b=make(b,parse(b,side,s),side); side=-side
    show(b)
    m,v,d,sc=think(b,side,tl)
    print('TOMOVE','white' if side==1 else 'black','BEST',fmt(m) if m else None,'eval',v,'depth',d,'nodes',nodes)
    print(sorted(sc,reverse=True)[:5])
