# regpage.py : after sellpage.py - the Pokedex page of a Pokemon just caught (id_ia3): its footprint white, as in picture 28
import sys,json; sys.path.insert(0,'../../tools/rh/amoled'); sys.path.insert(0,'.')
import sigpy
b=open('caps/id_ia3.vram2','rb').read(); c,r=sigpy.fuzzy(b,'vram2'); g=json.load(open('caps/id_ia3.json'))['sig']; print(hex(g),hex(sigpy.sig(b,'vram2',False)))
J=json.load(open('screens.json'))
J['28b_pokedex_registration.png']={'cols':{},'regs':[],'vpatch':[],'ipatch':[[256+8*16+4,32767]],'sig':g,'fuzzy':[c]+r,'states':[],'fuzzy_more':[]}
json.dump(J,open('screens.json','w'))
