# offline check of the battle button stages: each stage's capture drawn with a given patch set / palette against its picture
import json,os,sys,collections,struct
import dsrender as R
from PIL import Image
B='D:/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/UI screenshots - AMOLED/'
F=('66','67','67b','68','68b','68c','68d','68e','68f')
o1=[v>>3 if v%8==0 else min(31,round(v*31/255)) for v in range(256)]
M=json.load(open('matches.json'))
def base(S0):
    by={k.split('_')[0]:k for k in S0}; out={}
    pal=open('caps/am_e_cmd.vram2','rb').read()[R.O_PAL:R.O_PAL+0x800]
    for t in F:
        n=by[t]; c=M[n]; p=next(q for q in ('caps/def_'+c,'capsd/def_'+c,'caps/id_'+c) if os.path.exists(q+'.vram2'))
        b=bytearray(open(p+'.vram2','rb').read()); b[R.O_PAL:R.O_PAL+0x800]=pal
        f=B+n if os.path.exists(B+n) else 'synth/AMOLED/'+n
        out[t]=(n,b,Image.open(f).convert('RGB').crop((0,192,256,384)))
    return by,out
def draw(b,vp,ip,ob=()):
    b=bytearray(b)
    for i,c in ip: struct.pack_into('<H',b,R.O_PAL+2*i,(c&0x7fff) if not c>>31 else R.u16(b,R.O_PAL+2*(c&1023)))
    for a,h,f,to in vp:
        o=a-0x06200000
        if 0<=o<0x20000:
            k=R.O_BGS+o
            if b[k]>>4*h&15==f: b[k]=b[k]&~(15<<4*h)|to<<4*h
        elif 0x600000<=a-0x06000000<0x620000:
            k=R.O_OBJS+a-0x06600000
            if b[k]>>4*h&15==f: b[k]=b[k]&~(15<<4*h)|to<<4*h
    struct.pack_into('<H',b,R.O_IOS+0x50,0)
    return bytes(b),R.render(bytes(b))[1]
def wrong(b,s,im):
    out=[]
    for y in range(192):
        for x in range(256):
            p=s[y][x]
            if p is None: continue
            g=R.shown(b,p); w=tuple(o1[v] for v in im.getpixel((x,y)))
            if g!=w: out.append((x,y,w,g,p['idx'],p.get('vram')))
    return out
if __name__=='__main__':
    S=json.load(open('screens_before_family.json')); by,ba=base(S)
    P={t:{(a,h,f):to for a,h,f,to in S[by[t]]['vpatch']} for t in F}
    U={}
    for t in F:
        for k,v in P[t].items(): U.setdefault(k,v)
    UV=[(a,h,f,to) for (a,h,f),to in U.items()]
    OV=json.load(open('overlays.json'))
    for t in F:
        n,b,im=ba[t]; ip=dict(map(tuple,S[n]['ipatch']))
        b1,s1=draw(b,S[n]['vpatch'],ip.items()); w1=wrong(b1,s1,im)
        ip2=dict(ip)
        for u in F:
            for i,c in S[by[u]]['ipatch']: ip2.setdefault(i,c)
        b2,s2=draw(b,UV,ip2.items()); w2=wrong(b2,s2,im)
        f=lambda w:collections.Counter((x//16*16,y//16*16) for x,y,*_ in w).most_common(8)
        print(t,'own patches: wrong',len(w1),f(w1)); print('   shared: wrong',len(w2),f(w2)); 
        se={(x,y) for x,y,*_ in w1}; print('   new',[(e[:5]) for e in w2 if e[:2] not in se][:6],len([1 for e in w2 if e[:2] not in se]))
