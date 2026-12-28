import sys,struct,collections,json; sys.path.insert(0,'../../tools/rh/amoled'); import dsrender as R, numpy as np; from PIL import Image
rgb=lambda c:(c&31,c>>5&31,c>>10&31)
T={}
def load(n):
    if n not in T:
        o=[]
        for m in('def','am','id'):
            b=open(f'caps/{m}_sq_{n}.vram2','rb').read(); im=Image.open(f'caps/{m}_sq_{n}.png').convert('RGB'); o+=[b,R.screens(b,im)[1 if False else 0],np.asarray(im).astype(int)>>3]
        T[n]=o
    return T[n]
def show(n,box,k=8):
    b,P,A=load(n)[:3]; b2,P2,A2=load(n)[3:6]; bi,Pi,Ai=load(n)[6:9]; j=json.load(open(f'caps/id_sq_{n}.json')); C=collections.Counter(); ad={}
    for y in range(box[1],box[3]):
        for x in range(box[0],box[2]):
            p,q=P[y//192][y%192][x],P2[y//192][y%192][x]
            if p is None or q is None: continue
            t=(p['kind'],p['layer'] if p['kind']=='bg' else 'o',p['idx'],rgb(R.colour(bi,p['idx'])),tuple(int(v) for v in A[y,x]),'| am',q['kind'],q['idx'],tuple(int(v) for v in A2[y,x])); C[t]+=1; ad.setdefault(t,(hex(p['vram']),hex(q['vram'])))
    for t,c in C.most_common(k): print('   ',c,*t,*ad[t])
if __name__=='__main__':
    B={'num4':(152,196,192,212),'quit':(196,352,252,378),'name':(60,320,190,336)}
    BR={'num4':(114,196,152,212)}
    for n in('li','q','p'):
        for w,b in B.items():
            b=BR.get(w,b) if n=='p' else b; print(n,w); show(n,b)
