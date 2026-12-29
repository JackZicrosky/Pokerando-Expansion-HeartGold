# dexres.py : after dexbar.py - the Pokedex list after a search (2026-12-28; no picture shows it, it kept the wrong colours: white, SEARCH and QUIT
# dark on dark): the owner's list page (28). Two maps: the cursor on the first cell (the form on the upper screen) and on a Pokemon (its INFO)
import sys,json,copy; sys.path.insert(0,'../../tools/rh/amoled'); import sigpy
J=json.load(open('screens.json')); S=json.load(open('dexres.json'))
for tag in('form','info'):
    q=copy.deepcopy(J['28_pokedex_list.png']); q['sig']=S[tag]['sig']; q['fuzzy']=S[tag]['fuzzy']; q['cols']={}; q['states']=S[tag]['states']; q['fuzzy_more']=S[tag]['fuzzy_more']
    # (the red INFO / START tab's tiles stay: the cover slides back over the results)
    if tag=='form':   # (the upper screen is the form's there: only the lower screen's data of the list)
        q['ipatch']=[e for e in q['ipatch'] if e[0]<512]; q['vpatch']=[e for e in q['vpatch'] if not e[0]>>20 in(0x62,0x66)]
    # (INFO's sprites: one palette slot and 0xCC0 bytes of tiles further on than on the list - the footprint 50 -> 51, the ball 55 -> 56; the
    # Pokemon's own is 49 or 50 there: nothing of ours in them)
    q['ipatch']=[[{804:820,895:911,882:898}.get(k,k),v] for k,v in q['ipatch'] if k!=791]
    q['vpatch']=[[e[0]+0xCC0]+e[1:] if 0x6602700<=e[0]<0x6602880 else e for e in q['vpatch'] if e[0]>>20!=0x66 or 0x6602700<=e[0]<0x6602880]
    ip=dict(map(tuple,q['ipatch'])); ip.update({int(k):v for k,v in S[tag].get('ipatch',{}).items()}); q['ipatch']=[[k,v] for k,v in ip.items()]
    vp={(a,n):[a,n,f,t] for a,n,f,t in q['vpatch']}; vp.update({(e[0],e[1]):e for e in S[tag].get('vpatch',[])}); q['vpatch']=list(vp.values())
    J['x_28_search_%s.png'%tag]=q; print(tag,len(q['ipatch']),len(q['vpatch']))
# (the list itself after a search: its palette file is loaded in another order, these two came from its load)
# (791: entry 7 of the Pokemon's own palette, white as it is in the picture's Chikorita: another Pokemon there got it white)
J['x_27_pokedex_slide.png']['ipatch']=[e for e in J['x_27_pokedex_slide.png']['ipatch'] if e[0]!=791]
q=J['28_pokedex_list.png']; q['ipatch']=[e for e in q['ipatch'] if e[0]!=791]; q['ipatch']+=[[k,v] for k,v in((25,22197),(2,32767)) if k not in [e[0] for e in q['ipatch']]]
# the search's sub-screens (ORDER .. FORM: white upper screen and dark labels, 2026-12-28): the owner's search page (74), its text cells their own
T=json.load(open('dexsub.json')); X=T.pop('search'); MAP=(0x600F,0x620E)
for tag,t in T.items():
    q=copy.deepcopy(J['74_pokedex_search.png']); q['cols']={}; q['sig'],q['fuzzy'],q['states'],q['fuzzy_more']=t['sig'],t['fuzzy'],t['states'],t['fuzzy_more']
    q['vpatch']=[e for e in q['vpatch'] if e[0]>>12 in(0x6014,0x6015,0x601B)]+t['cells']
    ip=dict(map(tuple,q['ipatch'])); ip.update({int(k):v for k,v in t['ipatch'].items()}); q['ipatch']=[[k,v] for k,v in ip.items()]
    J['x_74_%s.png'%tag]=q; print(tag,len(q['vpatch']),len(q['ipatch']))
