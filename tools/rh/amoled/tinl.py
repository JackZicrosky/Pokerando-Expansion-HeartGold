# tinl.py TAG.. : tbL.sh's switches: distinct lower pictures in order, with a picture that is neither list nor info
import sys,re,glob; from PIL import Image
for t in sys.argv[1:]:
    G=sorted({re.sub(r'_.\.png$','',f.replace('\\','/').split('/')[-1]) for f in glob.glob(f'caps/am_{t}[01][0-7]_?.png')}); R=[]
    for g in G:
        F=[Image.open(f'caps/{g}_{i}.png').convert('RGB').crop((0,192,256,384)).tobytes() for i in '56789ab']
        a,b=F[0],F[-1]; R.append(''.join('L' if f==a else 'I' if f==b else '?' for f in F))
    print(t,len(G),R,'odd',sum('?' in r for r in R),'not switched',sum('I' not in r or len(set(r))<2 for r in R))
