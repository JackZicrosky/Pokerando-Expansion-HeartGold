# test tool: the last single pixels of the owner's pictures as tile patches (leftover.json, read by learn.py):
# in place, guarded (check patches: only while the pixels before it are the ones of the owner's picture: text, sprites)
# or in a copy of the tile (a tile several cells share). Simulated on the capture before anything is written.
import json,sys,collections,copy
from PIL import Image
sys.path.insert(0,'../../tools/rh/amoled'); import dsrender as R
f=lambda v:(v&31,v>>5&31,v>>10&31); o1=lambda v:v>>3 if v%8==0 else min(31,round(v*31/255)); C=lambda r,g,b:r|g<<5|b<<10
S=json.load(open('screens.json')); B='D:/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/UI screenshots - AMOLED/'
LO=json.load(open('leftover.json'))
def off(a):
    for lo,hi,o in((0x6000000,0x6080000,R.O_BGM),(0x6200000,0x6220000,R.O_BGS),(0x6400000,0x6440000,R.O_OBJM),(0x6600000,0x6620000,R.O_OBJS)):
        if lo<=a<hi: return o+a-lo
class Page:
    def __init__(s,n,mem,shot=None):
        s.n=[k for k in S if k.startswith(n)][0]; s.b=open('caps_live/am_%s.vram2'%mem,'rb').read(); s.shot=Image.open('caps_live/am_%s.png'%(shot or mem)).convert('RGB')
        s.scr,s.fit=R.screens(s.b,s.shot)[:2]; s.order=R.ENGINES[0]
        s.own=Image.open(B+s.n).convert('RGB'); s.px={}; s.ip={}; s.taken=set(); s.vp={(q[0],q[1]):q for q in S[s.n].get('vpatch',[])}
        s.use=collections.defaultdict(list)
        for y in range(384):
            for x in range(256):
                p=s.scr[y//192][y%192][x]
                if p and p.get('vram') is not None: s.use[(p['vram'],p['half'])].append((x,y))
    def at(s,x,y): return s.scr[y//192][y%192][x]
    def nib(s,a,h): return s.b[off(a)]>>(4*h)&15
    def put(s,a,h,to,fr=None):
        fr=s.nib(a,h) if fr is None else fr
        assert (a,h) not in s.px or s.px[a,h]==(fr,to),(hex(a),h); s.px[a,h]=(fr,to)
    def inplace(s,pts,guard=False,shared=False):
        for x,y,to in pts:
            p=s.at(x,y); a,h=p['vram'],p['half']
            assert shared or len(s.use[a,h])==1,(x,y,len(s.use[a,h]))
            s.put(a,h,to)
        if guard:
            A=sorted({s.at(x,y)['vram'] for x,y,_ in pts}); a0=A[0]; assert A[-1]-a0<300,(A[-1]-a0)
            # eight checks in the bytes before the first pixel (the same 512-byte window): the letter / drawing pixels nearest
            # to it (not the most common entry there), then some spread over the rest
            lo=max(k[0] for k in list(s.vp)+[(0,0)] if k[0]<a0)+1; lo=max(lo,A[-1]-508,a0&~0x1FFFF)
            assert not [k for k in s.vp if a0<=k[0]<a0+512],'page patches after it'
            cand=[(a,h) for a in range(a0,lo-1,-1) for h in (1,0) if (a,h) not in s.px and (a<a0 or h==0) and s.use.get((a,h)) or a<a0 and (a,h) not in s.px and s.nib(a,h)]
            m=collections.Counter(s.nib(*q) for q in cand).most_common(1)[0][0]; g=[q for q in cand if s.nib(*q)!=m]
            c=g[:3]+g[3::max(1,len(g)//4)][:4]; c+=[q for q in cand[::max(1,len(cand)//8)] if q not in c][:9-len(c)]
            assert len(c)>=6,('few checks',len(c)); assert A[-1]<min(q[0] for q in c)+512
            for a,h in c: s.px[a,h]=(s.nib(a,h),s.nib(a,h))
            print(s.n[:12],'guard',[(hex(a),h,s.nib(a,h)) for a,h in c])
    def blank(s,cb,sub):
        lo,hi=(0x6200000,0x6220000) if sub else (0x6000000,0x6080000); io=R.O_IOS if sub else R.O_IOM; disp=R.u32(s.b,io); ref=set(); maps=[]
        for bg in range(4):
            cnt=R.u16(s.b,io+8+2*bg); mb=lo+((cnt>>8)&31)*0x800+(0 if sub else (disp>>27&7)*0x10000); c2=lo+((cnt>>2)&15)*0x4000+(0 if sub else (disp>>24&7)*0x10000)
            size={0:0x800,1:0x1000,2:0x1000,3:0x2000}[cnt>>14]; maps.append((mb,mb+size))
            if disp&(0x100<<bg) and not (bg==0 and not sub and disp&8):
                for q in range(0,size,2): ref.add(c2+(R.u16(s.b,off(mb)+q)&0x3FF)*32)
        for t in range(1023,0,-1):
            a=cb+t*32
            if a+32>hi or a in ref or a in s.taken or any(s.b[off(a)+k] for k in range(32)) or any(m0<a+32 and a<m1 for m0,m1 in maps): continue
            if any((a+k,h) in s.vp for k in range(32) for h in(0,1)): continue
            s.taken.add(a); return a,t
        raise SystemExit('no blank tile')
    def tilecopy(s,cells,want):
        """cells: map addresses that get the copy; want: {(px, py) in the tile: entry}; over the tile as it is after s.px"""
        e=R.u16(s.b,off(cells[0])); assert all(R.u16(s.b,off(c))&0x3FF==e&0x3FF for c in cells)
        q=next(p for h in s.scr for l in h for p in l if p and p.get('map')==cells[0]); tb=q['vram']&~31; cb=tb-(e&0x3FF)*32
        a,t=s.blank(cb,cells[0]>=0x6200000)
        for k in range(64):
            v=want.get((k%8,k//8),s.px.get((tb+k//2,k&1),(0,s.nib(tb+k//2,k&1)))[1])
            if v: s.put(a+k//2,k&1,v)
        for c in cells:
            o=R.u16(s.b,off(c)); n=o&~0x3FF|t
            for k in range(4):
                if o>>4*k&15!=n>>4*k&15: s.put(c+k//2,k&1,n>>4*k&15)
        print(s.n[:12],'copy of',hex(tb),'at',hex(a),'for',[hex(c) for c in cells])
    def tpos(s,x,y):
        p=s.at(x,y); a=(p['vram']&31); return (a%4*2+p['half'],a//4)
    def check(s,also=()):
        b=bytearray(s.b)
        for (a,h),(fr,to) in s.px.items():
            o=off(a); assert b[o]>>(4*h)&15==fr; b[o]=(b[o]&(0xF0 if h==0 else 0x0F))|to<<(4*h)
        for i,c in s.ip.items(): b[R.O_PAL+2*i:R.O_PAL+2*i+2]=c.to_bytes(2,'little')
        b=bytes(b); r=R.render(b); ch=[]; bad=[]
        for y in range(384):
            for x in range(256):
                q,p=r[s.order[y//192]][y%192][x],s.at(x,y)
                if not p or not q: continue
                n,o=R.shown(b,q),R.shown(s.b,p)
                if n!=o:
                    ch.append((x,y)); w=tuple(o1(v) for v in s.own.getpixel((x,y)))
                    if n!=w and (x,y) not in also: bad.append(((x,y),o,n,w))
        print(s.n[:28],'pixels changed',len(ch),'not the owner\'s',len(bad),bad[:6],'patches',len(s.px),'ip',{i:f(c) for i,c in s.ip.items()}); return bad
    def save(s):
        e=LO.setdefault(s.n,{'px':[]}); d={(q[0],q[1]):q for q in e['px']}
        for (a,h),(fr,to) in s.px.items(): d[a,h]=[a,h,fr,to]
        e['px']=sorted(d.values()); e['ip']=sorted({**dict(map(tuple,e.get('ip',[]))),**s.ip}.items())
