# The battle command menu's button stages (66: not pressed, 67* FIGHT, 68* BAG / POKeMON / RUN) are one screen in several
# frames: the same palettes and tile graphics, other tile maps. Each stage's page also gets the colours of the entries it
# doesn't show itself but another stage does, so a map that comes a frame before its page is in the owner's colours; and
# the overlay sprites' tiles and colours are laid out once for all of them (a stage's own sprites, the same picture always
# in the same tile), so changing pages never redraws a tile that shows. Run after learn.py, on screens.json (again: the
# same result). The stages made by mkpress.py also get 68's leftover tile patches (FIGHT's red edges: the same tiles), and
# their overlay pixels from the simulation (famsim.py) against their pictures; 66, 67, 68: overlays.json (overlay.py)
import json, os, sys, collections
sys.path.insert(0, '.')
import dsrender as R
from PIL import Image
import famsim, sigpy
S = json.load(open('screens.json')); M = json.load(open('matches.json')); OV = json.load(open('overlays.json'))
FAM = [k for k in S if k[:2] in ('66', '67', '68')]
T = {k: k.split('_')[0] for k in FAM}
ORDER = {'66': ['67', '68', '68c', '68e'], '67': ['67b', '66'], '67b': ['67', '66'], '68': ['68b', '66'], '68b': ['68', '66'],
         '68c': ['68d', '66'], '68d': ['68c', '66'], '68e': ['68f', '66'], '68f': ['68e', '66']}
by = {v: k for k, v in T.items()}
o1 = lambda v: v >> 3 if v % 8 == 0 else min(31, round(v * 31 / 255))
q = lambda p: tuple(o1(v) for v in p)

L = json.load(open('leftover.json'))
lp = [e for e in L[by['68']]['px']]
for t in ('68b', '68c', '68d', '68e', '68f'):
    v = S[by[t]]['vpatch']; have = {(a, h) for a, h, _, _ in v}
    S[by[t]]['vpatch'] = sorted(v + [e for e in lp if (e[0], e[1]) not in have])

vis, vb = {}, {}
for n in FAM:
    c = next(p + M[n] for p in ('caps/def_', 'capsd/def_', 'caps/id_') if os.path.exists(p + M[n] + '.vram2'))
    vb[n] = b = open(c + '.vram2', 'rb').read()
    u = set()
    for eng in R.render(b):
        for row in eng:
            for p in row:
                if p is None: continue
                u.add(p['idx'])
                if p.get('effect') and p.get('below') and p['below'].get('idx') is not None: u.add(p['below']['idx'])
    vis[n] = u

# the overlay sprites
px = {}
for t in ('66', '67', '68'):
    o = OV[by[t]]; col = {i - 768: (c & 31, c >> 5 & 31, c >> 10 & 31) for i, c in o['ipatch']}
    w = {a >> 16: b for a, b in o['objcopy'] if a >> 15 & 1}; d = {}
    for a, b in o['objcopy']:
        if a >> 14 & 1:
            tl, x0, y0, r = b >> 9 & 1023, b & 511, a >> 16 & 255, b >> 19 & 15
            for yy in range(8):
                for xx in range(8):
                    v = w.get(tl * 8 + yy, 0) >> 4 * xx & 15
                    if v: d[x0 + xx, y0 + yy] = col[r * 16 + v]
    px[t] = d
_, ba = famsim.base(S)
for t in ('67b', '68b', '68c', '68d', '68e', '68f'):
    n, b, im = ba[t]; ip = {}
    for u in [t] + ORDER[t] + ['68', '66']:
        for i, c in S[by[u]].get('own_ipatch', S[by[u]]['ipatch']):
            if u in (t, *ORDER[t][:1]) or i not in vis[n]: ip.setdefault(i, c)
    b1, s1 = famsim.draw(b, S[n]['vpatch'], ip.items())
    px[t] = {(x, y): w for x, y, w, *_ in famsim.wrong(b1, s1, im) if (t == '67b' and y > 100) or (x, y) in px['68']}
