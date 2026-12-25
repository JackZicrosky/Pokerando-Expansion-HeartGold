# nomask.py [PICTURE..] : the proof without any mask or exception: per owner picture, the recording's AMOLED frame and Default frame with
# the fewest wrong pixels, each screen apart. wrong = recoloured pixels not the owner's colour + kept pixels not what Default shows
import sys, os, json, re, numpy as np
from PIL import Image
B='D:/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/'; M=json.load(open('matches.json'))
def P(n,s,d): p='synth/%s/%s'%(s,n); return p if os.path.exists(p) else B+d+n
def qo(p): a=np.asarray(Image.open(p).convert('RGB')).astype(int); r=np.where(a%8==0,a>>3,np.minimum(31,np.rint(a*31/255).astype(int))); return r[...,0]|r[...,1]<<5|r[...,2]<<10
def q(p): a=np.asarray(Image.open(p).convert('RGB')).astype(int)>>3; return a[...,0]|a[...,1]<<5|a[...,2]<<10
def rec(m,c):
    d='rec/%s_px_%s/'%(m,c)
    if not os.path.exists(d+'index.json'): return []
    return [q(d+f) for f in sorted(set(json.load(open(d+'index.json'))['frames']))]
def near(c):
    m=re.match(r'(.*?)(\d+)$',c); o=[c]
    if m: o+=['%s%0*d'%(m.group(1),len(m.group(2)),int(m.group(2))+k) for k in(-1,1) if int(m.group(2))+k>=0]
    return o
for n in sys.argv[1:] or sorted(M):
    od,oa=qo(P(n,'Default','UI screenshots/')),qo(P(n,'AMOLED','UI screenshots - AMOLED/')); ch=od!=oa; best={}
    for c in near(M[n]):
        A,D=rec('am',c),rec('def',c)
        for k,sl in(('up',slice(0,192)),('low',slice(192,384))):
            uA=list({a[sl].tobytes():a[sl] for a in A}.values()); uD=list({d[sl].tobytes():d[sl] for d in D}.values()); C=ch[sl]
            for a in uA:
                w1=C&(a!=oa[sl])
                for d in uD:
                    sit=C&(d!=od[sl]); w=(w1|(~C&(a!=d))); s=int(sit.sum())+int(w.sum())
                    if k not in best or s<best[k][0]:
                        y,x=np.nonzero(w); best[k]=(s,int(sit.sum()),int(w.sum()),(int(x.min()),int(y.min()),int(x.max())+1,int(y.max())+1) if len(x) else '')
    if any(best.get(k,(1,))[0] for k in('up','low')): print('%-38s %-13s up %s  low %s'%(n,M[n],best.get('up',('none',))[1:],best.get('low',('none',))[1:]),flush=True)
