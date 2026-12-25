# presspages.py [write] : after safpages.py - the battle's lower screens with a button pressed (the page itself stays: rhtheme/
# SamePressed): the pressed faces' colours. Captures: tb33.py (def / id / am of every button)
import json,struct,glob,re,sys,copy
sys.path.insert(0,'../../tools/rh/amoled'); import sigpy
from prs import cells,tile,w
J=json.load(open('screens.json')); C5=lambda r,g,b:r|g<<5|b<<10
BLUE=C5(5,16,25); GREEN=C5(8,26,14); DARK=C5(2,6,10)
allsig={}
for k,p in J.items():
    for g in [p['sig']]+p.get('states',[])+(p.get('alias') or []): allsig[g]=k
def setp(k,d):
    ip=dict(map(tuple,J[k]['ipatch'])); ip.update(d); J[k]['ipatch']=sorted(map(list,ip.items()))
setp('63_battle_bag_items.png',{651:0}); setp('70_battle_item_use.png',{539:0,651:0})      # (the pressed faces of an item, the arrow back)
# the blue buttons: their pressed face (row 11 entry 11) dark blue, the arrow / label stays readable. No pixel patches: a battle has ~12 KB
# of heap left, more patches and other parts of the page were left out
for k in ('64_battle_party.png','71_battle_summary.png','72_battle_check_moves.png'): setp(k,{699:DARK})
# (65: entry 10 has the same blue as 11 - the idle buttons' pixels go there)
def cellset(n): b=open('caps/%s.vram2'%n,'rb').read(); C,cc=cells(b,2); return {0x06200000+cc-0x810E0+t*32 for t,r in C if r==11}
ti=cellset('def_zpm00'); p=J['65_battle_party_menu.png']; assert dict(map(tuple,p['ipatch']))[698]==BLUE
p['vpatch']=[[a,m,f,10 if t==11 and a&~31 in ti else t] for a,m,f,t in p['vpatch']]; setp('65_battle_party_menu.png',{699:DARK})
# (a party card: black in a green outline; 524: the end of its HP bar)
setp('64_battle_party.png',{524:0,707:GREEN})
# (a move's card in CHECK MOVES has its type's outline, in entries of the same row: pressed, black with the grey rim)
setp('72_battle_check_moves.png',{715:0,707:0})
# CANCEL among the moves, its second pressed state (light blue): as the first, black in a light blue outline. Its row 4 has other colours in
# the first state - a page of its own
v=open('caps/id_imv48.vram2','rb').read(); p=copy.deepcopy(J['61_battle_moves.png']); g=sigpy.sig(v,'vram2',False); assert g not in allsig,allsig.get(g)
ip=dict(map(tuple,p['ipatch'])); ip.update({579:C5(4,4,4),589:0,577:C5(15,26,31),581:C5(15,26,31),590:0}); p['ipatch']=sorted(map(list,ip.items())); p.pop('alias',None)
c,r=sigpy.fuzzy(v,'vram2'); p.update({'sig':g,'fuzzy':[c]+r,'states':[],'fuzzy_more':[]}); J['x_61_battle_cancel_pressed.png']=p
# (with one or two moves the same page; with four, the last card is one: a page without the picture's colours for its empty place)
for n in ('id_cid18','id_cid28'):
    v=open('caps/%s.vram2'%n,'rb').read(); c,r=sigpy.fuzzy(v,'vram2'); p['fuzzy_more'].append([c]+r); p['states'].append(sigpy.sig(v,'vram2',False))
for n in ('id_pl2','id_pl3','id_pl4','id_pl5','id_pl6'):      # (the battle's Pokemon list with 2 - 6: the picture has one)
    v=open('caps/%s.vram2'%n,'rb').read(); c,r=sigpy.fuzzy(v,'vram2'); J['64_battle_party.png'].setdefault('fuzzy_more',[]).append([c]+r)
# the party with 2 - 6 Pokemon; and its menu: a page without what the picture has for the second card's empty place (its colour
# row, a corner cell); the picked card's colours are the game's own. The game's veil over the party: never (the picture has none)
for n in '23456':
    v=open('caps/id_qp%sl.vram2'%n,'rb').read(); c,r=sigpy.fuzzy(v,'vram2'); J['39_party.png'].setdefault('fuzzy_more',[]).append([c]+r)