# (a sprite pixel on one of the panels behind the buttons follows the place's background like the panel does: it goes by
# what lies under the panel there - the field, or the circle's lines: rhtheme/ IdxWantC, 0: a colour that stays)
FOLLOW = {523: 1, 522: 2, 521: 3}
SCR = {n: famsim.draw(ba[T[n]][1], S[n]['vpatch'], S[n].get('own_ipatch', S[n]['ipatch']))[1] for n in FAM}
# the palette entries of each stage that follow the place: shown on layer 1, the panels (half see-through in Default); an
# entry the buttons on layer 0 use too stays (their shaded edges took the place's colour)
FK = {}
for n in FAM:
    use = collections.defaultdict(collections.Counter)
    for r in SCR[n]:
        for p in r:
            if p and p['kind'] == 'bg' and p['idx'] >= 528:
                use[p['idx']][FOLLOW.get((p.get('below') or {}).get('idx'), 0) if p['layer'] == 1 else 0] += 1
    own = dict(map(tuple, S[n].get('own_ipatch', S[n]['ipatch'])))
    FK[n] = {i: c.most_common(1)[0][0] for i, c in use.items() if own.get(i, 0) & 0x7FFF}
for t in px:
    n, b, im = ba[t]; scr = SCR[n]; cnt = collections.Counter()
    for (x, y), c in px[t].items():
        p = scr[y][x]; k = 0
        if p and p['kind'] == 'bg' and p['layer'] == 1 and FK[n].get(p['idx']):
            k = FOLLOW.get((p.get('below') or {}).get('idx'), 0)
        px[t][x, y] = tuple(c[:3]) + (k,); cnt[k, p and p['layer'], p and p['idx'] in FOLLOW] += 1
    print(t, 'overlay pixels by what they follow', dict(cnt))
