# every leftover pixel: the tile pixel behind it, all places the screen uses it, and whether a colour is free
import sys,json,collections,struct
from PIL import Image
sys.path.insert(0,'../../tools/rh/amoled'); import dsrender as R
o1=lambda v:v>>3 if v%8==0 else min(31,round(v*31/255))
B='D:/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/UI screenshots - AMOLED/'
f=lambda v:(v&31,v>>5&31,v>>10&31)
import re
L=json.load(open('left.json')); M=json.load(open('matches.json')); res={}
for n,pts in L.items():
    c=M[n]
    try: b=open('caps_live/am_%s.vram2'%c,'rb').read()
    except OSError: print(n,'no capture'); continue
    shot=Image.open('caps_live/am_%s.png'%c).convert('RGB'); own=Image.open(B+n).convert('RGB')
    P=R.render(b); scr,_=R.screens(b,shot)
    use=collections.defaultdict(list)
    for half in (0,1):
        eng=R.ENGINES[0][half] if not isinstance(R.ENGINES[0],dict) else half
        for y in range(192):
            for x in range(256):
                p=scr[half][y][x]
                if p and p.get('vram') is not None: use[(p['vram'],p.get('half'))].append((x,y+192*half,p['idx']))
    ok=[]
    for x,y in pts:
        p=scr[y//192][y%192][x]
        if not p or p.get('vram') is None: print(n[:20],(x,y),'layer',p and (p['kind'],p.get('idx'))); continue
        k=(p['vram'],p.get('half')); w=tuple(o1(v) for v in own.getpixel((x,y)))
        ws=collections.Counter(tuple(o1(v) for v in own.getpixel((a,c_))) for a,c_,_ in use[k]); base=p['idx']&~15
        fr=[e for e in range(1,16) if f(R.colour(b,base+e))==w]
        print(n[:20],(x,y),p['kind'],hex(k[0]),k[1],'idx',p['idx'],f(R.colour(b,p['idx'])),'want',w,'uses',len(use[k]),dict(ws) if len(ws)<4 else len(ws),'entries with it',fr)
        if len(ws)==1 and fr: ok.append((k[0],k[1],p['idx']&15,fr[0]))
    res[n]=ok
json.dump(res,open('solved.json','w')); print({k:len(v) for k,v in res.items()})
