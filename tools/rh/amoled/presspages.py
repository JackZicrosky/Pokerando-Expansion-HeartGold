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
def cellset(n): b=open('caps_src/%s.vram2'%n,'rb').read(); C,cc=cells(b,2); return {0x06200000+cc-0x810E0+t*32 for t,r in C if r==11}
ti=cellset('def_zpm00'); p=J['65_battle_party_menu.png']; assert dict(map(tuple,p['ipatch']))[698]==BLUE
p['vpatch']=[[a,m,f,10 if t==11 and a&~31 in ti else t] for a,m,f,t in p['vpatch']]; setp('65_battle_party_menu.png',{699:DARK})
# (a party card: black in a green outline; 524: the end of its HP bar)
setp('64_battle_party.png',{524:0,707:GREEN})
# (a move's card in CHECK MOVES has its type's outline, in entries of the same row: pressed, black with the grey rim)
setp('72_battle_check_moves.png',{715:0,707:0})
# CANCEL among the moves, its second pressed state (light blue): as the first, black in a light blue outline. Its row 4 has other colours in
# the first state - a page of its own
v=open('caps_src/id_imv48.vram2','rb').read(); p=copy.deepcopy(J['61_battle_moves.png']); g=sigpy.sig(v,'vram2',False); assert g not in allsig,allsig.get(g)
ip=dict(map(tuple,p['ipatch'])); ip.update({579:C5(4,4,4),589:0,577:C5(15,26,31),581:C5(15,26,31),590:0}); p['ipatch']=sorted(map(list,ip.items())); p.pop('alias',None)
c,r=sigpy.fuzzy(v,'vram2'); p.update({'sig':g,'fuzzy':[c]+r,'states':[],'fuzzy_more':[]}); J['x_61_battle_cancel_pressed.png']=p
# (with one or two moves the same page; with four, the last card is one: a page without the picture's colours for its empty place)
for n in ('id_cid18','id_cid28'):
    v=open('caps_src/%s.vram2'%n,'rb').read(); c,r=sigpy.fuzzy(v,'vram2'); p['fuzzy_more'].append([c]+r); p['states'].append(sigpy.sig(v,'vram2',False))
for n in ('id_pl2','id_pl3','id_pl4','id_pl5','id_pl6'):      # (the battle's Pokemon list with 2 - 6: the picture has one)
    v=open('caps_src/%s.vram2'%n,'rb').read(); c,r=sigpy.fuzzy(v,'vram2'); J['64_battle_party.png'].setdefault('fuzzy_more',[]).append([c]+r)
# the party with 2 - 6 Pokemon; and its menu: a page without what the picture has for the second card's empty place (its colour
# row, a corner cell); the picked card's colours are the game's own. The game's veil over the party: never (the picture has none)
for n in '23456':
    v=open('caps_src/id_qp%sl.vram2'%n,'rb').read(); c,r=sigpy.fuzzy(v,'vram2'); J['39_party.png'].setdefault('fuzzy_more',[]).append([c]+r)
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
    v=open('caps_src/id_qp%sm.vram2'%n,'rb').read(); c,r=sigpy.fuzzy(v,'vram2')
    if n=='6': q['sig']=sigpy.sig(v,'vram2',False); q['fuzzy']=[c]+r; assert q['sig'] not in allsig
    else: q['fuzzy_more'].append([c]+r); q['states'].append(sigpy.sig(v,'vram2',False))
J['x_40_party_menu_more.png']=q
for n in ('id_cid14','id_cid24'):      # (the menu itself with one or two moves: else it is more like the pressed one)
    v=open('caps_src/%s.vram2'%n,'rb').read(); c,r=sigpy.fuzzy(v,'vram2'); J['61_battle_moves.png'].setdefault('fuzzy_more',[]).append([c]+r); J['61_battle_moves.png'].setdefault('states',[]).append(sigpy.sig(v,'vram2',False))
