# spare2.py : tiles the AMOLED screen's maps use that Default's don't (the theme's own), with fewer than 64 patches in the page
import json,struct,collections,os,sigpy
J=json.load(open('screens.json')); by=collections.defaultdict(list)
for n,p in J.items(): by[p['sig']].append((n,p))
def tiles(b):
    U=set()
    for eng in(0,1):
        r=0x70*eng; d=struct.unpack_from('<I',b,r)[0]; V=0x810E0 if eng else 0x10E0; B=0x6200000 if eng else 0x6000000
        for g in range(4):
            if not d>>(8+g)&1 or (d&7) and g>=2 or (g==0 and not eng and d&8): continue
            c=struct.unpack_from('<H',b,r+8+2*g)[0]; ch=(0 if eng else (d>>24&7)*0x10000)+(c>>2&15)*0x4000; off=(0 if eng else (d>>27&7)*0x10000)+(c>>8&31)*0x800; big=c>>7&1
            if big: continue
            for k in range(768): U.add(B+ch+(struct.unpack_from('<H',b,V+off+2*k)[0]&1023)*32)
    return U
seen=collections.defaultdict(set); N={e.name for e in os.scandir('caps') if e.name.endswith('.vram2') and e.stat().st_size==1052896}
for x in N:
    if x.startswith('am_') and 'def_'+x[3:] in N:
        d=open('caps/def_'+x[3:],'rb').read(); s=sigpy.sig(d,'vram2',False)
        if s in by:
            a=open('caps/'+x,'rb').read()
            if a[8:16]==d[8:16]: seen[s]|=tiles(a)-tiles(d)
for s,T in seen.items():
    for n,p in by[s]:
        c=collections.Counter(q[0]&~31 for q in p.get('vpatch',[])); fr=collections.defaultdict(set)
        for q in p.get('vpatch',[]): fr[q[0]&~31].add(q[2])
        L=[(hex(t),c[t],sorted(fr[t])) for t in sorted(T)]
        if L: print(n,L[:14])
print(len(seen),'pages seen of',len(by)); print('unseen',[by[s][0][0][:24] for s in by if s not in seen])