# (and the search page's: every cell of its text, for other values than the picture's)
q=J['74_pokedex_search.png']; h={(e[0],e[1]) for e in q['vpatch']}; q['vpatch']+=[e for e in X['cells']+X['px'] if (e[0],e[1]) not in h]
# (the picture's own white pixels: four in its labels - white by themselves in the text's palette row now, no patch - and 15 on START's edge)
w={(0x60028ec,0),(0x60027ac,0),(0x6001343,1),(0x60013c0,0)}; q['vpatch']=[e for e in q['vpatch'] if (e[0],e[1]) not in w]
q['vpatch']+=[[a,h,15,2] for a,h in((0x6013e59,0),(0x6013e78,1),(0x6013e79,0),(0x6013e79,1),(0x6013e7a,0),(0x6013e98,0),(0x6013e9b,1),(0x6013eb8,0),(0x6013eb8,1),
    (0x6013eb9,0),(0x6013eb9,1),(0x6013eba,0),(0x6013e9d,1),(0x6013ebd,1),(0x6013ebe,0))]
json.dump(J,open('screens.json','w'))
# (the list coming back from the search page: its map half loaded for two frames, white grid without the page, 2026-12-28)
J['28_pokedex_list.png']['states'].append(0x698d4fcb)
json.dump(J,open('screens.json','w'))
# (the search at work, its results sliding in and the cover back over them: rhtheme/ ThemeTaskRun keeps the results' page there: the search form's
# colours on the lower screen too, the cover's on the upper one; the cover just closed: the slide's page)
A=J['74_pokedex_search.png']; q=J['x_28_search_form.png']; h={(e[0],e[1]) for e in q['vpatch']}; k=dict(map(tuple,q['ipatch'])); c=dict(map(tuple,J['27_pokedex_cover.png']['ipatch']))
q['vpatch']+=[e for e in A['vpatch'] if (e[0],e[1]) not in h and e[0]<0x06200000 and e[2:]!=[2,1]]
q['ipatch']+=[e for e in A['ipatch'] if (32<=e[0]<48 or 64<=e[0]<80 or e[0]>=784) and e[0] not in k]+[[i,c[i]] for i in(530,533)]
# (its Slowpoke in its own colours, the eyes' white entry 7, patched below: that art is loaded where no hook sees it)
for q in(A,q): q['ipatch']=[e for e in q['ipatch'] if e[0] not in(787,791,793,794,795)]+[[787,0x5abf],[791,0x7fff],[793,0x5278],[794,0x639f],[795,0x5f3f]]
q=J['x_27_pokedex_slide.png']
for g,f in json.load(open('dexclose.json')): q['states'].append(g); q['fuzzy_more'].append(f)
json.dump(J,open('screens.json','w'))
# (the bottom bar's letters, SEARCH CRY DETAILS QUIT OPEN: white from the art file on, rhtheme/ ThemePalette narc 68 file 4: no tile patches -
# half of the results page's, which had no room for the rest)
F4={8,9,17,18,19,20,22,23,24,25,28,29,30,31,34,35,36,37,41,42,43,44,48,49,50,51,52,55,56,57,58,60,61,62,63,64,65,66,67,68,69,70,71,75,76,77,78,81,82,83,84,148,149,150,151,152,153,180,181,182,183,184,185}
for n in('27_pokedex_cover.png','28_pokedex_list.png','x_27_pokedex_slide.png','x_28_search_form.png','x_28_search_info.png'):
    q=J[n]; q['vpatch']=[e for e in q['vpatch'] if not(e[2]==3 and 0x06014000<=e[0]<0x06015800 and (e[0]-0x06014000)>>5 in F4|{3,4,14,15})]
    print(n,len({e[0]>>1 for e in q['vpatch']}),'words')
