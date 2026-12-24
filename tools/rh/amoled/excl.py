# what the strict proof's masks (3D models, gender symbol, slips, the other moments) hide at the frame it picks: excl.py NAME
import collections
s=open('proof3.py',encoding='utf-8').read()
def one(a,b):
    global s
    assert s.count(a)==1,a; s=s.replace(a,b)
one("            wrong = ImageChops.multiply(ImageChops.lighter(wa, wk), m3d)\n","            raw = ImageChops.lighter(ImageChops.multiply(neq(am, oa), full), ImageChops.multiply(neq(am, de), ImageChops.invert(full))); wrong = ImageChops.multiply(ImageChops.lighter(wa, wk), m3d)\n")
one("best = (score, sit, wrong, aget(i), cap)","best = (score, sit, wrong, aget(i), cap); X[cap] = (raw, de)")
one("    battle = name[:2].isdigit()","    full = neq(od, oa)\n    battle = name[:2].isdigit()")
one("ok = 0\n","ok = 0\nX = {}\n")
one("    good = ns == 0 and nw == 0\n","""    good = ns == 0 and nw == 0
    hid = ImageChops.multiply(X[cap][0], ImageChops.invert(wrong)); t5 = lambda p: tuple(v >> 3 for v in p); C = collections.Counter(); B = {}
    for y in range(384):
        for x in range(256):
            if hid.getpixel((x, y)):
                k = (t5(od.getpixel((x, y))), t5(oa.getpixel((x, y))), t5(X[cap][1].getpixel((x, y))), t5(am.getpixel((x, y)))); C[k] += 1; B[k] = (x, y)
    print('HID', name, cap, sum(C.values()), hid.getbbox(), [(k, n, B[k]) for k, n in C.most_common(5)])
""")
exec(compile(s,'excl','exec'))
