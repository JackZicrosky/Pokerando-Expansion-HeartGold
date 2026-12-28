# satscan.py [NAMEPART] : strongly coloured pixels (red, orange, green, blue lines and icons) of a settled Default frame that are black or grey in
# the AMOLED one, by Default colour and place: an accent lost to the darkening. Uses the last frame of every recording
import json,glob,os,sys,collections; import numpy as np; from PIL import Image
part=sys.argv[1] if len(sys.argv)>1 else 'day_'; out=collections.defaultdict(list)
def last(d): F=json.load(open(d+'/index.json'))['frames']; return np.asarray(Image.open(f'{d}/{F[-1]}').convert('RGB')).astype(int)
for a in sorted(glob.glob(f'rec/am_{part}*')):
    d=a.replace('am_','def_',1)
    if not os.path.exists(d+'/index.json'): continue
    A,D=last(a),last(d); s=(D.max(2)-D.min(2)>=130)&(A.max(2)-A.min(2)<=24)
    for c in {tuple(x) for x in D[s]}:
        m=s&(D==c).all(2); n=int(m.sum())
        if n>=24:
            y,x=np.nonzero(m); out[c,tuple(int(v) for v in A[y[0],x[0]])].append((n,a.replace('\\','/')[7:],(int(x.min()),int(y.min()),int(x.max()),int(y.max()))))
for k,v in sorted(out.items(),key=lambda t:-max(x[0] for x in t[1])): v.sort(reverse=True); print(k,len(v),v[0],[x[1] for x in v[1:4]])