json.dump(J,open('screens.json','w'))
# (the search form's art and grid, narc 68 file 58: their white is entry 3 from the file on - rhtheme/ ThemePalette -, black; the texts keep entry 2,
# white, in their own row: no patches of the texts' cells, which were wrong as soon as the form moved)
for n,q in J.items():
    if n.startswith(('74_','x_74_')):
        q['vpatch']=[e for e in q['vpatch'] if e[2:]!=[2,1] and e[:4]!=[e[0],e[1],2,3]]
        ip=dict(map(tuple,q['ipatch'])); ip.update({34:0x7fff,35:0,546:0x7fff,547:0,33:0x2d49}); q['ipatch']=[[k,v] for k,v in ip.items()]
        for k in q['cols']:
            if k.startswith('68,') and k.split('@')[0].split(',')[2] in('34','35'): q['cols'][k]=0x7fff if k.split('@')[0].endswith('34') else 0
q=J['x_28_search_form.png']; q['vpatch']=[[e[0],e[1],11,4] if e[0]>>16==0x621 and e[2:]==[11,3] else e for e in q['vpatch'] if not(e[0]>>16==0x621 and e[2:]==[2,4])]
ip=dict(map(tuple,q['ipatch'])); ip.update({33:0x2d49,34:0x7fff,35:0,36:0x5ef7,546:0x7fff,547:0,548:0x5ef7}); q['ipatch']=[[k,v] for k,v in ip.items()]
# (while the results slide in: their page without the list's text patches, 0x0600xxxx - the form's texts are in those tiles still; the Slowpoke's eyes)
g=copy.deepcopy(q); g['sig']=0x5EA4C401; g['states']=[]; g['fuzzy_more']=[]; g.pop('fuzzy',None); W=json.load(open('dexslow.json'))
B={tuple(e) for e in J['74_pokedex_search.png']['vpatch']}
g['vpatch']=[e for e in g['vpatch'] if e[0]>=0x0600E000 and tuple(e) not in B and not 0x06014000<=e[0]<0x06016400]+[list(e) for e in B if e[0]<0x06200000]+W; J['x_28_search_slide.png']=g; J['74_pokedex_search.png']['vpatch']+=W
# (the cover's ring: entry 14 from the art file on, rhtheme/ ThemePalette narc 68 file 17: 530 is the list title's white)
for n in('27_pokedex_cover.png','28_pokedex_list.png','x_27_pokedex_slide.png','x_28_search_form.png','x_28_search_info.png'):
    p=J[n]; p['ipatch']=[e for e in p['ipatch'] if e[0] not in(530,542)]+[[530,0x7fff],[542,0x421]]
    for k in p['cols']:
        if k.startswith('68,') and k.split('@')[0].split(',')[2] in('18','530') and p['cols'][k]==0x421: print(n,k)
print('results',len({e[0]>>1 for e in q['vpatch']}),'words; search',len({e[0]>>1 for e in J['74_pokedex_search.png']['vpatch']}))
json.dump(J,open('screens.json','w'))
# (the cover's slide and the list: the same patches and colours by now, one page - at the change from one to the other START was black for a frame)
a,b=J['28_pokedex_list.png'],J.pop('x_27_pokedex_slide.png'); assert {tuple(e) for e in a['vpatch']}=={tuple(e) for e in b['vpatch']} and not set(map(tuple,b['ipatch']))-set(map(tuple,a['ipatch']))
a['states']+=[b['sig']]+b['states']; a['fuzzy_more']+=[b['fuzzy']]+b['fuzzy_more']; a['cols']={**b['cols'],**a['cols']}
json.dump(J,open('screens.json','w'))
# (the list's ground and lines, not seen on the search's screens: black there already, a grey grid for a frame when the search closes)
for n,q in J.items():
    if n.startswith(('74_','x_74_')): q['ipatch']=[e for e in q['ipatch'] if e[0] not in(20,31)]+[[20,0x421],[31,0]]
print({n[:16]:len({e[0]>>1 for e in J[n]['vpatch']}) for n in('28_pokedex_list.png','x_28_search_form.png','x_28_search_info.png')})
json.dump(J,open('screens.json','w'))
# (the cover's texts, START, INFO and the strip: their entries from the art file on, rhtheme/ ThemePalette narc 68 file 1 - 15 white, 2 the outline's
# dark; only the still cover's small arrow is the other way round)
for n in('28_pokedex_list.png','x_28_search_form.png','x_28_search_info.png'):
    q=J[n]; q['vpatch']=[e for e in q['vpatch'] if not(0x6000000<=e[0]<0x6008000 and (e[0]>=0x6007000 or e[2:] in([15,2],[1,2],[1,12],[12,6])))]
