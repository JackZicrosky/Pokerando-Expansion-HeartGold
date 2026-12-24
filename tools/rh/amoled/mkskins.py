# test tool: Pokegear skins 2-6 (the owner drew skin 1: 36-38) as pictures for learn.py (synth/): the palette file's colours, and
# what needs a tile patch: the white numbers and Y / X circles of the owner's 38 and 37, skin 6's outline corners dark
from sksim import *
A='D:/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/UI screenshots'
W=(248,248,248); wh=lambda p:t5(p)==(31,31,31)
o=lambda nm:(Image.open(A+'/'+nm).convert('RGB'),Image.open(A+' - AMOLED/'+nm).convert('RGB'))
def shape(nm,box):
    d,a=o(nm); return [(x,y) for y in range(box[1]+192,box[3]+192) for x in range(box[0],box[2]) if wh(a.getpixel((x,y))) and min(t5(d.getpixel((x,y))))>=27]
DIG=[shape('38_pokegear_skins.png',(x,y,x+20,y+20)) for x in (38,118,198) for y in (34,106)]
CIR=[shape('37_pokegear_map.png',(214,y,250,y+18)) for y in (20,95)]
def comps(im,box,col):
    S={(x,y) for y in range(box[1],box[3]) for x in range(box[0],box[2]) if t5(im.getpixel((x,y)))==col}; out=[]
    while S:
        st=[S.pop()]; c=list(st)
        while st:
            x,y=st.pop()
            for q in ((x+a,y+b) for a in (-1,0,1) for b in (-1,0,1)):
                if q in S: S.remove(q); st.append(q); c.append(q)
        out.append(c)
    return out
for g in range(2,7):
    for w in ('phone','map','skins'):
        if w=='phone' and g not in (3,6): continue
        k='y_g%d%s'%(g,w); d=fr('def',k); a,un=sim(k); a.paste(d.crop((0,0,256,192)),(0,0)); n=0; off=[]
        for s in (DIG if w=='skins' else CIR if w=='map' else []):
            best=max(((sum(min(t5(d.getpixel((x+dx,y+dy))))>=27 for x,y in s if x+dx<256),-abs(dx)-abs(dy),dx,dy) for dx in ((0,) if w=='skins' else range(-4,5)) for dy in ((0,) if w=='skins' else range(-6,14))))
            off.append((best[0]-len(s),best[2:])); 
            if best[0]<len(s)-1: continue
            for x,y in s:
                if min(t5(d.getpixel((x+best[2],y+best[3]))))>=27: a.putpixel((x+best[2],y+best[3]),W); n+=1
        if g==3 and w=='phone':                       # (the arrows black, as the owner's: dark grey on dark grey otherwise)
            for c in comps(d,(233,214,253,322),(4,4,4)):
                if len(c)<60: continue                # (the rivet between them)
                for q in c: a.putpixel(q,(0,0,0)); n+=1
        if g==6:
            for box in ((0,352,256,384),(228,192,256,352)) if w=='phone' else ((0,352,256,384),):
                for c in comps(d,box,(4,23,22)):
                    if len(c)<=6:
                        for q in c: a.putpixel(q,(8,40,40)); n+=1
        nm='%d_pokegear_%s_skin%d.png'%({'phone':36,'map':37,'skins':38}[w],w,g); nm=nm.replace('_','%s_'%'abcdef'[g-1],1)
        d.save('synth/Default/'+nm); a.save('synth/AMOLED/'+nm); print(nm,'patched',n,off)