v=open('caps_src/id_cid48.vram2','rb').read(); q=copy.deepcopy(p); g=sigpy.sig(v,'vram2',False); assert g not in allsig,allsig.get(g)
q['ipatch']=[e for e in q['ipatch'] if not 640<=e[0]<704]; c,r=sigpy.fuzzy(v,'vram2')
q.update({'sig':g,'fuzzy':[c]+r,'states':[],'fuzzy_more':[]}); J['x_61b_battle_cancel_pressed.png']=q
# SHIFT pressed: row 12 is full of the idle button's colours - a page of its own (as the owner's 67 for FIGHT)
t12={0x06200000+cc-0x810E0+t*32 for C,cc in [cells(open('caps_src/def_zpm00.vram2','rb').read(),2)] for t,r in C if r==12}
own={0x6200000+0x8000+t*32 for t in (0x1e3,0x1e4,0x1e5,0x1e6)}      # (the arrow's)
for f in '57':
    v=open('caps_src/id_ipm0%s.vram2'%f,'rb').read(); p=copy.deepcopy(J['65_battle_party_menu.png']); g=sigpy.sig(v,'vram2',False); assert g not in allsig
    ip=dict(map(tuple,p['ipatch'])); ip.update({704+11:0,704+3:GREEN,704+4:C5(5,5,5),704+2:C5(5,5,5)}); p['ipatch']=sorted(map(list,ip.items()))
    # (not the patches of the idle button's outline, nor the map cells they are for: rows 0-17)
    p['vpatch']=[q for q in p['vpatch'] if not(q[0]<0x6208000 and (q[0]&0x7ff)//64<18) and not(q[0]>=0x6208000 and (q[0]&~31 in t12 or (q[2]==0 and q[0]&~31 not in own)))]
    c,r=sigpy.fuzzy(v,'vram2'); p.update({'sig':g,'fuzzy':[c]+r,'states':[],'fuzzy_more':[]}); J['x_65%s_battle_shift_pressed.png'%('' if f=='5' else 'b')]=p
# its arrow pressed: the cells sent to the arrow's own tiles only while they are the idle ones (from = to: a check, rhtheme/ TilePatches)
v=open('caps_src/id_ipm00.vram2','rb').read(); C,cc=cells(v,2); p=J['65_battle_party_menu.png']; have={(q[0],q[1]) for q in p['vpatch']}
for h in sorted({q[0]&~1 for q in p['vpatch'] if q[0]<0x6208000}):
    e=w(v,0x810E0+h-0x6200000)                     # (the raw cell: with its mirror bits)
    for q in range(4):
        n=e>>4*q&15
        if (h+q//2,q&1) not in have: p['vpatch'].append([h+q//2,q&1,n,n])
# the card's edge at its middle line: its tile (0x1c9) is the blue buttons' too, and no entry is free in both rows for its light green (715).
# The card's two cells get a tile nobody uses there (0x31f), drawn as the other with that green
F,TT=0x620b920,0x620e3e0; P={(q[0],q[1]):q[3] for q in p['vpatch']}; nib=lambda a,i: v[0x810E0+a-0x6200000+i//2]>>4*(i&1)&15
assert not any(TT<=q[0]<TT+32 for q in p['vpatch'])
for i in range(64):
    t=11 if i in(33,41) else P.get((F+i//2,i&1),nib(F,i))
    if t!=nib(TT,i): p['vpatch'].append([TT+i//2,i&1,nib(TT,i),t])
for h in(0x6200a84,0x6200aba):
    e=w(v,0x810E0+h-0x6200000); assert e&0xf3ff==0xc1c9 and (h,0) not in {(q[0],q[1]) for q in p['vpatch']}; n=(e&~0x3ff)|0x31f
    p['vpatch']+=[[h+q//2,q&1,e>>4*q&15,n>>4*q&15] for q in range(4)]
p['vpatch']=sorted(map(list,p['vpatch']))
# the summary's texts sit in two buffers (another after each Pokemon, and from CHECK MOVES): the same page
v=open('caps_src/id_iw1.vram2','rb').read(); p=J['71_battle_summary.png']; g=sigpy.sig(v,'vram2',False); assert g not in allsig
c,r=sigpy.fuzzy(v,'vram2'); p.setdefault('states',[]).append(g); p.setdefault('fuzzy_more',[]).append([c]+r)
# the Trainer Card's back: the "Sign your Trainer Card?" box (row 46, only its) black; the signature, black on white in the game and dark blue on
# this black panel, white: rhtheme/ CardSignature
p=J['33_trainer_card_back.png']; p['ipatch']=[e for e in p['ipatch'] if e[0]!=751]+[[751,0]]
# the map's marker panel sliding in: the words' places are the background's (tile 2) until the sprites cover them: grey, as the four round ones' row
v=open('caps_src/id_zg7.vram2','rb').read(); p=J['37m_pokegear_marker.png']; have={(e[0],e[1]) for e in p['vpatch']}
for i in range(4096):
    if w(v,0x10E0+0xD000+2*i)==2 and (0x0600D000+2*i+1,1) not in have: p['vpatch'].append([0x0600D000+2*i+1,1,0,5])
p['vpatch'].sort()
# the Pokedex's cover sliding off the list (both on screen): the list's page, the
# cover's own tiles brought to colours that are the same in both. Row 9 of the lower screen (its layer 0): the list's black outline is the
# white of the cover's counts (entry 15 -> 2), its white 3 the title's yellow (-> 2), its grey 12 is 6 too (-> 6), its dark grey 1
# the cover's black panel (-> 12, 1 then black)
from px import at
A=J['27_pokedex_cover.png']; B=J['28_pokedex_list.png']; q=copy.deepcopy(B); q['fuzzy_more']=[]; q['states']=[]; q.pop('sig')
def row9(cap):                                      # the tiles of row 9 in the layer's map (the whole of it, on screen or not)
    v=open('caps_src/id_%s.vram2'%cap,'rb').read(); c=struct.unpack_from('<H',v,8)[0]; n=0x800*(1<<(c>>14&1))*(1<<(c>>15&1)); m=0x10E0+(c>>8&31)*0x800
    return v,{0x06000000+(c>>2&15)*0x4000+(e&1023)*32 for e in struct.unpack_from('<%dH'%(n//2),v,m) if e>>12==9}
def seen(cap):                                      # those on screen
    v=open('caps_src/id_%s.vram2'%cap,'rb').read(); return {r[3]&~31 for y in range(0,192,4) for x in range(0,256,4) for r in [at(v,0,0,x,y)] if r and r[2]>>12==9}
va,_=row9('s27'); vb,_=row9('zy5'); ca=seen('s27'); cb=seen('zy5'); only=ca-cb
new=[]
for a,h,f,t in B['vpatch']:
    if a&~31 in cb and a<0x06010000: t={3:2,12:6,1:12}.get(t,t)
    new.append([a,h,f,t])
have={(e[0],e[1]) for e in new}
new+=[[a,h,f,4 if t==1 else t] for a,h,f,t in A['vpatch'] if a>=0x06010000 and (a,h) not in have]      # (the cover's buttons: OPEN)
have={(e[0],e[1]) for e in new}
# (the list's own page: its white too from entry 2 of the row, 3 left to the title - closed again, the cover came back with a white one)
print('28 to 3:',sum(e[3]==3 and e[0]&~31 in cb for e in B['vpatch']),'elsewhere',[hex(e[0]) for e in B['vpatch'] if e[3]==3 and e[0]&~31 not in cb][:5])
B['vpatch']=[[a,h,f,2 if t==3 and a&~31 in cb else t] for a,h,f,t in B['vpatch']]; B['ipatch']=[e for e in B['ipatch'] if e[0]!=147]
text={at(va,0,0,x,y)[3]&~31 for y in range(96,106) for x in list(range(89,112))+list(range(217,240))}-cb       # (the counts' digits: any number)
for t0 in sorted(only|text|cb):
    for a in range(t0,t0+32):
        for h in (0,1):
            for f,t in ((1,12),(12,6)) if t0 in cb else ((15,2),):
                if (a,h) not in have and (t0 in text and f==15 or (vb if t0 in cb else va)[0x10E0+a-0x06000000]>>4*h&15==f): new.append([a,h,f,t])
q['vpatch']=sorted(new)
ip={e[0]:e[1] for e in A['ipatch'] if e[0] in (163,533)}; ip.update({e[0]:e[1] for e in B['ipatch']}); ip.pop(147,None); ip[156]=ip[145]; ip[145]=0
q['ipatch']=[[k,v] for k,v in ip.items()]; q['cols']={**A['cols'],**B['cols']}
for n in ('zy0','zy1','zy6','zy7','zy2'):
    v=open('caps_src/am_%s.vram2'%n,'rb').read(); g=sigpy.sig(v,'vram2',False); c,r=sigpy.fuzzy(v,'vram2')
    if g in allsig or g in q['states'] or g==q.get('sig'): print(n,'%08x'%g,'known'); continue
    if 'sig' not in q: q['sig']=g; q['fuzzy']=[c]+r
    else: q['states'].append(g); q['fuzzy_more'].append([c]+r)
J['x_27_pokedex_slide.png']=q
# (the list's page takes over while the cover's last pixels are still on screen: the same row 9 in both)
bg=[e for e in q['vpatch'] if e[0]<0x06010000]; k0={(e[0],e[1]) for e in bg}
B['vpatch']=sorted(bg+[list(e) for e in B['vpatch'] if (e[0],e[1]) not in k0]); B['ipatch']=copy.deepcopy(q['ipatch'])
# the list half drawn, coming back from an entry or the search: the list's own page (a page change there showed the game's white for 2 frames)
B.setdefault('states',[]); B.setdefault('fuzzy_more',[])
for n in ('zl1','zl3','zl4','zl5','zl6','zl7')+tuple('zv%d'%k for k in range(10)):
    v=open('caps_src/am_%s.vram2'%n,'rb').read(); g=sigpy.sig(v,'vram2',False); c,r=sigpy.fuzzy(v,'vram2')
    if g in allsig or g in B['states'] or g==B['sig'] or g in q['states'] or g==q['sig']: continue
    B['states'].append(g); B['fuzzy_more'].append([c]+r)
print('list states',len(B['states'])); print('slide page',len(text),'digit tiles',len({e[0]>>1 for e in q['vpatch']}),'words',len({e[0]>>1 for e in B['vpatch']}),len(q['vpatch']),len(q['states']),'cover-only tiles',len(only),'list',len(cb))
# the Mart's BUY / SELL / SEE YA! button texts: their outline (row 4 of the lower screen, entry 1) as in the owner's picture
q=J['53_mart_buy_sell_menu.png']; q['ipatch']=[e for e in q['ipatch'] if e[0]!=577]+[[577,0x2108]]
# (and the row's versions as its file is loaded: the title went white when SEARCH's fade came during the slide)
for q in (J['x_27_pokedex_slide.png'],J['28_pokedex_list.png']):
    for k in q['cols']:
        if k.startswith('68,2,'): q['cols'][k]={'147':0x16fe,'145':0,'156':0x14a5}.get(k.split(',')[2].split('@')[0],q['cols'][k])
# the first press stage's pages: four colours of the HP box (its bar's dark line, the EXP bar) learned wrongly from picture 67, where
# they are the game's: the bars changed for the 2-3 frames of every press
BAD={263:0x2df,264:0x2df,267:0x6d86,268:0x2529}
for n,q in J.items():
    ip=dict(map(tuple,q.get('ipatch',[])))
    if all(ip.get(k)==c for k,c in BAD.items()): print('HP box:',n); q['ipatch']=[e for e in q['ipatch'] if e[0] not in BAD]
# the field menu with its cursor (26), loaded while the theme is on (every real one but the tests' first): its files come with picture 25's
# colours, and 25's rule has been on its buttons (key entry 0x842, not 0x4aae). Those too; the chosen button, header and X as the game's
q=J['26_field_menu_cursor.png']; r=q['rules'][0]; assert r[:4]==[3,127,2,19118] and len(q['rules'])==1
q['rules']+=[[3,127,2,0x842,list(r[4]),r[5]],[3,127,2,0x4a3c,[0x6fb9,0x5f52,0x46cb,0x2a25,0x7fff],1<<3|1<<4|1<<5|1<<8|1<<15]]
q['ipatch']+=[[517,0x2203]]+[[915+i,c] for i,c in enumerate((0x3b23,0x2ea3,0x2203,0x77bc,0x737a,0x6b38,0x62f5,0x5ab3,0x5270,0x4e2e))]
# Check Moves with four moves: its own entry (alias: the page without its colours) gave the buttons red outlines when it was the first
# screen opened from the party; without it the page is found as every other state of the screen is (FuzzyFind), colours and all
J['72_battle_check_moves.png'].pop('alias',None)
# the bag's pockets: the selected item's frame and the strip behind the tabs as in the owner's pictures (bagpages.py)
for n,b in json.load(open('bagpages.json')).items():
    q=J[n]; q['vpatch']=[e for e in q['vpatch'] if not 0x6600700<=e[0]<0x6600940]+b['vpatch']; q['objcopy']=b['objcopy']; setp(n,dict(b['ipatch']))
    if [0x62001e0,0,10,2] not in q['vpatch']: q['vpatch'].append([0x62001e0,0,10,2])      # (the item panels' first corner pixel, 51)
    if any(e[0]==0x6200640 or 0x6200640<=e[0]<0x6200660 for e in b['vpatch']): q['frame']='51_bag_key_items.png'
# the save prompt: the line over its hint bar grey as in the owner's 34 (the bar's file comes with 26's dark one)
# the bag's page arrows (no picture has them): the outline of the battle bag's arrows in picture 63 - thin, grey, closed, black inside it
ARROW=[[106957236, 1, 15, 2], [106957237, 0, 15, 2], [106957237, 1, 15, 2], [106957238, 0, 15, 2], [106957238, 1, 15, 2], [106957211, 1, 15, 2], [106957240, 0, 15, 2], [106957243, 0, 15, 2], [106957214, 1, 15, 2], [106957215, 0, 15, 2], [106957247, 0, 15, 2], [106957313, 1, 15, 2], [106957314, 0, 15, 2], [106957347, 0, 15, 2], [106957316, 1, 15, 2], [106957317, 0, 15, 2], [106957351, 0, 15, 2], [106957291, 1, 15, 2], [106957320, 0, 15, 2], [106957355, 0, 15, 2], [106957294, 1, 15, 2], [106957295, 0, 15, 2], [106957359, 0, 15, 2], [106957297, 1, 15, 2], [106957298, 0, 15, 2], [106957363, 0, 15, 2], [106957301, 0, 15, 2], [106957367, 0, 15, 2], [106957304, 1, 15, 2], [106957371, 0, 15, 2], [106957308, 1, 15, 2], [106957375, 0, 15, 2], [106957408, 1, 15, 2], [106957475, 0, 15, 2], [106957412, 1, 15, 2], [106957479, 0, 15, 2], [106957483, 0, 15, 2], [106957487, 0, 15, 2], [106957491, 0, 15, 2], [106957495, 0, 15, 2], [106957499, 0, 15, 2], [106957503, 0, 15, 2], [106957603, 0, 15, 2], [106957607, 0, 15, 2]]
for n in J:
    if n[:2] in ('44','45','46','47','48','49','50','51') and '_bag_' in n: J[n]['vpatch']=[e for e in J[n]['vpatch'] if e not in ARROW]+ARROW
MARROW=[[a+(116-74)*32,h,f,t] for a,h,f,t in ARROW]                                   # (the shops' lists: the same arrow, other tiles)
for n in ('54_mart_buy_list.png','54b_mart_poor.png'):
    J[n]['vpatch']=[e for e in J[n]['vpatch'] if e not in MARROW]+MARROW; setp(n,{879:0})
setp('34_save_prompt.png',{225:0x2d6b})
# the bag's Move mode (no picture): the arrows' outline, the red frame's corner pixels red (they were purple: gaps), and the
# layouts the page is known by (movefz.json, movefz.py: the chosen item in each place) - unknown ones had CANCEL's text black
q=J['52c_bag_move.png']; q['vpatch']=[e for e in q['vpatch'] if e not in ARROW]+ARROW; setp('52c_bag_move.png',{923:0x000e,517:0x0421})
q['fuzzy_more']=json.load(open('movefz.json'))
# the battle bag's lists and items: a palette row of buttons per kind (rows 8-11, the same in the game): the pictures show
# HP/PP, the others had the game's cream edges
for n in ('63_battle_bag_items.png','70_battle_item_use.png'):
    setp(n,{i+16*k:c for i,c in J[n]['ipatch'] if 641<=i<656 for k in (1,2,3)})
# its message box: every cell's text as the owner's, not only the cells picture 34 has letters in ("a saved file." came out bold)
q=J['34_save_prompt.png']; h={(e[0],e[1]) for e in q['vpatch']}
q['vpatch']+=[[a,1,4,2] for r in range(19,23) for c in range(2,29) for a in [0x6207000+2*(32*r+c)+1] if (a,1) not in h]
q['vpatch']=[e for e in q['vpatch'] if e!=[0x620117c,0,2,9]]      # (a shadow pixel of a cell that had kept the game's row)
# the Pokegear's upper screen in skins 2-6 (no pictures: mkskins.py had left it as in Default) as the owner's skin 1: the markers'
# boxes, the white lines and frames and the signal's edge dark grey; skin 2's waves too
for g,l in zip('23456','bcdef'):
    for n in ('36%s_pokegear_phone'%l,'37%s_pokegear_map'%l,'38%s_pokegear_skins'%l):
        n+='_skin%s.png'%g
        if n not in J: continue
        setp(n,{831:0x1ce7})
        if n[:2]!='38': setp(n,{514:0x1ce7})
        if g=='2': setp(n,{731:0x1ce7,734:0x18c6})
        if n[:2]=='37': setp(n,{{'2':520,'3':520,'4':519,'5':522,'6':522}[g]:0x18c6})      # (the round boxes' rim, as skin 1's 520)
# the battle bag's buttons while pressed (two steps of tiles): their thin frame has entry 9 and their ring 6 from the moment the game
# loads that art (rh_theme_code.c ThemePalette, narc 77 file 2) - as patches of three screens they made the changes between them a frame
# late. So none here; the frame yellow as in the owner's 69, the blue back button's blue; the pocket list's rims back on entry 4
PT={(q[0]-0x6200000)//32 for q in json.load(open('pressframe.json'))}
for n in ('62_battle_bag.png','63_battle_bag_items.png','70_battle_item_use.png'):
    q=J[n]; q['vpatch']=[e for e in q['vpatch'] if not(0x6200000<=e[0]<0x6204000 and ((e[0]-0x6200000)//32 in PT or (n[:2]=='62' and e[2:]==[4,9])))]
    setp(n,{**({512+16*r+9:C5(30,22,0) for r in (8,9,10,11)} if n[:2]!='62' else {516:C5(5,5,5),521:C5(30,22,0)}),**{512+16*r+9:C5(7,18,28) for r in (2,3)}})
# the phone of skins 1 and 2 is one layout, so one page (36): its upper box's two colours are other parts in skin 2 (the box came
# out grey); the skins' own palette files have them
J['36_pokegear_phone.png']['ipatch']=[e for e in J['36_pokegear_phone.png']['ipatch'] if e[0] not in (513,514)]
setp('37f_pokegear_map_skin6.png',{521:C5(3,16,15),522:C5(3,10,9)})      # (the frame's inner glow, white in Default: the frame is dark)
if len(sys.argv)>1: json.dump(J,open('screens.json','w'))
