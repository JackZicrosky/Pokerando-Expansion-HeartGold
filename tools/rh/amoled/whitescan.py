# whitescan.py [HOURS] : AMOLED recordings made in the last HOURS: states of the lower screen shown for under 12 frames whose light,
# grey pixels (white boxes, light panels) are far more than in the lasting states before AND after them
import json,os,sys,glob,time
from PIL import Image
import numpy as np
H=float(sys.argv[1]) if len(sys.argv)>1 else 24
def light(d,f):
    a=np.asarray(Image.open(f'rec/{d}/{f}').convert('RGB').crop((0,192,256,384))).astype(int)
    return int(((a.min(2)>100)&(a.max(2)-a.min(2)<40)).sum())
for p in sorted(glob.glob('rec/am_*/index.json')):
    if time.time()-os.path.getmtime(p)>H*3600: continue
    d=p.replace('\\','/').split('/')[1]
    if d.startswith('am_px'): continue
    ix=json.load(open(p))['frames']; runs=[]; c={}
    for i,f in enumerate(ix):
        if f not in c: c[f]=light(d,f)
        if runs and abs(runs[-1][2]-c[f])<150: runs[-1][1]=i
        else: runs.append([i,i,c[f]])
    for a,b,e in zip(runs,runs[1:],runs[2:]):
        if b[1]-b[0]<12 and b[2]>max(a[2],e[2])+600: print(d,b[0],b[1],a[2],b[2],e[2])
