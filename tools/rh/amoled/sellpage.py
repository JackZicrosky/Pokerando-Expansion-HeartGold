# sellpage.py : after family.py / gearfix.py - the shop's selling screens (how many, OK?, sold): a page of their own, its SELL / CANCEL
# buttons like the owner's BUY / CANCEL (picture 55). Captures: am_sr2..4 (selling), am_sb3 (buying)
import sys,json; sys.path.insert(0,'../../tools/rh/amoled'); sys.path.insert(0,'.')
import dsrender as R, sigpy; from PIL import Image
def scr(n):
    b=open('caps/%s.vram2'%n,'rb').read(); return b,R.screens(b,Image.open('caps/%s.png'%n).convert('RGB'))[0]
b,S=scr('am_sr2'); _,B=scr('am_sb3'); v=set()
for y in range(168,192):
    for x in range(98,256):
        q,w=S[1][y][x],B[1][y][x-1]
        if not q: continue
        i=q['idx']
        if w and i in (909,910,911) and w['idx'] in (867,871,875):      # the round A / B letters: entries of their own (one pixel left of the
            v.add((q['vram'],q['half'],i&15,{867:3,871:7,875:12}[w['idx']]))    # picture's there)
        elif i==703: v.add((q['vram'],q['half'],15,12))                 # the words: the message box is filled with their entry
J=json.load(open('screens.json'))
P={'cols':{},'regs':[],'vpatch':sorted([list(t) for t in v]),
   'ipatch':[[700,32767],[896+3,22|22<<5|22<<10],[896+7,32767],[896+12,27|27<<5|27<<10],
             [896+4,3|17<<5|14<<10],[896+5,3|14<<5|12<<10],[896+6,4|11<<5|10<<10],[896+8,4|8<<5|18<<10],[896+9,7|10<<5|22<<10],[896+10,9|12<<5|28<<10],[896+15,7|7<<5|7<<10]]}
P['ipatch'].sort(); c,r=sigpy.fuzzy(b,'vram2'); P['sig']=sigpy.sig(b,'vram2',False); P['fuzzy']=[c]+r; P['states']=[]; P['fuzzy_more']=[]
for n in ('am_sr3','am_sr4'):
    e=open('caps/%s.vram2'%n,'rb').read(); P['states'].append(sigpy.sig(e,'vram2',False)); c,r=sigpy.fuzzy(e,'vram2'); P['fuzzy_more'].append([c]+r)
# the buttons' words: the message box is filled with their entry, so their tiles take the font row the page paints white (map row 11 -> 1,
# as picture 52's page does for its own words): every tile of the buttons, for any word (CHECK, TRASH, GIVE, ..)
MAP=0x620F800; tiles=lambda rows,cols:[[MAP+2*(32*r+c)+1,1,11,1] for r in rows for c in cols]
P['vpatch']=sorted([t for t in P['vpatch'] if t[2:]!=[15,12] or t[0]>=0x6600000]+tiles((21,22),range(12,32))); P['ipatch']=[q for q in P['ipatch'] if q[0]!=700]+[[542,0],[543,32767]]
def more(P,n):
    e=open('caps/%s.vram2'%n,'rb').read(); g=sigpy.sig(e,'vram2',False); c,r=sigpy.fuzzy(e,'vram2')
    if g!=P['sig'] and g not in P.setdefault('states',[]): P['states'].append(g)
    if [c]+r not in P.setdefault('fuzzy_more',[]): P['fuzzy_more'].append([c]+r)
more(P,'bag_toss')                                    # throwing away: TRASH
J['52b_bag_sell.png']=P
# (the item box's frame: from the pocket's palette row, gen; not the picture's purple in every pocket)
J['52_bag_item_menu.png']['ipatch']=[q for q in J['52_bag_item_menu.png']['ipatch'] if q[0]!=526]
# picture 52's page for every pocket: its lines in the pocket's shade (entry 7, gen), every button's word white
M=J['52_bag_item_menu.png']; M['ipatch']=sorted(q for q in M['ipatch'] if q[0] not in (518,700)); M['link']=[[518,519]]
have={(q[0],q[1]) for q in M['vpatch']}
M['vpatch']=sorted([q for q in M['vpatch']]+[t for t in tiles((17,18,21,22),range(0,32)) if (t[0],t[1]) not in have])
M['states']=[]; M['fuzzy_more']=[]
more(M,'bag_tm')                                    # a TM: the move's facts on the upper screen
# moving an item: CANCEL
b_,_=scr('bag_move'); c,r=sigpy.fuzzy(b_,'vram2')
J['52c_bag_move.png']={'cols':{},'regs':[],'vpatch':tiles((21,22),range(24,32))+[t[:3]+[2] for t in tiles((21,22),range(10,18))],
    'ipatch':[[542,0],[543,32767]]+[q for q in J['46_bag_balls.png']['ipatch'] if 544<=q[0]<560],'sig':sigpy.sig(b_,'vram2',False),'fuzzy':[c]+r,'states':[],'fuzzy_more':[]}
json.dump(J,open('screens.json','w')); print(hex(P['sig']),[hex(s) for s in P['states']],len(P['vpatch']),sorted({(t[2],t[3]) for t in v}))
