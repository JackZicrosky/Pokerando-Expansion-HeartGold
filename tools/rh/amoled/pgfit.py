# pgfit.py : every Default capture against its page: tile patches whose pixel isn't what the page expects, sprite places not empty
import json,struct,collections,os,sigpy
J=json.load(open('screens.json')); by=collections.defaultdict(list)
for n,p in J.items(): by[p['sig']].append((n,p))
def pos(a): return 0x10e0+a-0x6000000 if a<0x6200000 else 0x810e0+a-0x6200000 if a<0x6400000 else 0xa10e0+a-0x6400000 if a<0x6600000 else 0xe10e0+a-0x6600000
R=collections.defaultdict(lambda: collections.defaultdict(list)); cnt=collections.Counter()
for e in sorted(os.scandir('caps'),key=lambda e:e.name):
    if not(e.name.startswith('def_') and e.name.endswith('.vram2') and e.stat().st_size==1052896): continue
    b=open('caps/'+e.name,'rb').read(); s=sigpy.sig(b,'vram2',False)
    for n,p in by.get(s,[]):
        cnt[n]+=1; bad=collections.Counter()
        tl=collections.defaultdict(list)
        for q in p.get('vpatch',[]): tl[q[0]&~31].append(q)
        for t,L in tl.items():
            if all(q[2]==0 for q in L) and len(L)>=47 and t<0x6280000: continue      # (the theme's own tile: drawn over anything)
            m=sum((b[pos(q[0])]>>4*q[1]&15)!=q[2] for q in L)
            if m: bad['tile %x'%t]=m
        for w0,w1 in p.get('objcopy',[]):
            B=0x6600000 if w0&1 else 0x6400000
            if w0>>12&1 or (w0>>13&1 and not w0>>14&3): continue
            if w0>>15&1:
                if struct.unpack_from('<I',b,pos(B+(w0>>16)*4))[0]: bad['objword %x'%(B+(w0>>16)*4)]=1
            elif not w0>>14&1 and w1>>16&255:
                sh=5+(struct.unpack_from('<I',b,0x70*(w0&1))[0]>>20&3); d=pos(B+((w1&1023)<<sh)); c=(w1>>16&255)*32
                if any(b[d:d+c]): bad['copy %x+%d'%(B+((w1&1023)<<sh),c)]=sum(x!=0 for x in b[d:d+c])
        if bad: R[n][tuple(sorted(bad.items()))].append(e.name[4:-6])
for n in sorted(cnt):
    print(n,cnt[n],'captures',sum(len(v) for v in R[n].values()),'with a misfit')
    for k,v in sorted(R[n].items(),key=lambda x:-len(x[1]))[:5]: print('     ',len(v),v[:4],len(k),k[:4])
