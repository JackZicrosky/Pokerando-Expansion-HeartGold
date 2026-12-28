# srgen2.py : the search's sub-screens (ORDER, NAME, TYPE, HT, WT, AREA, FORM) for dexres.py, from the captures sq_o* (srs6.sh): dexsub.json
import collections; from srq import *; import sigpy
J=json.load(open('scr_pre_dexres.json'))['74_pokedex_search.png']
def cells(b):
    # every cell of the two text layers (main BG0, sub BG1) that has a tile and palette row 2: row 1 (the same colours, its white kept white)
    out=[]
    for io,bg,vr,base in((0,0,R.O_BGM,0x06000000),(0x70,1,R.O_BGS,0x06200000)):
        c=struct.unpack_from('<H',b,io+8+2*bg)[0]; m=(c>>8&31)*0x800
        for i in range(32*24):
            v=struct.unpack_from('<H',b,vr+m+2*i)[0]
            if v>>12==2 and v&1023: out.append([base+m+2*i+1,1,2,1])
    return out
MAPS=(0x600f000>>12,0x620e000>>12)
O={}
for tag,n,more in(('order','o1',('o1b',)),('name','o2',('o2b',)),('type','o3',()),('height','o4',()),('weight','o5',()),('area','o6',()),('form','o7',())):
    b=load(n)[0]; bi=load(n)[6]; c=cells(b); F=sigpy.fuzzy(bi,'vram2')
    O[tag]={'sig':json.load(open(f'caps/id_sq_{n}.json'))['sig'],'fuzzy':[F[0]]+F[1],'states':[],'fuzzy_more':[],'cells':c,'ipatch':{319:32767} if tag in('height','weight') else {}}
    for m in more:
        F2=sigpy.fuzzy(load(m)[6],'vram2'); O[tag]['states'].append(json.load(open(f'caps/id_sq_{m}.json'))['sig']); O[tag]['fuzzy_more'].append([F2[0]]+F2[1])
    print(tag,hex(O[tag]['sig']),hex(F[0]),'cells',len(c),collections.Counter(hex(e[0]>>12) for e in c))
# the search page itself: every text cell too; the picture's few black pixels on text in cells left out so far: black by their tile
b,P,D,b2,P2,A=load('s')[:6]; have={tuple(e[:2]) for e in J['vpatch']}; new=[e for e in cells(b) if tuple(e[:2]) not in have]; px=[]; nc={e[0]&~1 for e in new}
for h in(0,1):
    for y in range(192):
        for x in range(256):
            p=P[h][y][x]
            if p and p['kind']=='bg' and p['map'] in nc and p['idx']&15==2: px.append([p['vram'],p['half'],2,15 if p['vram']>>20==0x62 else 13])
O['search']={'cells':new,'px':px}; print('search: new cells',len(new),'black pixels kept',len(px))
print('74 map patches',collections.Counter((hex(e[0]>>12),e[2],e[3]) for e in J['vpatch'] if e[0]>>12 in MAPS), 'row1',[rgb(dict(map(tuple,J['ipatch'])).get(k,-1)) for k in(16+2,16+13,528+2,528+13)])
json.dump(O,open('dexsub.json','w'))
# (the value boxes keep their teal: entry 6 of the text's row; the sliders' MAX / MIN and marks white: tiles of their art, entry 15 -> 2)
for tag,n,tl in(('height','o4',(0x640ab20,0x640ab80)),('weight','o5',(0x64095e0,))):
    b=load(n)[0]
    for t in(0x64092c0,0x64092e0,0x6409300,0x6409320,0x64097c0,0x64097e0,0x6409800)+tl:
        for a in range(t,t+32):
            v=b[R.O_OBJM+a-0x06400000]; O[tag]['cells']+=[[a,h,15,2] for h in(0,1) if (v>>4*h&15)==15]
    O[tag]['ipatch'][322]=32767
for t in O:
    if t!='search': O[t]['ipatch'][22]=O[t]['ipatch'][38]=4|12<<5|15<<10
json.dump(O,open('dexsub.json','w'))
