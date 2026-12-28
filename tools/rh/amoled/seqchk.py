# seqchk.py PREFIX.. : tbQ.sh's sequences: every AMOLED lower frame as runs of the same picture; a picture that is neither the one
# before the press, a pressed button nor the last one = a slip. Shown: run length, wrong pixels against the nearer end, box
import sys,glob,collections; from PIL import Image,ImageChops
O='0123456789abcd'
def im(m,n,i): return Image.open(f'caps/{m}_{n}_{i}.png').convert('RGB').crop((0,192,256,384))
def d(a,b):
    x=ImageChops.difference(a,b).split(); x=ImageChops.lighter(ImageChops.lighter(x[0],x[1]),x[2]).point(lambda v:255 if v else 0); return x.histogram()[255],x.getbbox()
bad=0
for n in sorted({g.replace('\\','/').split('am_')[1][:-6] for q in sys.argv[1:] for g in glob.glob(f'caps/am_{q}*_0.png')}):
    F=[im('am',n,i) for i in O]; end=F[-1]; runs=[]
    for f in F:
        if runs and d(runs[-1][0],f)[0]==0: runs[-1][1]+=1
        else: runs.append([f,1])
    start=next((f for f,_ in runs if d(f,end)[0]>3000),F[0]); out=[]
    for f,c in runs:
        a,b=d(f,start),d(f,end); s,w=min((a,'start'),(b,'end'),key=lambda t:t[0][0])
        out.append('%dx%s'%(c,w if s[0]==0 else '%s~%d%s'%(w,*s)))
        bad+=s[0]!=0
    print(n,' '.join(out))
print('odd pictures',bad)
