from fix14 import *
p=Page('72','hd_checkmoves'); p.inplace([(27,201,12),(28,201,9)],True)
q=p.at(27,201); assert q['oam']==4 and q['vram']>>9==0x6600000>>9
cd=(q['vram']&511)*2+q['half']; assert cd<1024; cd|=12<<10
w0=1|1<<4|0<<16|(cd&63)<<26; w1=10|(cd>>6)<<24
for e in range(16): p.ip[768+160+e]=R.colour(p.b,768+16+e)&0x7FFF
p.ip[768+160+12]=C(7,10,3); p.ip[768+160+9]=C(6,7,3)
b=bytearray(p.b); o=R.O_OAM+0x400+8*4+4; b[o+1]=b[o+1]&0x0F|0xA0; p.b=bytes(b)     # (the move, for the simulation)
old=p.scr; r=p.check()
p.save(); LO[p.n]['objcopy']=[[w0,w1]]; print(hex(w0),hex(w1))
json.dump(LO,open('leftover.json','w'),indent=0)