cells = collections.defaultdict(dict)                 # (page, cell) -> pixels
for t, d in px.items():
    for (x, y), c in d.items(): cells[t, x // 8, y // 8][x % 8, y % 8] = c
pic = {k: tuple(sorted(v.items())) for k, v in cells.items()}
used_rows, busy = set(), set()
SZ = {(0, 0): 1, (0, 1): 4, (0, 2): 16, (0, 3): 64, (1, 0): 2, (1, 1): 4, (1, 2): 8, (1, 3): 32, (2, 0): 2, (2, 1): 4, (2, 2): 8, (2, 3): 32}
for n in FAM:
    b = vb[n]; assert (R.u32(b, R.O_IOS) >> 20 & 3) == 0, 'OBJ mapping'
    for k in range(128):
        a0, a1, a2 = (R.u16(b, R.O_OAM + 0x400 + 8 * k + 2 * w) for w in range(3))
        if (a0 & 0x300) == 0x200 or (a0 & 255) == 192: continue
        used_rows.add(a2 >> 12); s = a2 & 1023; busy |= set(range(s, s + SZ[a0 >> 14, a1 >> 14]))
    busy |= {k for k in range(512) if any(b[R.O_OBJS + 32 * k:R.O_OBJS + 32 * k + 32])}
    used_rows |= {(i - 768) // 16 for i, _ in S[n]['ipatch'] if i >= 768 and not (i in dict(OV.get(n, {}).get('ipatch', [])))}
rows = []                                              # colour sets, a palette row each
where = {}
for p in sorted(set(pic.values()), key=lambda p: -len({c for _, c in p})):
    cs = {c for _, c in p}
    r = min((r for r in range(len(rows)) if len(rows[r] | cs) <= 15), key=lambda r: len(cs - rows[r]), default=None)
    if r is None: rows.append(set()); r = len(rows) - 1
    rows[r] |= cs; where[p] = r
free = [r for r in range(15, 0, -1) if r not in used_rows]
print('pixels', {t: len(d) for t, d in px.items()}, 'pictures', len(where), 'colour rows', [len(r) for r in rows], 'free rows', free)
assert len(rows) <= len(free)
ent = [{c: i + 1 for i, c in enumerate(sorted(r))} for r in rows]
tiles, t0 = {}, 511
for p in sorted(where, key=lambda p: (where[p], p)):
    while t0 in busy: t0 -= 1
    tiles[p] = t0; t0 -= 1
print('tiles', 511, 'to', t0 + 1)
ovpal = {768 + free[r] * 16 + i: c[0] | c[1] << 5 | c[2] << 10 | (0x20000000 | c[3] - 1 << 26 if c[3] else 0) for r, e in enumerate(ent) for c, i in e.items()}
new = {}; took = set()
for n in FAM:
    t = T[n]; oc = [e for e in S[n].get('objcopy', []) if not e[0] >> 14 & 3 or e[0] >> 12 & 1]
    for (t2, cx, cy), p in sorted(pic.items()):
        if t2 != t: continue
        r, tl = where[p], tiles[p]; w = [0] * 8
        for (x, y), c in p: w[y] |= ent[r][c] << 4 * x
        oc += [[1 << 15 | 1 | (tl * 8 + k) << 16, v] for k, v in enumerate(w) if v]
        oc.append([1 << 14 | 1 | cy * 8 << 16, cx * 8 | tl << 9 | free[r] << 19])
    S[n]['objcopy'] = oc
    ip = {i: c for i, c in S[n].get('own_ipatch', S[n]['ipatch']) if i not in dict(OV.get(n, {}).get('ipatch', []))}
    S[n]['own_ipatch'] = sorted(ip.items()); new[n] = dict(ip)
# (what each stage shows with its patches and colours: an entry it only pins gives way to a stage that shows it)
pv = {}
for n in FAM:
    _, b, im = ba[T[n]]
    pv[n] = {p['idx'] for r in SCR[n] for p in r if p}
for n in FAM:
    add = 0; src = {i: n for i, _ in S[n]['own_ipatch']}
    for t in ORDER[T[n]]:
        for i, c in S[by[t]]['own_ipatch']:
            if i in new[n] and new[n][i] != c and i not in pv[n] and i in pv[by[t]] and (n, i) not in took:
                new[n][i] = c; src[i] = by[t]; took.add((n, i))
    for t in ORDER[T[n]] + [T[m] for m in FAM]:
        m = by[t]
        for i, c in S[m]['own_ipatch']:
            if i not in new[n] and i not in vis[n]: new[n][i] = c; src[i] = m; add += 1
    S[n]['follow'] = sorted([i, FK[m][i]] for i, m in src.items() if FK[m].get(i) and i < 768)
    new[n].update(ovpal)
    clash = [i for i, c in S[n]['own_ipatch'] for m in [by[ORDER[T[n]][0]]] if new[n][i] == c and dict(map(tuple, S[m]['own_ipatch'])).get(i, c) != c and i in pv[m]]
    S[n]['ipatch'] = sorted([i, c] for i, c in new[n].items())
    print(T[n], 'follow', len(S[n]['follow']), [e for e in S[n]['follow'] if not (608 <= e[0] < 688 or 736 <= e[0] < 752) or e[1] > 1]); print(T[n], 'ipatch', len(S[n]['own_ipatch']), '->', len(S[n]['ipatch']), 'objcopy', len(S[n]['objcopy']), 'gave way', sum(a == n for a, _ in took), 'other colour in the next stage', clash)
# the moves screen: the game copies its maps while the battle menu's empty layer 1 is still on, and changes the layer's register
# after: that fingerprint shows the same page (else the moves' frames stood a frame in the menu's colours). Another number of
# moves: the same through the fuzzy list
import struct
def early61(f):
    b = bytearray(open(f, 'rb').read())
    d = struct.unpack_from('<I', b, 0x70)[0]; assert d & 0xF00 == 0x500 and struct.unpack_from('<H', b, 0x7A)[0] == 0x0D01, f
    struct.pack_into('<I', b, 0x70, d | 0x200); struct.pack_into('<H', b, 0x7A, 0x0D03); return bytes(b)
p61 = S['61_battle_moves.png']; p61['states'] = []; p61['fuzzy_more'] = []
for f in ('caps/am_rm4_moves.vram2', 'caps/am_f_moves.vram2'):
    b = early61(f); g = sigpy.sig(b, 'vram2', False)
    if g not in p61['states']:
        p61['states'].append(g); c, r = sigpy.fuzzy(b, 'vram2'); p61['fuzzy_more'].append([c] + r)
print('61 states', p61['states'])
# the shops' item description (upper screen) is written with the field's window row, main row 13, entry 15: black after a
# menu was open (gen: the font's plain version), so the shop's pages carry its white. The seal shop (no page number): 54's page
for n_ in S:
    if n_[:3] in ('54_', '55_', '56_', '57_'):
        assert 223 not in [q[0] for q in S[n_]['ipatch']], n_
        S[n_]['ipatch'] = sorted(S[n_]['ipatch'] + [[223, 32767]])
c, r = sigpy.fuzzy(open('caps/am_sc_seal1.vram2', 'rb').read(), 'vram2')
S['54_mart_buy_list.png']['fuzzy_more'] = [[c] + r]
# the shops' text rows by their place, not by their content (row versions): the field's message row and window row (main rows
# 12, 13) hold the same colours, were changed with them and stayed so after the shop (a white "Please come again!" box)
def shop_rows(S):
    for n_ in S:
        if n_[:3] in ('54_', '55_', '56_', '57_'):
            for k_ in [k_ for k_ in S[n_]['cols'] if k_.startswith('16,8,') and k_.endswith('@14011') or k_.startswith('16,7,') and k_.endswith('@14014')]:
                del S[n_]['cols'][k_]
    ip_ = dict(map(tuple, S['54_mart_buy_list.png']['ipatch'])); ip_.update({703: 32767, 702: 9477})
    S['54_mart_buy_list.png']['ipatch'] = sorted([i, c] for i, c in ip_.items())
shop_rows(S)
# "You don't have enough money / points": the buy list with a message over its Money line (row 43 is then the message's fill): a
# page of its own, 54's but for that
def poor_page(S, cap):
    S['57_mart_thanks.png'].pop('fuzzy_more', None)
    import copy
    q_ = copy.deepcopy(S['54_mart_buy_list.png']); q_.pop('fuzzy_more', None); q_.pop('states', None)
    b_ = open(cap, 'rb').read(); c_, r_ = sigpy.fuzzy(b_, 'vram2')
    q_['sig'] = sigpy.sig(b_, 'vram2', False); q_['fuzzy'] = [c_] + r_
    q_['ipatch'] = [p_ for p_ in q_['ipatch'] if p_[0] not in (702, 703)]
    S['54b_mart_poor.png'] = q_
poor_page(S, 'caps/am_sc_poor2.vram2')
# every number of items in the list (regions 26-29 of the screen), for the list and for the message over it
def shop_sizes(S, d):
    fz_ = lambda n_: (lambda t_: [t_[0]] + t_[1])(sigpy.fuzzy(open(d + 'caps/am_%s.vram2' % n_, 'rb').read(), 'vram2'))
    L_ = [fz_(n_) for n_ in ('mt00', 'mt01', 'mt08', 'mt11', 'mt03')]
    A_, B_ = S['54_mart_buy_list.png'], S['54b_mart_poor.png']
    A_['fuzzy_more'] = [q_ for q_ in L_ if q_ != A_['fuzzy']] + [fz_('sc_seal1')]
    p_ = fz_('sc_poor2'); B_['fuzzy_more'] = []
    for q_ in L_:
        v_ = p_[:27] + q_[27:31] + p_[31:]
        if v_ != B_['fuzzy']: B_['fuzzy_more'].append(v_)
    print('shop sizes', len(A_['fuzzy_more']), len(B_['fuzzy_more']))
shop_sizes(S, '')
json.dump(S, open('screens.json', 'w'))
