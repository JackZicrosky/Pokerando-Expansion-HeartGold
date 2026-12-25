# ownv.py OUT PICTURE:CAP:u|l ... : owner's Default, Default capture, owner's AMOLED, AMOLED capture, wrong pixels (shared by Default)
import sys, runpy
import numpy as np
from PIL import Image
B='D:/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/'
import glob
def q(a): return np.where(a%8==0,a>>3,np.minimum(31,np.rint(a*31/255).astype(int)))
L=sys.argv[2:]; o=Image.new('RGB',(5*260,196*len(L)),(80,0,80))
for r,s in enumerate(L):
    p,c,e=s.split(':'); y=192*(e=='l'); f=[x for x in glob.glob(B+'UI screenshots - AMOLED/'+p+'*.png')][0].replace('\\','/').split('/')[-1]
    I=[Image.open(x).convert('RGB').crop((0,y,256,y+192)) for x in (B+'UI screenshots/'+f,'caps/def_%s.png'%c,B+'UI screenshots - AMOLED/'+f,'caps/am_%s.png'%c)]
    n=[q(np.asarray(i).astype(int)) for i in I]; w=(n[0]==n[1]).all(2)&(n[2]!=n[3]).any(2)
    ys,xs=np.nonzero(w); print(s,w.sum(),[((int(x),int(yy)),tuple(map(int,n[0][yy,x])),'own',tuple(map(int,n[2][yy,x])),'am',tuple(map(int,n[3][yy,x]))) for x,yy in list(zip(xs,ys))[::max(1,len(xs)//4)]][:4])
    for k,i in enumerate(I+[Image.fromarray((w*255).astype('uint8')).convert('RGB')]): o.paste(i,(260*k,196*r))
o.save(sys.argv[1])