for n in('27_pokedex_cover.png','28_pokedex_list.png','x_28_search_form.png','x_28_search_info.png','x_28_search_slide.png'):
    q=J[n]; q['ipatch']=[e for e in q['ipatch'] if e[0] not in(146,159)]+[[146,0xc63],[159,0x7fff]]
    for k in q['cols']:
        if k.split('@')[0] in('68,2,146','68,2,159'): q['cols'][k]=0xc63 if ',146@' in k else 0x7fff
J['27_pokedex_cover.png']['vpatch']=[[100664243,1,2,15],[100664246,1,2,15],[100664247,0,2,15],[100664247,1,15,1],[100664249,1,2,15],[100664250,0,2,15],[100664250,1,15,1],[100664251,0,15,1],[100664251,1,15,1],[100664253,0,2,15],[100664253,1,15,1],[100664254,0,15,1],[100664254,1,15,1],[100664255,0,15,1],[100664255,1,15,1],[100664265,1,2,15],[100664266,0,2,15],[100664266,1,2,15],[100664268,1,2,15],[100664269,0,2,15],[100664269,1,15,1],[100664270,0,15,1],[100664270,1,2,15],[100664272,0,2,15],[100664272,1,15,1],[100664273,0,15,1],[100664273,1,15,1],[100664274,0,15,1],[100664274,1,2,15],[100664276,0,15,1],[100664276,1,15,1],[100664277,0,15,1],[100664277,1,15,1],[100664278,0,15,1],[100664278,1,2,15],[100664280,0,15,1],[100664280,1,15,1],[100664281,0,15,1],[100664281,1,15,1],[100664282,0,15,1],[100664282,1,2,15],[100664284,0,15,1],[100664284,1,15,1],[100664285,0,15,1],[100664285,1,15,1],[100664286,0,15,1],[100664286,1,2,15]]
print({n[:16]:len({e[0]>>1 for e in J[n]['vpatch']}) for n in('27_pokedex_cover.png','28_pokedex_list.png','x_28_search_form.png','x_28_search_info.png')})
json.dump(J,open('screens.json','w'))
# (file 58's plain tiles 1 and 110, drawn in the lower screen's row 0 too - 3 is the buttons' edge there: 13, black in both rows)
F58=json.load(open('dexform.json'))
for n,q in J.items():
    if n.startswith(('74_','x_74_','x_28_search_form','x_28_search_slide')):
        q['vpatch']+=F58; k=dict(map(tuple,q['ipatch'])); k.update({13:0,45:0}); q['ipatch']=[[a,b] for a,b in k.items()]
# (row 1's 15, black before the list's page is in: the white of AREA's, SIZE's and FORMS' texts)
for n in('29_pokedex_area.png','30_pokedex_size.png','31_pokedex_forms.png'):
    q=J[n]; q['ipatch']=[e for e in q['ipatch'] if e[0]!=31]+[[31,0x7fff]]
# (the cover's SEARCH and OPEN: eight pixels of the buttons' edge the letters' tiles have, dark on picture 27, white on 28)
J['27_pokedex_cover.png']['vpatch']+=[[100745327,0,4,3],[100745327,1,4,3],[100745356,0,4,3],[100745356,1,4,3],[100745679,0,4,3],[100745679,1,4,3],[100745708,0,4,3],[100745708,1,4,3]]
json.dump(J,open('screens.json','w'))
# (the form's own drawn tile, 0x601Bxxx: its white was 3, now 2)
for n,q in J.items():
    if n.startswith(('74_','x_74_','x_28_search')): q['vpatch']=[[a,h,0,2] if a>>12==0x601b and (x,y)==(0,3) else [a,h,x,y] for a,h,x,y in q['vpatch']]
json.dump(J,open('screens.json','w'))
