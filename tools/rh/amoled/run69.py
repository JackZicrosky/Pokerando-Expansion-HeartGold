from fix14 import *
LO.clear(); LO.update(json.load(open("leftover_before69.json")))
p=Page('30','s30_late'); print([tuple(o1(v) for v in p.own.getpixel(q)) for q in ((185,216),(184,217))],[len(p.use[p.at(*q)['vram'],p.at(*q)['half']]) for q in ((185,216),(184,217))])
p.inplace([(184,217,14)]); p.check(); p.save()
e=LO.setdefault('62_battle_bag.png',{'px':[]})      # (69: the pressed pocket has page 62: the text layer's empty pixels there, (2,2,2))
e['px']=[[0x6205bf4,0,0,13],[0x6205c17,0,0,13],[0x6205c36,1,0,13]]
json.dump(LO,open('leftover.json','w'),indent=0)
