# swsheet.py OUT : the sweep's captures that show something else than the Pokemon Center, one of each
import glob,sys,os; from PIL import Image,ImageDraw
F=sorted(glob.glob("sweep/am_w_*.png"),key=os.path.getmtime); seen=[]; K=[]
for f in F:
    im=Image.open(f).convert('RGB'); s=im.resize((32,48)); b=s.tobytes()
    if any(sum(1 for i in range(0,len(b),3) if abs(b[i]-c[i])+abs(b[i+1]-c[i+1])+abs(b[i+2]-c[i+2])>40)<60 for c in seen): continue
    seen.append(b); K.append((os.path.basename(f)[5:-4],im))
print(len(F),len(K)); P=0
for p in range(0,len(K),16):
    O=Image.new('RGB',(8*258,796),(80,0,80)); D=ImageDraw.Draw(O)
    for i,(n,im) in enumerate(K[p:p+16]): D.text((i%8*258,i//8*398),n,(255,255,0)); O.paste(im,(i%8*258,i//8*398+12))
    O.save('%s_%d.png'%(sys.argv[1],p//16))
