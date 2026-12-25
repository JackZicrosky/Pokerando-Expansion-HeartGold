# ownchk.py HOURS : every Default/AMOLED capture pair of the last HOURS hours, whatever way it was reached, against the owner's
# pictures: where a screen's Default capture is (nearly) a Default picture, the AMOLED capture must be the owner's AMOLED one on the
# pixels Default shares. Prints the pictures' differing groups with their captures.
import sys, os, glob, time, collections, numpy as np
from PIL import Image
B = 'D:/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/'
h = float(sys.argv[1]); lim = float(sys.argv[2]) if len(sys.argv) > 2 else .93
def q(im):                      # owner's pictures: 5 bits a channel (as proof3's)
    a = np.asarray(im.convert('RGB')).astype(int); r = np.where(a % 8 == 0, a >> 3, np.minimum(31, np.rint(a * 31 / 255).astype(int)))
    return (r[..., 0] | r[..., 1] << 5 | r[..., 2] << 10).astype(np.int32)
P = []
for f in sorted(os.listdir(B + 'UI screenshots - AMOLED')):
    if f.endswith('.png') and os.path.exists(B + 'UI screenshots/' + f):
        d, a = q(Image.open(B + 'UI screenshots/' + f)), q(Image.open(B + 'UI screenshots - AMOLED/' + f))
        if d.shape == a.shape == (384, 256): P.append((f, d, a))
out = collections.defaultdict(list); n = 0
for f in glob.glob('caps/am_*.png'):
    g = f.replace('am_', 'def_', 1)
    if not os.path.exists(g) or time.time() - os.path.getmtime(f) > h * 3600: continue
    A, D = q(Image.open(f)), q(Image.open(g)); n += 1
    if A.shape != (384, 256): continue
    for s in (0, 192):
        best = None
        for p, d, a in P:
            m = D[s:s+192] == d[s:s+192]; r = m.mean()
            ch = (d[s:s+192] != a[s:s+192]).mean()
            if ch < .02: continue                                    # (nothing the owner changed there)
            if best is None or r > best[0]: best = (r, p, m, a[s:s+192])
        if best and best[0] >= lim:
            w = best[2] & (A[s:s+192] != best[3])
            if w.sum():
                y, x = np.nonzero(w); out[(best[1], 'lower' if s else 'upper', int(w.sum()), (int(x.min()), int(y.min()), int(x.max()) + 1, int(y.max()) + 1))].append(os.path.basename(f)[3:-4])
print(n, 'pairs')
for k, v in sorted(out.items(), key=lambda t: t[0]): print(*k, len(v), v[:3])
