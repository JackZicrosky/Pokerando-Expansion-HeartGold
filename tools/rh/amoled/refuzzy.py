# the stored region hashes (sigpy_old) -> the new ones (sigpy), through any capture that gives the stored ones; checks how the
# new ones tell the screens apart
import json,glob,sys
from multiprocessing import Pool
import sigpy,sigpy_old
def one(f):
    k='vram2' if f.endswith('2') else 'vram'
    try:
        b=open(f,'rb').read(); a=sigpy_old.fuzzy(b,k); n=sigpy.fuzzy(b,k); return f,(a[0],)+tuple(a[1]),[n[0]]+n[1]
    except Exception: return f,None,None
if __name__=='__main__':
    S=json.load(open('screens.json')); need={}
    for n,v in S.items():
        if 'fuzzy' in v: need[tuple(v['fuzzy'])]=n
        for q in v.get('fuzzy_more',[]): need[tuple(q)]=n
    fs=glob.glob('caps/id_*.vram2')+glob.glob('caps/id_*.vram')+glob.glob('caps/id_*.x')
    M={}; F={}; N={}
    with Pool(8) as p:
        for f,a,n in p.imap_unordered(one,fs,16):
            if a in need: F.setdefault(a,[]).append(f); N[f]=tuple(n); M.setdefault(a,{}).setdefault(tuple(n),f)
    import struct
    for f in ('caps/am_rm4_moves.vram2', 'caps/am_f_moves.vram2'):       # (family.py's early61)
        b=bytearray(open(f,'rb').read()); d=struct.unpack_from('<I',b,0x70)[0]
        struct.pack_into('<I',b,0x70,d|0x200); struct.pack_into('<H',b,0x7A,0x0D03); a=sigpy_old.fuzzy(b,'vram2'); n=sigpy.fuzzy(b,'vram2')
        M.setdefault((a[0],)+tuple(a[1]),{}).setdefault(tuple([n[0]]+n[1]),f)
    print(len(fs),'captures;',len(need),'needed;',len(M),'found; more than one new form:',sum(len(d)>1 for d in M.values()))
    miss=[need[a] for a in need if a not in M]; print('missing',miss)
    if not miss:
        def g(q,sg):
            c=M[tuple(q)]
            if len(c)==1: return list(next(iter(c)))
            for n,f in c.items():
                for f2 in F[tuple(q)]:
                    if N[f2]==n and sg==sigpy.sig(open(f2,'rb').read(),'vram2' if f2.endswith('2') else 'vram',False): return list(n)
            print('no exact capture for',need[tuple(q)],list(c.values())); return list(min(c,key=lambda n:('gi_' in c[n],c[n])))
        for v in S.values():
            if 'fuzzy' in v: v['fuzzy']=g(v['fuzzy'],v['sig'])
            if 'fuzzy_more' in v: v['fuzzy_more']=[g(q,None) for q in v['fuzzy_more']]
        json.dump(S,open('screens_refuzzy.json','w')); print('written; distinct now',len({tuple(v['fuzzy']) for v in S.values() if 'fuzzy' in v}))
