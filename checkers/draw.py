import sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0,'.')
from intl import *
def render(b, mv, out, flip=True):
    S=90; im=Image.new('RGB',(S*10,S*10)); d=ImageDraw.Draw(im)
    try: f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22)
    except: f=ImageFont.load_default()
    def pos(i):
        r,c=divmod(i,10)
        if flip: r,c=9-r,9-c
        return c*S, r*S
    for r in range(10):
        for c in range(10):
            col=(181,136,99) if (r+c)%2==1 else (240,217,181)
            d.rectangle([c*S,r*S,c*S+S,r*S+S],fill=col)
    for i in SQ:
        x,y=pos(i); p=b[i]
        if mv and i in (mv[0],mv[1]): d.rectangle([x,y,x+S,y+S],fill=(170,170,60))
        if p:
            fc=(250,250,250) if p>0 else (20,20,20)
            d.ellipse([x+10,y+10,x+S-10,y+S-10],fill=fc,outline=(120,120,120),width=3)
            if abs(p)==2: d.ellipse([x+30,y+30,x+S-30,y+S-30],outline=(200,160,0),width=5)
        d.text((x+4,y+2),str(num(i)),fill=(255,255,255) if not p or p<0 else (60,60,60),font=f)
    if mv:
        pts=[pos(s) for s in mv[3]]
        pts=[(x+S/2,y+S/2) for x,y in pts]
        d.line(pts,fill=(230,30,30),width=10)
        ex,ey=pts[-1]; d.ellipse([ex-16,ey-16,ex+16,ey+16],fill=(230,30,30))
    im.save(out)
if __name__=='__main__':
    mv=sys.argv[1].split(); my=sys.argv[2]
    b=start(); side=1
    for s in mv: b=make(b,parse(b,side,s),side); side=-side
    render(b,parse(b,side,my),sys.argv[3])
