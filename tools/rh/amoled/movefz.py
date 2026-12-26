# movefz.py CAPTURE.. : their layouts -> movefz.json (presspages.py: the bag's Move mode)
import sys,json,sigpy
L=[]
for n in sys.argv[1:]:
    c,r=sigpy.fuzzy(open(f'caps/def_{n}.vram2','rb').read(),'vram2'); q=[c]+list(r)
    if q not in L: L.append(q)
json.dump(L,open('movefz.json','w')); print(len(L),'layouts')
