# prs.py STEM.. (zpm0 ..) : the pressed button's own tiles: per palette row and entry: pixels, colour in Default / AMOLED (idle palette and pressed), used by idle tiles of that row?
import sys,struct,json
w=lambda v,o:struct.unpack_from('<H',v,o)[0]
def rgb(v,i): c=w(v,0xE0+2*i); return '%d.%d.%d'%(c&31,c>>5&31,c>>10&31)
def cells(b,bg):
    c=w(b,0x78+2*bg); m=0x810E0+(c>>8&31)*0x800; ch=0x810E0+(c>>2&15)*0x4000
    return [(w(b,m+2*i)&1023,w(b,m+2*i)>>12) for i in range(768)],ch
def tile(b,ch,t): return [b[ch+t*32+k//2]>>4*(k&1)&15 for k in range(64)]
S=json.load(open('screens.json')); B={p['sig']:k for k,p in S.items()}
for s in B.copy(): pass
for k,p in S.items():
    for g in p.get('states',[]): B[g]='('+k+')'
for n in (sys.argv[1:] if __name__=="__main__" else []):
    d0=open('caps/def_%s0.vram2'%n,'rb').read(); i=n.replace('z','i',1)
    print('=====',n,[(f,'%08x'%json.load(open('caps/id_%s%s.json'%(i,f)))['sig'],B.get(json.load(open('caps/id_%s%s.json'%(i,f)))['sig'])) for f in '0456789'])
    seen=set()
    for f in '456789':
        d=open('caps/def_%s%s.vram2'%(n,f),'rb').read()
        for bg in range(4):
            A,ca=cells(d0,bg); C,cc=cells(d,bg)
            ch=[q for q in range(768) if A[q]!=C[q]]
            key=(bg,tuple(C[q] for q in ch))
            if not ch or key in seen: continue
            seen.add(key); new={C[q] for q in ch}-set(A)
            if len(ch)>560: print(f,'bg',bg,'whole change'); continue
            idle={}
            for t,r in set(A): idle.setdefault(r,set()).update(tile(d0,ca,t))
            H={}
            for q in ch:
                t,r=C[q]
                if (t,r) in new:
                    for e in tile(d,cc,t): H[r,e]=H.get((r,e),0)+1
            a=open('caps/am_%s%s.vram2'%(n,f),'rb').read(); a0=open('caps/am_%s0.vram2'%n,'rb').read()
            print(f,'bg',bg,len(ch),'cells x%d-%d y%d-%d'%(min(q%32 for q in ch),max(q%32 for q in ch),min(q//32 for q in ch),max(q//32 for q in ch)),'new tiles',len(new))
            for (r,e),c in sorted(H.items(),key=lambda z:(z[0][0],-z[1])):
                if e: print('    row',r,'entry',e,'px',c,'def',rgb(d,512+r*16+e),'am idle page',rgb(a0,512+r*16+e),'am now',rgb(a,512+r*16+e),'IDLE USES' if e in idle.get(r,()) else '')
