# signrows.py : after blackout.py - the battle command menu's pages (66 .. 68f) borrow sprite colour rows 8 and 9 for their overlays, not 14
# and 15: the game puts the Mega sign's and the weather sign's colours there
import json
J=json.load(open('screens.json')); T={14:8,15:9}
for k,p in J.items():
    if k[:2] not in ('66','67','68') or k[2:3]=='x' or 'battle' not in k: continue
    n=0
    for q in p['ipatch']:
        r=(q[0]>>4)-48
        if r in (8,9): print('ROW IN USE',k,q)
        if r in T: q[0]=768+T[r]*16+(q[0]&15); n+=1
    for l in ('follow','own_ipatch'):
        for q in p.get(l,[]):
            r=(q[0]>>4)-48
            if r in T: q[0]=768+T[r]*16+(q[0]&15); n+=1
        if l in p: p[l].sort()
    for e in p.get('objcopy',[]):
        w0,w1=e
        if w0>>15&1: continue                                   # a tile word
        if w0>>14&1:                                            # an overlay sprite: row in bits 19-22
            if w0&1 and (w1>>19&15) in T: e[1]=w1&~(15<<19)|T[w1>>19&15]<<19; n+=1
        else: print('other entry',k,hex(w0),hex(w1))
    p['ipatch'].sort(); print(k,n,'links',p.get('link'),'regs',len(p['regs']))
json.dump(J,open('screens.json','w'))
