# tile patches whose "from" entry is still in the live capture's VRAM
import json,os,sys,collections
sys.path.insert(0,'../../tools/rh/amoled'); import dsrender as R
S=json.load(open('screens.json')); M=json.load(open('matches.json')); g=collections.defaultdict(list)
for n in S: g[S[n]['sig']].append(n)
def off(a):
    for lo,hi,o in((0x6000000,0x6080000,R.O_BGM),(0x6200000,0x6220000,R.O_BGS),(0x6400000,0x6440000,R.O_OBJM),(0x6600000,0x6620000,R.O_OBJS)):
        if lo<=a<hi: return o+a-lo
for n in sorted(S):
    p='caps_live/am_%s.vram2'%M.get(n,'?')
    if not os.path.exists(p) or not S[n].get('vpatch'): continue
    b=open(p,'rb').read(); un=[];ap=0;oth=0
    for a,h,fr,to in S[n]['vpatch']:
        v=b[off(a)]>>(4*h)&15
        if v==to: ap+=1
        elif v==fr: un.append((hex(a),h,fr,to))
        else: oth+=1
    print(n[:28],'applied',ap,'unapplied',len(un),'other',oth,un[:7] if un else '', [x[:12] for x in g[S[n]['sig']] if x!=n])
