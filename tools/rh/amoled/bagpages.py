# bagpages.py : the bag's selected-item frame and the strip behind the pocket tabs, straight from the owner's pictures 44-51 (every pixel
# of the frame, strip.py proves them without masks) -> bagpages.json, which presspages.py puts into screens.json.
# The frame's ten sprites share tiles (56-63 ends, 64-65 sides, 66-73 middle); the owner's edges differ left / right and top / bottom, so
# all but one use of each tile gets its own copy (rhtheme/ ObjCopies): 480 bottom ends, 488 bottom middle, 496 top right end, 504 top
# middle at x 32 (the empty pockets: their inner line starts at x 51) or the right sides (504-505).
import json, struct
from frm import *
ROW = 768 + 9 * 16
LIGHT, BLACK = (4, 4, 4), (0, 0, 0)
J = json.load(open('screens.json'))
P5 = lambda c: c[0] | c[1] << 5 | c[2] << 10
out = {}
strip = [e for e in J['45_bag_medicine.png']['vpatch'] if 0x6200640 <= e[0] < 0x6200660 or 0x620E880 <= e[0] < 0x620E8C0]
assert len(strip) == 64
for i, n in N.items():
    v = open('caps/def_n1_%d.vram2' % i, 'rb').read(); oa = qo(B + n)[192:]
    ip = dict(map(tuple, J[n]['ipatch'])); pal = [ip.get(ROW + e) for e in range(16)]
    pal[1], pal[15] = P5(LIGHT), 0
    ent = {}
    for e in (12, 14, 3, 1, 15): ent.setdefault(pal[e] & 0x7FFF, e)
    F = [o for o in objs(v) if o[8] == 9]; assert len(F) == 10, F
    want = {}                                    # sprite use -> {(x, y in the tiles): entry}
    for f in F:
        s, ox, oy, w, h, hf, vf, t = f[:8]; u = (t, hf, vf, ox)
        for y in range(h):
            for x in range(w):
                X, Y = ox + x, oy + y; e = px(v, f, X, Y, 32)
                if not e: continue
                dx, dy = (w - 1 - x if hf else x), (h - 1 - y if vf else y)
                c = P5(tuple(map(int, oa[Y, X])))
                if e == 11 and ent.get(c) == 12: k = 11
                else: k = ent[c]
                want.setdefault(u, {})[(dx, dy, w)] = (e, k)
    W = lambda q: {(t0, x, y): p for (t0, x, y), p in q.items()}
    def tiles(u): return {((dy // 8) * (w // 8) + dx // 8, dx % 8, dy % 8): p for (dx, dy, w), p in want[u].items()}
    # in place: the top left end, the left side, the top middle at x 64
    vp, base = [], {}
    for u in ((56, 0, 0, 0), (64, 0, 0, 0), (66, 0, 0, 64)):
        for (t, x, y), (e, k) in sorted(tiles(u).items()):
            base[(u[0], t, x, y)] = k
            if e != k: vp.append([0x6600000 + (u[0] + t) * 32 + y * 4 + x // 2, x & 1, e, k])
    oc = []
    def copy(us, dst, cnt, cond):
        d = tiles(us[0])
        for u in us[1:]: assert tiles(u) == d, (n, u)
        src = us[0][0]; pp = []
        bottom = us[0][2]
        fr, to = (12, 14) if bottom else (0, 0)
        for (t, x, y), (e, k) in sorted(d.items(), key=lambda q: (q[0][0], q[0][2], q[0][1])):
            b = base[(src, t, x, y)]; b = to if fr != to and b == fr else b
            if b != k: pp.append((t * 8 + y, x, k))
        oc.append([1 | 9 << 4 | bottom << 8 | src << 16, dst | cond << 10 | cnt << 16 | fr << 24 | to << 28])
        for q in range(0, len(pp), 2):
            a = pp[q]; w1 = a[0] | a[1] << 12 | a[2] << 16; w0 = 1 << 12 | 1
            if q + 1 < len(pp): c = pp[q + 1]; w0 |= (c[0] | c[1] << 10 | c[2] << 13 | 1 << 17) << 13
            oc.append([w0, w1])
        return len(pp)
    r = [copy([(56, 0, 1, 0), (56, 1, 1, 96)], 480, 8, 0), copy([(66, 0, 1, 32), (66, 0, 1, 64)], 488, 8, 0),
         copy([(56, 1, 0, 96)], 496, 8, 3)]
    m = tiles((66, 0, 0, 32)) != tiles((66, 0, 0, 64)); s = tiles((64, 0, 0, 0)) != tiles((64, 1, 0, 120))
    assert not (m and s), n
    if m: r.append(copy([(66, 0, 0, 32)], 504, 8, 2 << 2))
    if s: r.append(copy([(64, 1, 0, 120)], 504, 2, 3))
    q = {'vpatch': vp, 'objcopy': oc, 'ipatch': [[ROW + 1, pal[1]], [ROW + 15, 0]]}
    if not any(0x6200640 <= e[0] < 0x6200660 for e in J[n]['vpatch']):
        q['vpatch'] = vp + strip; q['ipatch'] += [[539, 0x1CE7], [540, 0x14A5]]
    out[n] = q; print(n, 'tile patches', len(vp), 'copies', [hex(e[1]) for e in oc if not e[0] >> 12 & 1], 'their pixels', r, 'middle' * m, 'sides' * s, 'strip' * (len(q['vpatch']) > len(vp)))
json.dump(out, open('bagpages.json', 'w'))
