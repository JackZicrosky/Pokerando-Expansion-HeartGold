# partchk.py HOURS : text that changes colour partway: in every Default/AMOLED capture pair, a text window (map cells with consecutive tile
# numbers, one palette row in Default) whose cells have different palette rows in AMOLED, so that one Default colour is two in AMOLED
import sys, glob, os, time, struct, collections
h=float(sys.argv[1]); out=collections.defaultdict(list); n=0
for f in glob.glob('caps/am_*.vram2'):
    g=f.replace('am_','def_',1)
    if time.time()-os.path.getmtime(f)>h*3600 or not os.path.exists(g): continue
    a,d=open(f,'rb').read(),open(g,'rb').read(); n+=1
    if len(a)!=len(d) or len(a)<0xe10e0: continue
    PA,PD=struct.unpack_from('<1024H',a,0xe0),struct.unpack_from('<1024H',d,0xe0)
    for eng in(0,1):
        io=0x70*eng; disp=struct.unpack_from('<I',d,io)[0]; vb=0x810e0 if eng else 0x10e0
        for bg in range(4):
            if not disp&(0x100<<bg) or (bg==0 and not eng and disp&8) or (disp&7 and bg>=2 and disp&7 not in(0,)): continue
            c=struct.unpack_from('<H',d,io+8+2*bg)[0]
            if c&0x80: continue
            m=vb+(0 if eng else ((disp>>27)&7)*0x10000)+((c>>8)&31)*0x800; t=vb+(0 if eng else ((disp>>24)&7)*0x10000)+((c>>2)&15)*0x4000
            MD,MA=struct.unpack_from('<768H',d,m),struct.unpack_from('<768H',a,m)
            for r in range(24):
                k=0
                while k<32:
                    s=k
                    while k+1<32 and (MD[32*r+k+1]&1023)==(MD[32*r+k]&1023)+1 and MD[32*r+k+1]>>12==MD[32*r+k]>>12: k+=1
                    k+=1
                    if k-s<4: continue
                    mp=collections.defaultdict(dict)
                    for x in range(s,k):
                        e,ea=MD[32*r+x],MA[32*r+x]; q=t+(e&1023)*32
                        if (e^ea)&1023 or q+32>len(d) or d[q:q+32]!=a[q:q+32]: continue
                        for v in set(z for b in d[q:q+32] for z in(b&15,b>>4))-{0}:
                            mp[v].setdefault(PA[512*eng+(ea>>12)*16+v]&0x7fff,[]).append(x)
                    bad={v:y for v,y in mp.items() if len(y)>1}
                    if bad: v,y=sorted(bad.items())[0]; out[(eng,bg,r,s,k,v,tuple(sorted((hex(z),len(q)) for z,q in y.items())))].append(os.path.basename(f)[3:-6])
print(n,'pairs')
G=collections.defaultdict(list)
for k,v in out.items(): G[(k[0],k[1],tuple(sorted(set(v)))[:3])].append(k[2:])
for k,v in sorted(G.items(),key=lambda t:str(t[0])): print(k,len(v),'rows',v[:2])
