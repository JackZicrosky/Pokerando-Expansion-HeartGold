# rowtrap.py : pages shown over the field whose row versions also match a row the field itself holds (changed with it, never put back)
import sys,io,contextlib,struct,json
p='tools/rh/gen_rh_amoled.py'; s=open(p,encoding='utf-8').read()
a="    vpatch = collections.defaultdict(list)     # fingerprint -> tile patches"; assert s.count(a)==1
s=s.replace(a,"    globals().update(PS_=per_sig,RW_=rows); return\n"+a); s=s.replace("open(OUT, 'wb').write(out)","globals().update(L_=loaded)")
G={'__name__':'x','__file__':p}; exec(compile(s,p,'exec'),G)
with contextlib.redirect_stdout(io.StringIO()): G['main']()
inv={v:k for k,v in G['RW_'].items()}; sig={v['sig']:n for n,v in json.load(open('tools/rh/amoled/screens.json')).items()}
A=open('build/amw/caps/am_fid.vram2','rb').read(); F={}
for r in range(48):
    t=struct.unpack_from('<16H',A,0xE0+r*32); F.setdefault(tuple(x&0x7FFF for x in t[1:]),[]).append(r)
f=lambda t:' '.join('%d.%d.%d'%(v&31,v>>5&31,v>>10&31) for v in t)
for sg,pr in sorted(G['PS_'].items(),key=lambda t:sig.get(t[0],'')):
    for v,w in pr:
        k=tuple(x&0x7FFF for x in inv[v][1:]); n=sig.get(sg,hex(sg))
        if k in F and len(set(k))>1: print(n[:26],'field rows',F[k],'changed:',[(i,f([a]),f([b])) for i,(a,b) in enumerate(zip(inv[v],inv[w])) if a!=b][:6])
print('pages with row versions',len(G['PS_']))
