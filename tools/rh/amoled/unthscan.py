# unthscan.py [NAMEPART] : settled frames with light neutral areas the AMOLED theme left exactly as in Default (a screen without its page), by the
# number of 8x8 blocks; per screen half
import json,glob,os,sys; import numpy as np; from concurrent.futures import ProcessPoolExecutor; from PIL import Image
part=sys.argv[1] if len(sys.argv)>1 else ''
def last(d): F=json.load(open(d+'/index.json'))['frames']; return np.asarray(Image.open(f'{d}/{F[-1]}').convert('RGB')).astype(int)
def one(a):
    A,D=last(a),last(a.replace('am_','def_',1)); s=(np.abs(A-D).max(2)<9)&(D.min(2)>=176)&(D.max(2)-D.min(2)<40)
    b=s.reshape(48,8,32,8).sum(axis=(1,3))>=40; return a[7:],int(b[:24].sum()),int(b[24:].sum())
if __name__=='__main__':
    L=sorted(a.replace('\\','/') for a in glob.glob(f'rec/am_{part}*') if os.path.exists(a.replace('am_','def_',1)+'/index.json'))
    with ProcessPoolExecutor(6) as p: R=list(p.map(one,L,chunksize=16))
    print(len(L)); 
    for r in sorted(R,key=lambda r:-max(r[1:])):
        if max(r[1:])>=3: print(*r)
