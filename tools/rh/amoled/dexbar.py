# dexbar.py : after presspages.py (last) - the Pokedex' bottom bar (AREA SIZE FORMS BACK): its letters are entry 4, white, from the art file on
# (rhtheme/ ThemePalette, narc 68 file 4; gen_rh_amoled.py's rule for 68/2 entry 4), no tile patches of the AREA, SIZE and FORMS pages (29 - 31).
# Patched, they went dark for 14 frames at every change of tab (the bar stays while the page above it is loaded: no page) and on CANCEL
import json
J=json.load(open('screens.json')); T={87,88,89,90,96,97,99,100,105,106,107,108,111,112,113,114,116,117,118,119,120,121,122,135,136,137,138,139,141,160,161,162,165,166,167,168}
for k in J:
    if k[:3] in('29_','30_','31_'):
        p=J[k]; n=len(p['vpatch'])
        p['vpatch']=[v for v in p['vpatch'] if not(v[2]==3 and v[3]==1 and 0x06010000<=v[0]<0x06012000 and (v[0]-0x06010000)//32 in T)]
        p['ipatch']=[i for i in p['ipatch'] if i[0]!=1]; print(k,n,'->',len(p['vpatch'])); assert n-len(p['vpatch'])==604
json.dump(J,open('screens.json','w'))
# the OPTIONS screen with its cursor on CONFIRM or QUIT (the row's frame, main BG0, is off there: another fingerprint, 2026-12-28): its page
import copy
q=copy.deepcopy(J['35_options_menu.png']); q['sig']=0x84fef0c5; q.pop('fuzzy',None); q['cols']={}; J['x_35_options_buttons.png']=q
json.dump(J,open('screens.json','w'))
# the save's YES / NO (narc 152 file 0, rows 12 and 13): the frames with NO selected, learned as white from a picture with YES selected
# (both buttons looked alike, 2026-12-28): the palette file's (gen_rh_amoled.py's rule)
for n in('34_save_prompt.png','56_mart_confirm.png'):   # (the shop's question has the same buttons, in rows 8 and 9)
    q=J[n]; q['ipatch']=[i for i in q['ipatch'] if i[0] not in((705,725) if n[:2]=='34' else (641,661))]; q['cols']={k:v for k,v in q['cols'].items() if k.split('@')[0] not in('152,0,1','152,0,21')}
json.dump(J,open('screens.json','w'))