J['39_party.png']['regs']=[[0x50,0]]
# (a move used from the menu, Surf: its blue name light on the dark button - entries 9, 10; the picture's pixels sent to 9 as a spare
# black go to entry 2, the same black)
# the Mart between its screens: the list with the next one's texts stays the list; the A and B letters stay a frame longer than
# their page; the money bar shows under the last message box while the list is loaded
J['54_mart_buy_list.png'].setdefault('states',[]).append(0x791AE2F8)
q,p,o=J['56_mart_confirm.png'],J['55_mart_quantity.png'],J['57_mart_thanks.png']
ob=lambda x:any(0x6600000+t*32<=x[0]<0x6600000+(t+4)*32 for t in (240,268))
q['vpatch']=sorted(q['vpatch']+[x for x in p['vpatch'] if ob(x)]); q['ipatch']=sorted(q['ipatch']+[x for x in p['ipatch'] if x[0] in (867,871)])
o['vpatch']=sorted(o['vpatch']+[x for x in q['vpatch'] if x[2:]==[12,10] and x[0]<0x6400000]); d=dict(map(tuple,o['ipatch'])); d[522],d[524]=0x4A0E,0x1CE7
o['ipatch']=sorted(map(list,d.items()))        # (its x as on picture 56: entry 10, the bar's 12 stays dark)
l=J['54_mart_buy_list.png']; l['vpatch']=sorted(l['vpatch']+[x for x in p['vpatch'] if ob(x)]); l['ipatch']=sorted(l['ipatch']+[x for x in p['ipatch'] if x[0] in (867,871)])
J['55_mart_quantity.png']['ipatch']+=[[883,0x5AD6],[887,0x7FFF]]   # (its A and B letters while pressed: sprite row 7)
p=J['40_party_menu.png']; d=dict(map(tuple,p['ipatch'])); assert d[34]==0==d[41] and 42 not in d
p['ipatch']=[e for e in p['ipatch'] if e[0]!=41]+[[41,12|18<<5|31<<10],[42,3|5<<5|10<<10]]
p['vpatch']=[[a_,k_,f_,2 if (f_,t_)==(4,9) else t_] for a_,k_,f_,t_ in p['vpatch']]
q=copy.deepcopy(J['40_party_menu.png']); q['states']=[]; q['fuzzy_more']=[]
q['ipatch']=[e for e in q['ipatch'] if not 48<=e[0]<80]
q['vpatch']=[e for e in q['vpatch'] if e[0]&0xFFFFFF<0x7D00]
for n in '65432':
    v=open('caps/id_qp%sm.vram2'%n,'rb').read(); c,r=sigpy.fuzzy(v,'vram2')
    if n=='6': q['sig']=sigpy.sig(v,'vram2',False); q['fuzzy']=[c]+r; assert q['sig'] not in allsig
    else: q['fuzzy_more'].append([c]+r); q['states'].append(sigpy.sig(v,'vram2',False))
J['x_40_party_menu_more.png']=q
for n in ('id_cid14','id_cid24'):      # (the menu itself with one or two moves: else it is more like the pressed one)
    v=open('caps/%s.vram2'%n,'rb').read(); c,r=sigpy.fuzzy(v,'vram2'); J['61_battle_moves.png'].setdefault('fuzzy_more',[]).append([c]+r); J['61_battle_moves.png'].setdefault('states',[]).append(sigpy.sig(v,'vram2',False))
v=open('caps/id_cid48.vram2','rb').read(); q=copy.deepcopy(p); g=sigpy.sig(v,'vram2',False); assert g not in allsig,allsig.get(g)
q['ipatch']=[e for e in q['ipatch'] if not 640<=e[0]<704]; c,r=sigpy.fuzzy(v,'vram2')
q.update({'sig':g,'fuzzy':[c]+r,'states':[],'fuzzy_more':[]}); J['x_61b_battle_cancel_pressed.png']=q
# SHIFT pressed: row 12 is full of the idle button's colours - a page of its own (as the owner's 67 for FIGHT)
t12={0x06200000+cc-0x810E0+t*32 for C,cc in [cells(open('caps/def_zpm00.vram2','rb').read(),2)] for t,r in C if r==12}
own={0x6200000+0x8000+t*32 for t in (0x1e3,0x1e4,0x1e5,0x1e6)}      # (the arrow's)
for f in '57':
    v=open('caps/id_ipm0%s.vram2'%f,'rb').read(); p=copy.deepcopy(J['65_battle_party_menu.png']); g=sigpy.sig(v,'vram2',False); assert g not in allsig
    ip=dict(map(tuple,p['ipatch'])); ip.update({704+11:0,704+3:GREEN,704+4:C5(5,5,5),704+2:C5(5,5,5)}); p['ipatch']=sorted(map(list,ip.items()))
    # (not the patches of the idle button's outline, nor the map cells they are for: rows 0-17)
    p['vpatch']=[q for q in p['vpatch'] if not(q[0]<0x6208000 and (q[0]&0x7ff)//64<18) and not(q[0]>=0x6208000 and (q[0]&~31 in t12 or (q[2]==0 and q[0]&~31 not in own)))]
    c,r=sigpy.fuzzy(v,'vram2'); p.update({'sig':g,'fuzzy':[c]+r,'states':[],'fuzzy_more':[]}); J['x_65%s_battle_shift_pressed.png'%('' if f=='5' else 'b')]=p
# its arrow pressed: the cells sent to the arrow's own tiles only while they are the idle ones (from = to: a check, rhtheme/ TilePatches)
v=open('caps/id_ipm00.vram2','rb').read(); C,cc=cells(v,2); p=J['65_battle_party_menu.png']; have={(q[0],q[1]) for q in p['vpatch']}
for h in sorted({q[0]&~1 for q in p['vpatch'] if q[0]<0x6208000}):
    e=w(v,0x810E0+h-0x6200000)                     # (the raw cell: with its mirror bits)
    for q in range(4):
        n=e>>4*q&15
        if (h+q//2,q&1) not in have: p['vpatch'].append([h+q//2,q&1,n,n])
p['vpatch']=sorted(map(list,p['vpatch']))
# the summary's texts sit in two buffers (another after each Pokemon, and from CHECK MOVES): the same page
v=open('caps/id_iw1.vram2','rb').read(); p=J['71_battle_summary.png']; g=sigpy.sig(v,'vram2',False); assert g not in allsig
c,r=sigpy.fuzzy(v,'vram2'); p.setdefault('states',[]).append(g); p.setdefault('fuzzy_more',[]).append([c]+r)
if len(sys.argv)>1: json.dump(J,open('screens.json','w'))
