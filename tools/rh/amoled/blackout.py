# blackout.py : after regpage.py - "You hurry to the Pokemon Center" after a lost battle (id_iz3): the game has every colour white there and
# draws the words with the message font (white in AMOLED): black behind them, both screens
import sys,json; sys.path.insert(0,'../../tools/rh/amoled'); sys.path.insert(0,'.')
import sigpy
b=open('caps/id_iz3.vram2','rb').read(); c,r=sigpy.fuzzy(b,'vram2'); g=json.load(open('caps/id_iz3.json'))['sig']
J=json.load(open('screens.json'))
J['x_blackout.png']={'cols':{},'regs':[],'vpatch':[],'ipatch':[[0,0],[512,0]],'sig':g,'fuzzy':[c]+r,'states':[],'fuzzy_more':[]}
json.dump(J,open('screens.json','w')); print(hex(g),len(J))
