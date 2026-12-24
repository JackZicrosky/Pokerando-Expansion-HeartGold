from fix14 import *
import ast
bad=[]
def fin(p,also=()):
    b=p.check(also); bad.extend((p.n,)+tuple(q) for q in b); p.save()
if 1: p=Page('24','n_nm10'); p.ip[24]=C(20,20,20); p.inplace([(34,372,8)],True); fin(p)
if 1: p=Page('28','s28'); p.inplace([(43,92,1),(44,92,1)],True); fin(p)
if 1: p=Page('31','s31'); p.inplace([(59,140,1),(60,140,1)],True); fin(p)
if 1: p=Page('34','s34'); p.ip[585]=C(11,11,11); p.inplace([(104,351,9)],True); fin(p)
if 1: p=Page('37','s37'); p.ip[537]=C(7,7,7); p.inplace([(22,71,9)],True); fin(p)
if 1: p=Page('53','k1'); p.ip[585]=C(4,4,4); p.inplace([(x,245,9) for x in (17,18,19,20,21,24,25,26,27)],True); fin(p)
if 1: p=Page('71','hd_sum'); p.ip[729]=C(30,19,12); p.inplace([(208,275,9)],True); fin(p)
if 1: p=Page('30','s30_late'); p.inplace([(187,y,2) for y in range(213,222)]); fin(p,{(187,y) for y in range(213,222)})
if 1: p=Page('40','s40'); p.inplace([(132,239,8)],shared=True); p.tilecopy([p.at(132,231)['map']],{p.tpos(132,231):1}); fin(p)
if 1: p=Page('74','x_dexsearch'); p.tilecopy([p.at(131,281)['map']],{p.tpos(131,281):3}); fin(p)
if 1: p=Page('67','e_fp0_2','e_fp0_3'); p.ip[532]=C(11,11,11); p.tilecopy([p.at(24,313)['map']],{p.tpos(24,313):4}); fin(p)
def fight(n,m):
    p=Page(n,m); w=lambda x,y:tuple(o1(v) for v in p.own.getpixel((x,y)))
    for y0,rows,n_ in ((248,range(248,256),14),(280,range(280,288),11)): p.inplace([(32,y,n_) for y in rows],shared=True)
    ent={(29,7,7):12,(31,13,13):14,(4,4,4):5,(17,8,8):9,(24,12,12):11,(1,1,1):8}
    for y0 in (240,304):
        cells=[p.at(32,y0+3)['map'],p.at(223,y0+3)['map']]; want={}
        for y in range(y0,y0+8):
            for x in range(32,40):
                if (p.at(x,y) or {}).get('map')==cells[0] and w(x,y) in ent: want[p.tpos(x,y)]=ent[w(x,y)]
        p.tilecopy(cells,want)
    fin(p)
fight('66','e_cmd'); fight('68','s2_bpi4_2')
if not bad: json.dump(LO,open('leftover.json','w'),indent=0); print('saved')
else: print('BAD',len(bad))
