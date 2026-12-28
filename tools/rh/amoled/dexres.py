# dexres.py : after dexbar.py - the Pokedex list after a search (2026-12-28; no picture shows it, it kept the wrong colours: white, SEARCH and QUIT
# dark on dark): the owner's list page (28). Two maps: the cursor on the first cell (the form on the upper screen) and on a Pokemon (its INFO)
import sys,json,copy; sys.path.insert(0,'../../tools/rh/amoled'); import sigpy
J=json.load(open('screens.json')); S=json.load(open('dexres.json'))
for tag in('form','info'):
    q=copy.deepcopy(J['28_pokedex_list.png']); q['sig']=S[tag]['sig']; q['fuzzy']=S[tag]['fuzzy']; q['cols']={}; q['states']=S[tag]['states']; q['fuzzy_more']=S[tag]['fuzzy_more']
    q['vpatch']=[e for e in q['vpatch'] if e[0]>>5 not in S['drop']]   # (the red INFO / START tab's tiles: not there)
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
