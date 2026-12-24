# gearfix.py : after family.py - the Pokegear map pages (37, 37b-f) also shown on the map's own sub-screens (zoom, markers):
# their white X / Y in an entry no sub-screen uses (97, 102: the marker screen's black background, its panels), and the
# zoomed X button's glyph likewise (gsN_zoom captures; skins 2, 5: the button's body colour; 6: its corners)
import sys, json; sys.path.insert(0, '../../tools/rh/amoled')
import dsrender as R; from PIL import Image
J = json.load(open('screens.json')); X = json.load(open('gearfix.json'))
OLD = {1: 1, 2: 1, 3: 6, 4: 6, 5: 1}; NEW = {1: 7, 2: 7, 3: 7, 4: 7, 5: 10}
for g in range(1, 7):
    n = next(k for k in J if (k.startswith('37_') if g == 1 else k.startswith('37') and k.endswith('_skin%d.png' % g)))
    v = J[n]
    if g in OLD and [96 + OLD[g], 32767] in [list(q) for q in v['ipatch']]:
        c = 0
        for q in v['vpatch']:
            if q[2] == 3 and q[3] == OLD[g] and q[0] < 0x06200000: q[3] = NEW[g]; c += 1
        v['ipatch'] = [[96 + NEW[g], q[1]] if q[0] == 96 + OLD[g] else q for q in v['ipatch']]
        print(n, c, 'pixels to entry', 96 + NEW[g])
    have = {(q[0], q[1]) for q in v['vpatch']}            # (gearfix.json: the zoomed X's pixels, from a capture without them)
    v['vpatch'] = sorted(v['vpatch'] + [q for q in X.get(n, []) if (q[0], q[1]) not in have])
json.dump(J, open('screens.json', 'w'))
# the marker screen (skins 1 and 2: the same layout) has no page: one of its own, its lower circles' four cells of a plain tile
# (all entry 10) in the map's road colour (row 0) -> the same tile in row 5, whose entry 10 is free: the circles' dark
J['37m_pokegear_marker.png'] = {'sig': 1475446520, 'cols': {}, 'regs': [], 'ipatch': [[90, 7399]],
    'vpatch': [[a + 1, 1, 0, 5] for a in (0x600D186, 0x600D188, 0x600D1A0, 0x600D1A2)]}
json.dump(J, open('screens.json', 'w'))
# the field menu while people talk (the button says NEXT): the same page
v = J['25_field_menu.png']; v['states'] = sorted(set(v.get('states', []) + [2603013906])); json.dump(J, open('screens.json', 'w'))
# the same three while a place's name sign is up (the main screen's layer 3, rows 0-4: tiles 0x197.. of palette 11, alike in
# every town): the menu's and the cursor menu's pictures matched equally well, so neither was shown
import sigpy, struct
for n, f in (('25_field_menu.png', 's25'), ('25_field_menu.png', 'k6'), ('26_field_menu_cursor.png', 'x_fm_cur')):
    b = bytearray(open('caps/id_%s.vram2' % f, 'rb').read())
    assert struct.unpack_from('<H', b, 14)[0] == 0x208
    for i in range(160): struct.pack_into('<H', b, 0xE0 + 0x1000 + 0x1000 + 2 * i, 0xB197 + i)
    g = sigpy.sig(b, 'vram2', False); print(n, 'with the place sign', g)
    J[n]['states'] = sorted(set(J[n].get('states', []) + [g]))
json.dump(J, open('screens.json', 'w'))
