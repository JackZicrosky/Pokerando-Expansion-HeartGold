import json,struct,collections,sys,numpy as np
from PIL import Image
B='D:/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/UI screenshots - AMOLED/'
N={0:'44_bag_items.png',1:'45_bag_medicine.png',2:'46_bag_balls.png',3:'47_bag_tms.png',4:'48_bag_berries.png',5:'49_bag_mail.png',6:'50_bag_battle_items.png',7:'51_bag_key_items.png'}
qo=lambda p:(lambda a:np.where(a%8==0,a>>3,np.minimum(31,np.rint(a*31/255).astype(int))))(np.asarray(Image.open(p).convert('RGB')).astype(int))
SZ={(0,0):(8,8),(0,1):(16,16),(0,2):(32,32),(0,3):(64,64),(1,0):(16,8),(1,1):(32,8),(1,2):(32,16),(1,3):(64,32),(2,0):(8,16),(2,1):(8,32),(2,2):(16,32),(2,3):(32,64)}
def objs(v):
    r=[]
    for s in range(128):
        a0,a1,a2=struct.unpack_from('<HHH',v,0xce0+8*s)
        if a0>>8&3==2: continue
        if (a0>>8&3)==2: continue
        x=a1&511; x-=512*(x>=256); y=a0&255; y-=256*(y>=192); w,h=SZ[(a0>>14,a1>>14)]
        r.append((s,x,y,w,h,a1>>12&1,a1>>13&1,a2&1023,a2>>12,a0>>13&1,a2>>10&3))
    return r
def px(v,o,x,y,bound):
    s,ox,oy,w,h,hf,vf,t,p,c8,pr=o; dx,dy=x-ox,y-oy
    if not(0<=dx<w and 0<=dy<h): return None
    if hf: dx=w-1-dx
    if vf: dy=h-1-dy
    a=0xe10e0+(t*bound)+((dy//8)*(w//8)+dx//8)*32+(dy%8)*4+(dx%8)//2
    if a>=len(v): return None
    return v[a]>>(4*(dx&1))&15
if __name__=='__main__':
    for i in N:
        v=open(f'caps/def_n1_{i}.vram2','rb').read(); va=open(f'caps/am_n1_{i}.vram2','rb').read(); disp=struct.unpack_from('<I',v,0x70)[0]; bound=32<<(disp>>20&3)
        O=objs(v); oa=qo(B+N[i])[192:]; F=[o for o in O if o[8]==9]; FA=[o for o in objs(va) if (o[1],o[2]) in {(f[1],f[2]) for f in F}]
        A=np.asarray(Image.open(f'caps/am_n1_{i}.png').convert('RGB')).astype(int)[192:]>>3
        PA=struct.unpack_from('<1024H',va,0xe0)
        if i==0: print('bound',bound,'def frame',F); print('am',FA)
        C=collections.defaultdict(collections.Counter)
        for f in F:
            for y in range(max(0,f[2]),f[2]+f[4]):
                for x in range(max(0,f[1]),min(256,f[1]+f[3])):
                    e=px(v,f,x,y,bound)
                    if e: C[(e,'bot' if f[6] else 'top')][(tuple(map(int,oa[y,x])),tuple(map(int,A[y,x])))]+=1
        print(i,{k:dict(c.most_common(3)) for k,c in sorted(C.items())})
