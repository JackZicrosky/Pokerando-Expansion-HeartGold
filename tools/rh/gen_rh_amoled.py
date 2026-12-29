#!/usr/bin/env python3
# Romhack: builds data/rh/rh_amoled.bin, the AMOLED UI Theme's replacement palettes (read by src/rh_theme.c).
#
# tools/rh/amoled/learned.json holds the owner's design: for palette entries "narc,file,index" the colours seen at
# those entries in the owner's edited screenshots ("UI screenshots - AMOLED"), with how many pixels showed each
# (made by matching colour-id captures of every screen with the edited pictures, see tools/rh/amoled/README.md).
# Every palette file of the UI archives is then rebuilt:
#   - entries the owner coloured: the colour most pixels had;
#   - the other entries (screens / buttons states not in the pictures): the owner's colour for the same original
#     colour in the same file, else what the owner did at the same position of a sibling palette (another row of the
#     file, or a same-size file of the archive: same change of lightness, own hue), else the owner's colour for the
#     same original colour in the same archive, else anywhere (when the owner was consistent about it),
#     else the owner's colour of the nearest original colour the owner recoloured, shifted by the difference;
#     never an automatic inversion. Colours far from anything the owner recoloured stay as they are.
# Only UI archives are filled: those where the owner changed something, plus EXTRA_UI (UI screens the pictures don't
# show); every other archive (Pokemon, trainers, items, overworld, battle backgrounds, ...) is only changed where the
# owner changed it.
# File layout: see src/rh_theme.c (AmoledFind).
# Usage (repository root, WSL): python3 tools/rh/gen_rh_amoled.py
import collections, json, os, re, struct, sys

ROOT = 'base/root/'
LEARNED = 'tools/rh/amoled/learned.json'
OUT = 'data/rh/rh_amoled.bin'
SCREENS = 'tools/rh/amoled/screens.json'      # per screen: fingerprint + the owner's colours (tools/rh/amoled/learn.py)
PAGES_OUT = 'data/rh/rh_amoled_pages.bin'
ART = {4, 114, 194, 195, 18, 20, 69, 46, 174, 264, 81, 8, 120}
EXTRA_UI = set()
# files of filled archives that are not UI: never recoloured unless the owner did (battle backgrounds and platforms,
# one palette per terrain and time of day: the owner kept them)
NOFILL = {(7, f) for f in range(246)} | {(239, 11)}
# icon art in UI archives (owner, 2026-11-04: icons keep their own colours in every situation): the Poke Ball icons of
# the summary (narc 162 files 49-61, one palette per kind of ball), the party's held-item / mail / capsule icons
NOFILL |= {(162, f) for f in range(49, 62)} | {(21, 21)}
# the Pokedex's size page: the player's sprites (108 the boys, 110 the girls: their white collar turned dark grey) and
# the pages' small coloured icons (118, 122)
NOFILL |= {(144, 63), (220, 7), (244, 0), (266, 0), (266, 10)}
NOFILL |= {(68, 108), (68, 110), (68, 118), (68, 122)}
# art no picture shows, darkened by guessing until 2026-12-24 (drawn from the files with both palettes and compared):
# the Terrain battle backgrounds (7: 355-361) and the battle palettes nothing pairs with a UI graphic (290-348), the
# people of narc 49 file 60, the bag / pocket pictures (15: 3, 13, 34), the party's Poke Balls (21: 4), the small box
# icons (14: 53, 57, 61) and its red button (72), the naming cursor's cycling colours (14: 71), the battle's small
# coloured dots (71: 27)
NOFILL |= {(7, f) for f in list(range(290, 349)) + [355, 357, 359, 361]} | {(49, 60), (15, 3), (15, 13), (15, 34), (21, 4),
           (14, 53), (14, 57), (14, 61), (14, 71), (14, 72), (71, 27)}
# rows of a UI palette that are art: the trainer card's portraits (the girl's, 4, was pink and dark: the owner's
# picture shows the boy's, 5) and the sprites on it (7); the faces of its back (28)
ARTROWS = {(49, f): {4, 5, 7} for f in range(25)}
ARTROWS[49, 28] = {8, 9, 10, 11}
ARTROWS[68, 35] = set(range(16))     # the Pokedex's type labels
# palettes laid out like one the owner coloured: the same original colour gets the same colour; other colours follow the
# owner's change there (black / grey / white: the same; kept: kept; else the same change of lightness): the trainer
# cards with stars (49: 1-24, like the card without, 0), the second battle screen palette (7: 349, like 246)
LIKE = {(49, f): (49, 0) for f in range(1, 25)}
LIKE[7, 349] = (7, 246)
# the battle's lower screen, one palette per place (247: the owner's pictures): the other places take the owner's change
# of lightness there, own hue (a colour that happened to be somewhere else in the UI gave single bright or red lines)
PLACES = (7, 247, set(range(248, 266)) | set(range(270, 290)) | {349, 350})
# whole backgrounds nobody has seen: darkened evenly (guessed colour by colour they had black patches)
EVEN = {(113, 33): 0.35}
# entries kept as the game has them (not filled): the party panels' outline anti-aliasing (index 7 of the normal,
# switching, fainted and blue panel rows): owner, 2026-11-04: the de-selected leader's semicircle is all green
KEEP = {(21, 16, 55), (21, 16, 71), (21, 16, 87), (21, 16, 103)}
# entries set by the owner's rules for states the pictures don't show (every screen version too):
# - battle bag item buttons (narc 77 file 3, entry 11 of each pocket colour's row): the pressed fill, black like the
#   pressed pocket of the owner's picture 69 (the game's cream press flashed white, owner 2026-11-04)
RULES = {(77, 3, r * 16 + 11): 0 for r in (0, 1, 6, 8, 9, 10, 11)}
# - battle command buttons (narc 7 file 246): pressing FIGHT steps its fill from the pressed white (entry 17, the owner's
#   black, picture 67) through 18-20 to the normal fill (21, the owner's (4,4,4)): the steps between, (1..3 grey) the
#   same way (they flashed pink and red); BAG's first step (34) likewise
RULES.update({(7, 246, 18): 0x0421, (7, 246, 19): 0x0842, (7, 246, 20): 0x0C63, (7, 246, 34): 0x0421})
# - the girl's bag, top screen (narc 15 file 8 row 0, pink; the owner's pictures show the boy's, row 1, blue): the same
#   steps from her colour to black as the owner's from blue to black (row 1's blue: 19 .. 0)
RULES.update({(15, 8, e_): b_ | round(b_ * 15 / 31) << 5 | round(b_ * 19 / 31) << 10
              for e_, b_ in enumerate((19, 18, 17, 16, 14, 13, 12, 10, 9, 7, 6, 5, 3, 1, 0), 1)})
# rows that copy another row of their file (owner, 2026-11-04: "every item should be coloured like the HM Kit regardless
# of pocket"): the bag's item slots (narc 15 file 41, one row per pocket, rows 0-7 and 8-15) all take the Key Items row's
# colours (7 / 15, the pocket the owner drew with items), except each pocket's own: entries 3, 5 and 7 (3: the colour the
# theme tells the pockets apart by, tools/rh/amoled/learn.py FAMILIES) and 14
ROWCOPY = {(15, 41): ({r: 7 for r in range(7)} | {r: 15 for r in range(8, 15)}, {3, 5, 7, 14})}
# screens the owner's pictures don't show, the same way as those they do: whites and creams dark, text white with a grey
# shadow, icons and accents as they are
def _rgb(*c):
    return c[0] | c[1] << 5 | c[2] << 10
def _rules(narc, file, cols):
    RULES.update({(narc, file, e_): _rgb(*((c_,) * 3 if isinstance(c_, int) else c_)) for e_, c_ in cols.items()})
# - the field menu's lower right button: its round A letter's own entries (rhtheme/rh_theme_code.c ButtonLetter)
_rules(14, 7, {r_ * 16 + e_: c_ for r_ in (1, 2, 3) for e_, c_ in ((1, 31), (3, 26), (4, 22))})
# - the YES / NO buttons (narc 152 file 0): the letters' insides, an entry of their own (rhtheme/ ButtonLetter)
_rules(152, 0, {7: 31, 23: 31})
#   and their frames with NO selected (the owner's picture 34 has YES selected: YES red, NO dark blue): the other way round
_rules(152, 0, {1: (6, 6, 9), 21: (30, 0, 0)})
# - forgetting a move in battle (narc 71 file 23): its purple header as dark as the owner made Check Moves' orange one
#   (picture 72), the strip below as there; the red FORGET / CANCEL button as the owner's blue CANCEL (picture 61)
_rules(71, 23, {8 * 16 + e_: c_ for e_, c_ in {10: (10, 5, 15), 9: (8, 5, 13), 11: (8, 5, 12), 1: 9, 8: 3, 5: 1}.items()})
_rules(71, 23, {10 * 16 + e_: c_ for e_, c_ in {12: (10, 3, 2), 14: (8, 3, 3), 13: (7, 3, 3), 15: (5, 3, 3)}.items()})
# - the battle party (the same file): the female sign, the red HP bar, a fainted Pokemon's panel (its lower half was brown
#   where the owner's green ones are as the game has them) and the yellow one's in the game's colours
_rules(71, 23, {9 * 16 + 5: (31, 15, 12), 9 * 16 + 12: (31, 14, 16), 13 * 16 + 3: (31, 14, 16), 13 * 16 + 9: (31, 18, 23),
                2 * 16 + 7: (22, 9, 0), 2 * 16 + 13: (28, 16, 1), 16 + 13: (22, 21, 1)})
# - the Pokedex page of a Pokemon just caught: its title, arrow and Poke Ball white, as on the owner's INFO page (picture 28)
_rules(68, 18, {2 * 16 + 2: 31, 7 * 16 + 15: 31, 7 * 16 + 1: 5})
# - the Pokedex' bottom bar: its letters' own entry (rhtheme/rh_theme_code.c ThemePalette, narc 68 file 4)
_rules(68, 2, {4: 31})
#   and its grid (row 1: ground 15, lines 4), black before the list's page is in: grey for the first frames of every fade in
_rules(68, 2, {31: 0, 20: 1})
#   and START's outline / the cover's texts (rhtheme/ ThemePalette, narc 68 file 1)
_rules(68, 2, {146: 3, 159: 31})
# - OPTIONS: the red frame around CONFIRM or QUIT with the cursor on it
_rules(72, 1, {15: (31, 3, 5)})
_rules(68, 32, {15: 31})
# - the evolution screen's lower half: the ball's top dark red as on the battle's (it stayed pale pink), the two lines at
#   the bars dark (they stayed white)
_rules(239, 15, {15: (19, 8, 8), 8: (11, 6, 6), 12: 5})
# - the pop-up menus (Call / Sort / Quit): dark, as the YES / NO buttons
_rules(165, 0, {3: 3, 14: 7, 13: 0, 11: 4, 12: 5})
# - the big choice menus (Yes / No, the PC): the greens and frames of the owner's Mart menu (picture 53)
_rules(239, 0, {64: 18, 65: 4, 66: 31, 67: 4, 68: 31})     # their letters stay white (picture 53)
# the mailbox's names (blue: a boy's, red: a girl's) stay bright on the dark letters, their shadows are dark
_rules(252, 2, {r * 16 + i: c for r in (1, 2) for i, c in ((2, (12, 18, 31)), (3, (3, 5, 10)), (4, (31, 14, 14)), (5, (10, 3, 3)))})
_rules(220, 0, {15: 0})                     # the Apricorn Box's message windows are filled with black
_rules(220, 3, {15: 0})
_rules(266, 1, {1: 24, 8: 10})              # Voltorb Flip: the coin counters' digits, light on the dark panels
_rules(266, 0, {2: (1, 6, 4), 3: (2, 7, 5), 5: 9})
# choosing the first Pokemon: its two message boxes have text colours and a frame of their own
_rules(238, 8, {3: (9, 21, 31), 4: (6, 18, 28), 5: (4, 14, 25), 14: (17, 28, 30), 15: 31})     # the number pad's keys: their blue, white numbers
# the party's empty places while two Pokemon switch: dark as its background (they stayed teal)
_rules(21, 16, {24: 4})
# the bag's background, seen while it opens from the party menu (green, a wipe over it)
_rules(15, 41, {r_ * 16: 0 for r_ in range(16)})
_rules(15, 41, {r_ * 16 + 12: 3 for r_ in range(16)})     # (the line under the pockets, before its page: teal)
# the bag's item box (picture 52, a Key Item: purple): its frame in the pocket's own colour, for every pocket
for r_, c_ in enumerate([(27, 16, 21), (29, 16, 10), (28, 20, 7), (18, 24, 6), (6, 23, 11), (3, 21, 26), (9, 16, 30), (20, 11, 29)]):
    _rules(15, 41, {r_ * 16 + 14: c_, (r_ + 8) * 16 + 14: c_})
# (and the lines around it: the pocket's darker shade in entry 7, unused - its page links entry 6 to it, sellpage.py)
for r_, c_ in enumerate([(23, 10, 15), (27, 12, 5), (23, 14, 1), (14, 18, 3), (3, 16, 6), (4, 16, 18), (4, 11, 25), (15, 7, 24)]):
    _rules(15, 41, {r_ * 16 + 7: c_, (r_ + 8) * 16 + 7: c_})
# (and the line inside each: the pocket's own shade, as Key Items' in the picture; the pockets' lists set theirs dark)
for r_, c_ in enumerate([(25, 13, 18), (28, 14, 7), (25, 17, 4), (16, 21, 4), (4, 20, 9), (3, 18, 22), (6, 14, 28), (18, 9, 27)]):
    _rules(15, 41, {r_ * 16 + 5: c_, (r_ + 8) * 16 + 5: c_})
_rules(15, 8, {57: (13, 17, 22), 59: 31})  # the bag's TM label: its blue and white
# the place-name signs (narc 163, one style per kind of place): dark boards, white names, their frames as they are
for f_, r_ in enumerate((
    {1: (31, 31, 31), 2: (11, 11, 11), 4: (0, 0, 0), 5: (3, 3, 3), 8: (6, 6, 6), 9: (8, 8, 8), 10: (10, 10, 10), 11: (10, 11, 11), 12: (10, 12, 12), 13: (11, 12, 12), 14: (12, 12, 12), 15: (12, 13, 14)},
    {1: (31, 31, 31), 2: (11, 11, 11), 4: (0, 0, 0), 5: (3, 2, 1), 6: (6, 5, 3)},
    {1: (31, 31, 31), 2: (11, 11, 11), 4: (0, 0, 0), 5: (0, 0, 0), 6: (2, 2, 1), 7: (4, 5, 4)},
    {1: (31, 31, 31), 2: (11, 11, 11), 9: (2, 6, 8), 10: (2, 4, 6), 11: (1, 3, 4), 12: (1, 3, 4), 13: (0, 0, 0)},
    {1: (31, 31, 31), 2: (11, 11, 11), 9: (0, 0, 0), 10: (0, 4, 2)},
    {1: (31, 31, 31), 2: (11, 11, 11), 5: (3, 5, 6), 6: (2, 5, 7), 7: (0, 2, 3)},
    {1: (31, 31, 31), 2: (11, 11, 11), 6: (0, 0, 0), 7: (1, 1, 1), 8: (1, 1, 2), 9: (1, 2, 2), 10: (1, 2, 3), 11: (1, 2, 3), 12: (1, 2, 3), 14: (10, 16, 15), 15: (14, 17, 17)},
    {1: (31, 31, 31), 2: (11, 11, 11), 6: (3, 4, 4), 7: (2, 3, 4), 8: (0, 0, 0)},
    {1: (31, 31, 31), 2: (11, 11, 11), 4: (14, 14, 14), 6: (0, 0, 0), 7: (7, 7, 7), 8: (4, 4, 4), 9: (3, 3, 3)},
)):
    _rules(163, 2 * f_ + 1, r_)
# the key items' screens. The Dowsing Machine's panel: as picture 25's field menu
_rules(253, 3, {3: (1, 6, 3), 4: (0, 4, 2), 5: (0, 2, 1), 6: 7, 7: 5, 8: 4, 9: 3, 10: 2, 11: 1, 12: 0, 19: (1, 6, 3), 20: (0, 4, 2), 21: (0, 2, 1)})
for f_ in (4, 5):                           # the Unown Report
    _rules(241, f_, {3: (1, 3, 5), 4: (2, 5, 9), 5: (4, 9, 13), 6: (12, 11, 5), 7: (5, 4, 2), 8: (3, 3, 1), 9: 0})
_rules(85, 4, {1: (3, 2, 1), 4: (10, 6, 2), 5: (8, 5, 2), 6: (6, 4, 2)})        # the Pal Pad's upper screen, as its lower one
_rules(85, 5, {9: (25, 16, 6), 43: 13, 45: 24, 46: 28, 47: 31})
# the VS Recorder: black, its greens turned over, white words
# (its five colours, picked by the player: files 97 on, 112 on, 117 on - green, pink, grey, yellow, red; a dark of its own
# colour each: the green one's brightness in that hue)
def _rec(hue):
    def c(v):
        return tuple(min(31, round(v * h)) for h in hue)
    return c
for k_, hue_ in enumerate((None, (1, .2, .6), (.7, .7, .7), (1, .65, .1), (1, .15, .15))):
    c_ = _rec(hue_) if hue_ else None
    _rules(191, 97 + k_, {2: c_(3) if c_ else (0, 3, 1)})
    _rules(191, 112 + k_, {1: c_(10) if c_ else (3, 10, 5), 2: c_(8) if c_ else (2, 8, 4), 3: c_(6) if c_ else (2, 6, 3),
                           4: c_(5) if c_ else (1, 5, 2), 5: c_(3) if c_ else (1, 3, 1), 6: c_(2) if c_ else (0, 2, 1),
                           7: c_(1) if c_ else (0, 1, 0), 15: 0, 17: 0, 26: c_(6) if c_ else (2, 6, 2),
                           27: c_(9) if c_ else (3, 9, 3), 30: 30 if c_ else (22, 31, 24), 31: 31})
    # (18 - 20 are the round icons' only: their own. 29 and 45: the buttons' words, bright and dimmed)
    _rules(191, 117 + k_, {17: c_(3) if c_ else (1, 3, 2), 29: 31, 45: 15, 33: c_(1) if c_ else (0, 1, 1),
                           26: c_(8) if c_ else (3, 8, 4), 27: c_(9) if c_ else (3, 9, 4),
                           42: c_(3) if c_ else (1, 3, 1), 43: c_(4) if c_ else (1, 4, 2)})
    _rules(191, 102 + k_, {12: c_(3) if c_ else (1, 3, 2), 13: c_(8) if c_ else (3, 8, 4), 15: 31})     # the message bar
_rules(144, 62, {17: 31, 18: 11})           # the Town Map's place name
_rules(244, 5, {1: (13, 14, 16)})           # Performance: the Pokemon's name is black on this strip (one row with the message box)
# - signing the Trainer Card: black with dark stripes, the canvas black and the pen white (as the signature on the card), the frame's blue kept
_rules(91, 0, {7: 0, 8: 1, 13: 3, 14: 2, 3: 3, 6: 4, 1: 6, 2: 5, 18: 0, 17: 31})
_rules(91, 2, {7: 0, 8: 1})
_rules(82, 8, {1: 31, 2: 11, 15: 0})
_rules(82, 12, {1: 0, 2: 0, 3: 2, 4: 9, 5: 5})
_rules(8, 81, {15: 3, 2: 2, 3: 4, 4: 0})      # the SAFARI BALLS / PARK BALLS box: as the owner's HP boxes (8/71)
_rules(87, 2, {33: 0})                      # Ball Capsules: the message window's fill
_rules(239, 0, {43: (0, 8, 5), 44: (0, 9, 6), 45: (0, 10, 7), 46: (2, 12, 7), 47: (3, 13, 8), 11: 4, 12: 7})
# - Pokemon Storage (the boxes; white text on cream): black behind, the panels as the bag's and the Mart's, the boxes'
#   wallpapers and the Pokemon as they are. File 7: the upper screen, 4: the lower one, 65: its buttons and pop-up menus
_rules(19, 7, {0: 0, 1: 9, 2: 0, 3: 1, 4: 1, 5: 2, 6: 3, 12: 9, 13: 3, 14: 5, 15: 7,
               16: 0, 17: 31, 18: 11, 28: 9, 29: 3, 30: 5, 31: 7})
_rules(19, 4, {0: 3, 1: 9, 14: 3, 15: 3, 240: 3, 254: 3, 255: 3,
               16: 0, 17: 9, 18: 0, 19: 1, 20: 1, 21: 2, 22: 3, 24: 6, 29: 3, 30: 5, 31: 7,
               32: 0, 33: 9, 34: 3, 36: (9, 3, 4), 37: (13, 4, 5), 38: (17, 5, 6), 40: 6, 45: 3, 46: 5, 47: 7,
               48: 0, 49: 9, 50: 3, 52: (17, 8, 9), 53: (21, 10, 11), 54: (25, 12, 13), 56: 6, 61: 5, 62: 5, 63: 5})
_rules(19, 69, {17: 31, 18: 10, 31: 4})      # the strip with the box's name and count: white on dark
_rules(19, 65, {2: 2, 3: 5, 4: 3, 5: 9, 12: 2, 13: 5, 14: 31, 15: 10,
                18: 2, 19: 2, 20: 2, 21: 5, 28: 2, 29: 3, 30: 20, 31: 6})
# - the Pokegear: the phone's bar over the buttons during a call, the call's text on the upper screen
_rules(146, 0, {11: 9, 12: 4, 13: 3, 14: 2, 15: 1})
for f_ in range(4, 10):
    _rules(146, f_, {17: 31, 18: 13})
# - the Pokegear, skins 1-6: the zoomed map's X button (row 9: its bar and lens lit grey, the X white), the marker screen's
#   place name (161, its shadow 162), the phone's hint line (162, 163) and a call's red name
for f_ in range(6):
    _rules(144, 20 + f_, {146: 0, 147: 31, 148: 5, 149: 7, 150: 7, 151: 12, 161: 31})
    _rules(146, 10 + f_, {36: (31, 9, 11), 39: (31, 21, 24), 40: (14, 14, 22), 162: (16, 16, 17), 163: 31})
_rules(144, 23, {146: 12, 147: 7, 150: 31})
_rules(144, 24, {154: 12, 162: 10})
_rules(144, 22, {102: 7})
_rules(144, 23, {102: 7})
for k_ in [(23, 151), (24, 151)] + [(25, e_) for e_ in range(146, 152)]:      # (other colours there)
    del RULES[(144, *k_)]
# - the phone's upper panel: skin 4's shading and skin 2's black lower half as the game's
_rules(146, 7, {6: (3, 3, 2), 7: (7, 6, 5), 8: (11, 9, 8)})
_rules(146, 5, {1: 0})
# - the markers' word boxes and their text
_rules(144, 0, {18: 7, 19: 7, 20: 7, 21: 7, 51: 31, 52: 13})
# - the word list of the map's markers, mail and the like (narc 76)
_rules(76, 6, {17: (17, 14, 11), 33: (24, 21, 18), 25: (2, 8, 5), 26: (1, 7, 4), 27: (0, 5, 3), 31: 7, 47: 7,
               41: (2, 8, 5), 43: (0, 5, 3), 177: 31, 178: 13, 179: 14, 180: 6, 185: 0, 191: 7, 199: (17, 14, 11),
               200: (7, 4, 2), 201: (15, 11, 7), 206: 7, 212: (7, 5, 1), 222: 7, 193: 31, 194: 13, 195: 14, 196: 6, 207: 7, 223: 7})
_rules(76, 10, {14: 31, 15: (4, 3, 2)})
_rules(76, 16, {13: (3, 8, 3), 14: 7, 15: 7, 5: 31, 4: 13})
# (skin 4's arrows: dark grey on what is dark grey now - black, as the owner's)
SKIN_FIX = {(146, 13, 5): (0, 0, 0), (146, 13, 1): (7, 7, 7), (146, 13, 2): (5, 5, 5), (146, 13, 3): (5, 5, 5), (146, 15, 14): (4, 6, 6),
            # (skin 4's clock keeps its light panel - its digits are black -, skin 5's corner
            # shades beside its white corners)
            (143, 27, 222): (26, 26, 26), (143, 28, 222): (22, 19, 19)}
SKIN_FILES = [(143, 30), (143, 24), (143, 0), (144, 20), (144, 14), (145, 4), (146, 10), (146, 4)]   # Pokegear skin 1 files
NEAR = 3            # max channel distance for "nearest recoloured colour"
CONSISTENT = 0.75
ANY = 0xFFFFFFFF    # entry for any screen (else: a screen context, see src/rh_theme.c)   # share of votes the most common target needs for the per-archive / global maps


def lz(b):
    size = struct.unpack_from('<I', b, 0)[0] >> 8
    out = bytearray(); i = 4
    while len(out) < size:
        f = b[i]; i += 1
        for _ in range(8):
            if len(out) >= size:
                break
            if f & 0x80:
                x = b[i] << 8 | b[i + 1]; i += 2
                n, dist = (x >> 12) + 3, (x & 0xFFF) + 1
                for _ in range(n):
                    out.append(out[-dist])
            else:
                out.append(b[i]); i += 1
            f <<= 1
    return bytes(out)


# Screens none of the pictures show which write with the shared (white) font on light panels: their panels' rows are made
# dark in their own hue, the way the owner coloured the shop's screens; rows of text colours of their own (dark text on
# white) get white text on the dark panel. (narc, file): rows
DARK = {
    **{(126, f): (0,) for f in (6, 7, 8, 9, 10, 11)},                    # the certificates
    (144, 62): (0, 1, 4), (144, 63): (5, 7),                             # the Town Map (its map keeps its colours)
    (177, 30): (0, 1, 2), (177, 33): (0, 1), (177, 36): (0,), (177, 39): (0,),      # Pokeathlon records
    (183, 190): (0,), (183, 193): (0,), (183, 195): (0,), (183, 196): (0,),         # Battle Frontier records
    (87, 1): (0, 1), (87, 2): (0, 2),                                    # Ball Capsules
    (220, 0): (0,), (220, 3): (0,), (244, 4): (0,), (244, 5): (0,), (266, 1): (0,), # Apricorn Box, Performance, Voltorb Flip
    (52, 0): (0, 1), (73, 0): (0, 1, 2), (85, 5): (0, 1, 2, 3, 4, 5, 6, 9, 10),
    (88, 4): range(8), (88, 5): range(4), (88, 20): range(5), (88, 31): range(8),
    (97, 2): (0,), (100, 10): (0, 1, 2),
    (110, 0): (0, 2, 3, 4, 5, 7, 9, 10), (110, 21): (2, 3, 4, 5, 7),
    (113, 0): (0,), (113, 3): (0,), (113, 7): range(4), (113, 11): (0,), (113, 23): range(8), (113, 27): range(4),
    (118, 7): (0,), (118, 10): (0,), (166, 0): (0, 2, 4, 5), (166, 5): (0, 4),
    (171, 4): (0,), (225, 0): (0,), (225, 4): (0,), (238, 8): (0,), (239, 0): (0, 1, 2),
    (249, 0): (0, 1), (249, 1): (0, 1), (249, 2): (0,), (249, 3): (0,), (252, 2): (0, 1, 2), (252, 6): (2,), (261, 3): (0,), (262, 0): (0,), (262, 1): (0, 1),
}


def dark(o, row):
    """row: the original colours of the row of 16"""
    r, g, b = rgb(o)
    grey = max(r, g, b) - min(r, g, b) <= 6
    own = {v & 0x7FFF for v in row[1:]} - {0}
    if len(own) <= 5 and grey and any(max(rgb(v)) <= 9 for v in own) and any(min(rgb(v)) >= 30 for v in own):
        return pack(31, 31, 31) if max(r, g, b) <= 9 else pack(6, 6, 6) if min(r, g, b) >= 28 else o
    k = .2 if grey else .36
    return pack(*(round(v * k) for v in (r, g, b)))


# fonts on screens that write with the font's fill colour (entry 15, black in the theme; shadow 14). FONT_BASE: by the last
# palette file loaded that isn't a font; FONT_PREV: by the one loaded just before
FONT_FILL = {14: 11, 15: 31}
FONT_BASE = {(16, 7): [(110, 0), (183, 196), (118, 3), (60, 15)], (16, 8): [(225, 4), (60, 15)]}      # the move relearner's names and labels, the records' titles
FONT_PREV = {(16, 8): [(88, 3)]}            # the Wi-Fi screens' title
# (the Mart, 60/15: its labels' shadows as in pictures 54-57; its message boxes, filled with 15, turn black by MartFill)
FONT_SHADOW = {((16, 7), (60, 15)): 0, ((16, 8), (60, 15)): 0x2505}


def narc_path(n):
    """The archive with id n: the game's table has two pbr/ archives at 194 and 195, so from 196 on the folder number is id - 2"""
    if n in (194, 195):
        return ROOT + ('pbr/pokegra.narc', 'pbr/otherpoke.narc')[n - 194]
    n -= 2 * (n > 195)
    return ROOT + 'a/%d/%d/%d' % (n // 100, n // 10 % 10, n % 10)


def members(path):
    d = open(path, 'rb').read()
    if d[:4] != b'NARC':
        return []
    o = struct.unpack_from('<H', d, 12)[0]
    n = struct.unpack_from('<I', d, o + 8)[0]
    fat = [struct.unpack_from('<II', d, o + 12 + 8 * i) for i in range(n)]
    o += struct.unpack_from('<I', d, o + 4)[0]
    o += struct.unpack_from('<I', d, o + 4)[0]
    base = o + 8
    return [d[base + s:base + e] for s, e in fat]


STARTS = {}     # (narc, file) -> where the colours start in the palette file


def colours(b, key=None):
    if b[:1] == b'\x10':
        try:
            b = lz(b)
        except Exception:
            return None
    if b[:4] != b'RLCN':
        return None
    size = struct.unpack_from('<I', b, 0x20)[0]
    start = 0x18 + struct.unpack_from('<I', b, 0x24)[0]
    size = min(size, len(b) - start)
    if key is not None:
        STARTS[key] = start
    return [struct.unpack_from('<H', b, start + 2 * i)[0] for i in range(size // 2)]


def rgb(c):
    return c & 31, c >> 5 & 31, c >> 10 & 31


def pack(r, g, b):
    return max(0, min(31, r)) | max(0, min(31, g)) << 5 | max(0, min(31, b)) << 10


def main():
    raw = json.load(open(LEARNED))             # "narc,file,index@screen context": {colour: pixels}
    learned = collections.defaultdict(collections.Counter)
    by_ctx = collections.defaultdict(dict)       # (narc, file, context) -> {index: colour on that screen}
    for k, v in raw.items():
        e, _, ctx = k.partition('@')
        n, f, i = map(int, e.split(','))
        if ctx:
            by_ctx[(n, f, int(ctx))][i] = int(max(v.items(), key=lambda kv: kv[1])[0])
        for t, w in v.items():
            learned['%d,%d,%d' % (n, f, i)][t] += w
    # (the field's window row, main row 13, as loaded after a door: its boxes - the elevator's floor, the save's - are
    # filled with entry 15, black; the shops' item description, white, is in their pages: family.py)
    by_ctx.pop((16, 7, 14014), None)
    owner = {}                                   # (narc, file, idx) -> colour, any screen (palettes of unseen screens)
    for k, v in learned.items():
        owner[tuple(map(int, k.split(',')))] = int(max(v.items(), key=lambda kv: kv[1])[0])
    narcs = sorted({k[0] for k in owner} | {n for n in range(0, 300) if os.path.exists(narc_path(n))})
    pals = {}
    for n in narcs:
        p = narc_path(n)
        if not os.path.exists(p):
            continue
        for f, b in enumerate(members(p)):
            c = colours(b, (n, f))
            if c:
                pals[(n, f)] = c
    # Pokegear skins 2-6: the same palette layout as skin 1 (the owner's design), one file further per skin. Each entry
    # follows the owner's change of skin 1: made neutral (black / grey / white text) = the same colour; kept = the
    # skin's own colour; darkened or lightened = the skin's colour by the same change of lightness
    skin_new = {}
    for n, base in SKIN_FILES:
        for k in range(1, 6):
            f = base + k
            if (n, base) not in pals or (n, f) not in pals:
                continue
            for i, a2 in enumerate(pals[(n, f)]):          # (an entry the owner's pictures of skin 1 don't show)
                if (n, base, i) not in owner and max(rgb(a2)) - min(rgb(a2)) > 3:
                    skin_new[(n, f, i)] = a2 & 0x7FFF
            for i, b in enumerate(pals[(n, base)]):
                if (n, base, i) not in owner or (n, f, i) in owner or i >= len(pals[(n, f)]):
                    continue
                a, a2, o = rgb(b), rgb(pals[(n, f)][i]), rgb(owner[(n, base, i)])
                # (the skins' layouts differ in places: 4's arrow buttons, 5's red panel, 6's buttons. A colour of the
                # skin's own stays, wherever the owner's skin 1 has a white or grey; a white or grey at an entry that is
                # something else in skin 1 gets as dark as the owner's whites and greys: 31 -> 7. Put in at the end only:
                # the maps below go by the colours above)
                if (n, f, i) in SKIN_FIX:
                    skin_new[(n, f, i)] = pack(*SKIN_FIX[n, f, i])
                elif max(a) - min(a) <= 3 < max(a2) - min(a2):
                    skin_new[(n, f, i)] = pals[(n, f)][i] & 0x7FFF
                # (skin 1's palest blue, made grey by the owner: another skin's strong colour there is no pale highlight)
                elif max(o) - min(o) <= 3 < max(a) - min(a) and (max(a2) - min(a2) > 12 or 3 < max(a2) - min(a2) and max(a2) < 25):
                    skin_new[(n, f, i)] = pals[(n, f)][i] & 0x7FFF
                elif max(o) - min(o) <= 3 and max(o) < max(a) and max(a2) - min(a2) <= 3 and abs(max(a) - max(a2)) > 3:
                    skin_new[(n, f, i)] = pack(*(round(c * 7 / 31) for c in a2)) if max(a2) > 12 else pals[(n, f)][i] & 0x7FFF
                if owner[(n, base, i)] & 0x7FFF == b & 0x7FFF:
                    owner[(n, f, i)] = pals[(n, f)][i]
                elif max(o) - min(o) <= 3:
                    owner[(n, f, i)] = owner[(n, base, i)]
                else:
                    r = (sum(o) + 1) / (sum(a) + 1)
                    owner[(n, f, i)] = pack(*(round(c * r) for c in a2))
    # original colour -> owner colour maps: per file, per archive, global
    per_file = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    per_narc = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    glob_map = collections.defaultdict(collections.Counter)
    for (n, f, i), t in owner.items():
        c = pals.get((n, f))
        if c is None or i >= len(c):
            continue
        o = c[i] & 0x7FFF
        w = sum(learned['%d,%d,%d' % (n, f, i)].values())
        per_file[(n, f)][o][t] += w
        per_narc[n][o][t] += w
        glob_map[o][t] += w

    def consistent(counter):
        t, w = counter.most_common(1)[0]
        return t if w >= CONSISTENT * sum(counter.values()) else None
    narc_map = {n: {o: consistent(cn) for o, cn in m.items()} for n, m in per_narc.items()}
    g_map = {o: consistent(cn) for o, cn in glob_map.items()}
    g_keys = [o for o, t in g_map.items() if t is not None and t != o]

    # the same position (index within its row of 16) in sibling palettes the owner coloured: other rows of the same
    # file, or same-size files of the same archive (button states, Pokegear skins, ...)
    siblings = collections.defaultdict(list)     # (narc, palette length, index % 16) -> [(original, owner colour, file)]
    for (n, f, i), t in owner.items():
        c = pals.get((n, f))
        if c is not None and i < len(c):
            siblings[(n, len(c), i % 16)].append((c[i] & 0x7FFF, t, f))

    def lum(c):
        r, g, b = rgb(c)
        return 0.3 * r + 0.59 * g + 0.11 * b

    def sibling(n, f, i, o):
        cands = siblings.get((n, len(pals[(n, f)]), i % 16))
        if not cands:
            return None
        r, g, b = rgb(o)
        # nearest original colour, preferring the same file
        def dist(cand):
            kr, kg, kb = rgb(cand[0])
            return (cand[2] != f, abs(r - kr) + abs(g - kg) + abs(b - kb))
        so, st, _ = min(cands, key=dist)
        if so == st:
            return o                                  # the owner kept that colour: keep this one too
        lo = lum(so)
        if lo == 0:
            return st
        k = lum(st) / lo                              # same lightness change, own hue
        return pack(round(r * k), round(g * k), round(b * k))

    def fill(n, f, o, i=None):
        m = per_file.get((n, f))
        if m and o in m:
            return m[o].most_common(1)[0][0]
        if i is not None:
            t = sibling(n, f, i, o)
            if t is not None:
                return t
        t = narc_map.get(n, {}).get(o)
        if t is not None:
            return t
        t = g_map.get(o)
        if t is not None:
            return t
        r, g, b = rgb(o)
        best, bd = None, NEAR + 1
        for k in g_keys:
            kr, kg, kb = rgb(k)
            d = max(abs(r - kr), abs(g - kg), abs(b - kb))
            if d < bd:
                best, bd = k, d
        if best is None:
            return o
        kr, kg, kb = rgb(best); tr, tg, tb = rgb(g_map[best])
        return pack(tr + r - kr, tg + g - kg, tb + b - kb)

    pl_ = [(lum(pals[PLACES[:2]][i]), lum(t)) for (n, f, i), t in owner.items() if (n, f) == PLACES[:2] and i >= 8]

    def place(o):
        l = lum(o)
        if not pl_ or l < 2:
            return o
        a, b_ = min(pl_, key=lambda q: abs(q[0] - l))
        return pack(*(round(v * b_ / a) for v in rgb(o)))

    def like(n, f, i, o):
        # (None: that entry isn't in the palette it is like, or not decided by the owner there)
        n2, f2 = LIKE[(n, f)]
        base, done = pals.get((n2, f2)), loaded.get((n2, f2, None))
        if base is None or done is None or i >= len(base):
            return None
        b, t = base[i] & 0x7FFF, done[i] & 0x7FFF
        if n == 49:
            # the card's strip (row 6, one colour on the card without stars): what differs from it there is a star;
            # the frame line (59): the owner drew it in the strip's colour
            strip = pals[(n, f)][16] & 0x7FFF      # (row 1's first colour: the strip's; row 6 may be all stars)
            if i // 16 == 6 and i % 16 and o != strip:
                return o
            if i == 59 and t == base[97] & 0x7FFF:
                return strip if lum(strip) >= 10 else pals[(n, f)][97] & 0x7FFF   # (the black card's: its stars')
        if lum(b) < 2 and lum(o) >= 4:
            return None                                # (unused there)
        if o == b:
            return t
        if (n2, f2, i) not in owner:
            return None
        if t == b:
            return o
        if max(rgb(t)) - min(rgb(t)) <= 3:
            return t
        k = (sum(rgb(t)) + 1) / (sum(rgb(b)) + 1)
        return pack(*(round(v * k) for v in rgb(o)))

    changed = {n for (n, f, i), t in owner.items() if (n, f) in pals and i < len(pals[(n, f)]) and t != pals[(n, f)][i] & 0x7FFF}
    fill_archives = (changed | EXTRA_UI) - ART
    print('filled archives:', sorted(fill_archives))
    contexts = collections.defaultdict(list)
    for (n, f, ctx) in by_ctx:
        contexts[(n, f)].append(ctx)
    entries = []
    loaded = {}
    stats = collections.Counter()
    for (n, f), c in sorted(pals.items()):
        new = list(c)
        for i, o in enumerate(c):
            if (n, f, i) in owner:
                new[i] = owner[(n, f, i)] | (o & 0x8000); stats['owner'] += 1
            elif (n, f, i) in KEEP or i // 16 in ARTROWS.get((n, f), ()):
                stats['kept'] += 1
            elif (n, f) in LIKE and like(n, f, i, o & 0x7FFF) is not None:
                new[i] = like(n, f, i, o & 0x7FFF) | (o & 0x8000); stats['like'] += 1
            elif n == PLACES[0] and f in PLACES[2] and i % 16 >= 3:
                new[i] = place(o & 0x7FFF) | (o & 0x8000); stats['places'] += 1
            elif (n, f) in EVEN and i % 16:
                new[i] = pack(*(round(v * EVEN[(n, f)]) for v in rgb(o))) | (o & 0x8000)
            elif i // 16 in DARK.get((n, f), ()):
                new[i] = dark(o & 0x7FFF, c[i & ~15:(i & ~15) + 16]) | (o & 0x8000); stats['dark'] += 1
            elif n in fill_archives and (n, f) not in NOFILL:
                new[i] = fill(n, f, o & 0x7FFF, i) | (o & 0x8000); stats['filled' if new[i] != o else 'kept'] += 1
        for i in range(len(new)):
            if (n, f, i) in skin_new:
                new[i] = skin_new[(n, f, i)] | (c[i] & 0x8000)
            if (n, f, i) in RULES:
                new[i] = RULES[(n, f, i)] | (c[i] & 0x8000)
        if (n, f) in ROWCOPY:
            rows_, keep_ = ROWCOPY[(n, f)]
            for r, src in rows_.items():
                for j in range(16):
                    if j not in keep_ and src * 16 + j < len(new) and r * 16 + j < len(new):
                        new[r * 16 + j] = new[src * 16 + j]
        # every palette file outside the art archives (the colour-id mode uses the list too), and art files the owner
        # changed
        if (n not in ART and n < 320) or new != c:
            entries.append(((n << 16) | f, ANY, STARTS[(n, f)], new))
            loaded[(n, f, None)] = new
            # each screen gets exactly the owner's colours: its own version where they differ from the above
            for ctx in contexts.get((n, f), ()):
                var = list(new)
                for i, t in by_ctx[(n, f, ctx)].items():
                    if i < len(var) and (n, f, i) not in RULES:
                        var[i] = t | (c[i] & 0x8000)
                if var != new:
                    entries.append(((n << 16) | f, ctx, STARTS[(n, f)], var)); stats['screen versions'] += 1
                loaded[(n, f, ctx)] = var
            for src, bit in ((FONT_BASE, 0x10000), (FONT_PREV, 0)):
                for a_, b_ in src.get((n, f), ()):
                    ctx = bit | (a_ * 0x9E37 + b_ * 0x79B9) & 0xFFFF
                    var = list(loaded.get((n, f, ctx), new))
                    for i, g_ in FONT_FILL.items():
                        var[i] = pack(g_, g_, g_)
                    var[14] = FONT_SHADOW.get(((n, f), (a_, b_)), var[14])
                    var[1], var[2] = pack(31, 31, 31), pack(11, 11, 11)
                    entries = [e_ for e_ in entries if e_[:2] != ((n << 16) | f, ctx)]
                    entries.append(((n << 16) | f, ctx, STARTS[(n, f)], var))
                    loaded[(n, f, ctx)] = var
    entries.sort()
    mask = [0] * 10
    for key, _, _, _ in entries:
        mask[key >> 21] |= 1 << (key >> 16 & 31)
    data = bytearray()
    offs = []
    base = 48 + 16 * len(entries)
    for key, ctx, start, new in entries:
        offs.append(base + len(data))
        data += struct.pack('<%dH' % len(new), *new)
    assert len(entries) <= 80 * 32, 'more colour entries than rhtheme/ AM_MAX_BLOCKS holds'
    out = bytearray(b'RHA4' + struct.pack('<I', len(entries)) + struct.pack('<10I', *mask))
    for (key, ctx, start, new), off in zip(entries, offs):
        assert len(new) < 0x10000 and start < 0x10000
        out += struct.pack('<IIII', key, ctx, off, len(new) | start << 16)
    out += data
    open(OUT, 'wb').write(out)
    pages(loaded)
    print('%s: %d palettes, %d bytes; entries: %s' % (OUT, len(entries), len(out), dict(stats)))


def pages(loaded):
    """data/rh/rh_amoled_pages.bin (layout: src/rh_theme.c ShowScreen): screens that show a palette another screen
    loaded, coloured differently by the owner: per screen fingerprint, which rows (16 colours) become which version."""
    if not os.path.exists(SCREENS):
        open(PAGES_OUT, 'wb').write(b'RHPG' + struct.pack('<III', 0, 0, 16) + struct.pack('<I', 0))
        return
    screens = json.load(open(SCREENS))
    # (narc, file, context) -> {screen: {index: colour}}
    shown = collections.defaultdict(dict)
    for name, sc in screens.items():
        for k, t in sc['cols'].items():
            e, ctx = k.split('@')
            n, f, i = map(int, e.split(','))
            shown[(n, f, int(ctx))].setdefault(name, {})[i] = t
    rows = {}                      # 16 colours -> row number
    def row_id(r):
        return rows.setdefault(tuple(r), len(rows))
    per_sig = collections.defaultdict(dict)    # fingerprint -> {(narc, file, context, row): target}
    skipped = 0
    for (n, f, ctx), by in shown.items():
        base = loaded.get((n, f, ctx)) or loaded.get((n, f, None))
        if base is None or len(by) < 2:
            continue
        targets = {}
        for name, cols in by.items():
            t = list(base)
            for i, c in cols.items():
                if i < len(t) and (n, f, i) not in RULES:
                    t[i] = c | (t[i] & 0x8000)
            if (n, f) in ROWCOPY:
                rows_, keep_ = ROWCOPY[(n, f)]
                for r, src in rows_.items():
                    for j in range(16):
                        if j not in keep_ and r * 16 + j < len(t):
                            t[r * 16 + j] = t[src * 16 + j]
            targets[name] = t
        for r in range(len(base) // 16):
            vers = {tuple(base[16 * r:16 * r + 16])} | {tuple(t[16 * r:16 * r + 16]) for t in targets.values()}
            if len(vers) < 2:
                continue
            for name, t in targets.items():
                want = tuple(t[16 * r:16 * r + 16])
                for v in vers:
                    if v == want:
                        continue
                    if len(set(v)) < 2:
                        skipped += 1          # a one-colour row can't be told from empty memory: not searched for
                        continue
                    per_sig[screens[name]['sig']][(row_id(v), row_id(want))] = True
    # several of the owner's pictures can share a fingerprint (the bag's pockets: the same tile maps, each pocket's
    # colours copied in by the game from its own palette rows). What they disagree on is left to the game (the palette
    # files carry each state's colours): row versions wanted differently, index patches with different colours, tile
    # patches not in all of them.
    group = collections.defaultdict(list)
    for name, sc in screens.items():
        group[sc['sig']].append(name)
    for sg, names in group.items():
        if len(names) < 2:
            continue
        wants = collections.defaultdict(set)
        for v, w in per_sig.get(sg, {}):
            wants[v].add(w)
        for v, ws in wants.items():
            if len(ws) > 1:
                for w in ws:
                    per_sig[sg].pop((v, w), None)
    vpatch = collections.defaultdict(list)     # fingerprint -> tile patches (see src/rh_theme.c TilePatches)
    for sg, names in group.items():
        sets = [{(addr - 0x06000000) | half << 23 | frm << 24 | to << 28 for addr, half, frm, to in screens[n].get('vpatch', [])}
                for n in names]
        vpatch[sg] = sorted(set.intersection(*sets)) if sets else []
        # Check Moves: the game code (src/battle/rh_hptext.c RH_BattleMoves) gives the four buttons' rows their moves' type
        # colours, at entries 1, 2, 5, 6, 8: the owner's picture's own (at 6 - 10) only for the moves in it
        if '72_battle_check_moves.png' in names:
            own_ = {7: 1, 9: 2, 10: 5}
            vpatch[sg] = sorted({v & 0x0FFFFFFF | own_.get(v >> 28, v >> 28) << 28 if v & 0x7FFFFF < 0x400000 else v
                                 for v in vpatch[sg]})   # (the buttons only: not the sprites' tiles)
    ipatch = collections.defaultdict(dict)     # fingerprint -> {palette RAM index: colour} (src/rh_theme.c SetIndex)
    for sg, names in group.items():
        cols = collections.defaultdict(set)
        for n in names:
            fol = dict(map(tuple, screens[n].get('follow', [])))
            m_ = re.sub(r'^x_(saf_|pal_)?', '', n)      # (a pressed state's or the Safari's page: its picture's rules)
            for i, c in screens[n].get('ipatch', []):
                # the trainer card (narc 49 file 0 = 512-767): what its palette already has is not patched again - the
                # cards with stars (files 1-24) got the plain card's red lines and lost their stars
                if n[:3] in ('32_', '33_') and 512 <= i < 736 and c & 0x7FFF == loaded[(49, 0, None)][i - 512] & 0x7FFF:
                    continue
                # (the battle's lower screen likewise: 7 file 247 is the grass one, the other places have their own)
                if m_[:2] in ('60', '61', '66', '67', '68') and 520 <= i < 528 \
                        and c & 0x7FFF == loaded[(7, 247, None)][i - 512] & 0x7FFF:
                    continue
                # (Check Moves' buttons: the code's type colours, see vpatch above - the picture's fought them, a flicker)
                if n[:3] == '72_' and i // 16 in (32 + 12, 32 + 7, 32 + 8, 32 + 10) and i % 16 in (1, 2, 5, 6, 7, 8, 9, 10):
                    continue
                # (the HP boxes' text, learned from the picture as plain white and grey: a row of its own that
                # src/battle/rh_hptext.c colours, and fades with the box - these put it back to white in the middle of a
                # level-up's flash)
                if m_[:1] in '67' and (i, c & 0x7FFF) in ((510, 0x7FFF), (498, 0x2D6B)):
                    continue
                # (its panels behind the buttons, tools/rh/amoled/family.py 'follow': bit 29, they follow the place's
                # background; bits 26, 27: its entry 523, 522 or 521)
                if i in fol:
                    c = c & 0x7FFF | 0x20000000 | fol[i] - 1 << 26
                cols[i].add(c)
        ipatch[sg] = {i: next(iter(cs)) for i, cs in cols.items() if len(cs) == 1}
        # colour links (tools/rh/amoled/learn.py): the entry takes another entry's colour each frame (bit 31)
        links = [set(map(tuple, screens[n].get('link', []))) for n in names]
        for i, src in set.intersection(*links) if links else ():
            ipatch[sg][i] = 0x80000000 | src
        # a message box's small two-button icon (entries 12, 13 of its row on the box's 11; bright or, in the battle
        # bag, dimmed): bit 30, blinks as the game blinks it (rhtheme/rh_theme_code.c IdxWantC). (70: off in the
        # owner's picture, so learned black: the bag's colours)
        ip = ipatch[sg]
        if names == ['70_battle_item_use.png'] and ip.get(188) == 0 and ip.get(189) == 0:
            ip[188], ip[189] = 14 | 5 << 5 | 5 << 10, 2 | 2 << 5 | 2 << 10
        for r in range(0, 1024, 16):
            if ip.get(r + 11) == 0 and (ip.get(r + 12), ip.get(r + 13)) in (
                    (26 | 9 << 5 | 10 << 10, 3 | 3 << 5 | 3 << 10), (14 | 5 << 5 | 5 << 10, 2 | 2 << 5 | 2 << 10)):
                ip[r + 12] |= 0x40000000
                ip[r + 13] |= 0x40000000
    regs = collections.defaultdict(dict)       # fingerprint -> {register offset from 0x04000000: value}
    for name, sc in screens.items():
        for a, v in sc.get('regs', []):
            regs[sc['sig']][a] = v
    rules = {}                                 # fingerprint -> row rules (tools/rh/amoled/learn.py, rhtheme/ RowRules)
    objc = {}                                  # fingerprint -> sprite copies (learn.py OBJ_COPIES, rhtheme/ ObjCopies)
    for name, sc in screens.items():
        if sc.get('rules'):
            rules[sc['sig']] = sc['rules']
        if sc.get('objcopy'):
            objc[sc['sig']] = sc['objcopy']
    # the same screen in another state (e.g. a Pokemon with 4 moves: another tile map, so another fingerprint; the
    # same tile graphics) gets the palette versions, tile and register patches of the owner's picture. Not its index
    # patches: they set palette entries the other state uses for something else (4th move button)
    for name, sc in screens.items():
        for a in sc.get('alias', []):
            if a != sc['sig']:
                per_sig[a] = dict(per_sig.get(sc['sig'], {}))
                vpatch[a] = list(vpatch.get(sc['sig'], []))
                regs[a] = dict(regs.get(sc['sig'], {}))
                if sc['sig'] in rules:
                    rules[a] = rules[sc['sig']]
    # a screen in versions: the default version's whole page also under the default key (rhtheme/ ScreenSig: the
    # key entry's colour is none of the versions' -> colour 0x8000)
    for name, sc in screens.items():
        if sc.get('vdefault') and 'base' in sc:
            d_ = ((sc['base'] ^ 0x8000) * 16777619) & 0xFFFFFFFF
            for tbl in (per_sig, vpatch, ipatch, regs, rules, objc):
                if sc['sig'] in tbl:
                    tbl[d_] = tbl[sc['sig']]
    # a family's other states (any other number of items; FuzzyFind): each version's page with the whole page counter in the font row
    # the pictures with items use for the parts of "1/ 1" they show (map row 11 -> 2: white with a dark shadow; "1/ 12" was
    # partly bold) - a page of its own, under a shared fingerprint of its own
    PRIME, INV = 16777619, pow(16777619, -1, 1 << 32)
    fam = [sc for sc in screens.values() if 'exact' in sc]
    OTHER, EMPTY = 0x5A5A5A5A, 0x3C3C3C3C
    empty_ = [sc for sc in fam if 'frame' in sc]
    empties = {sc['exact'] for sc in empty_}
    counter = {0xF800 + 2 * (32 * r + c) + 1 + 0x200000 | 1 << 23 | 11 << 24 | 2 << 28 for r in (21, 22) for c in range(10, 18)}
    font = {i: c for sc in fam for i, c in ipatch[sc['sig']].items() if 544 <= i < 560}
    for sc in fam:
        # (the pictures' own pages too: their counter, or cells of it, had the colours the screen before had left in its row -
        # bold on a pocket tapped in play)
        vpatch[sc['sig']] = sorted(set(vpatch[sc['sig']]) | counter)
        ipatch[sc['sig']] = {**font, **ipatch.get(sc['sig'], {})}
        o_ = ((sc['base'] ^ OTHER ^ (sc['sig'] * INV & 0xFFFFFFFF) ^ sc['base']) * PRIME) & 0xFFFFFFFF
        assert o_ not in ipatch
        for tbl in (per_sig, vpatch, ipatch, regs, rules, objc):
            if sc['sig'] in tbl:
                tbl[o_] = tbl[sc['sig']]
        vpatch[o_] = sorted(set(vpatch[o_]) | counter)
        ipatch[o_] = {**ipatch[o_], **font}
        if 'frame' in sc:                      # (the pictures of empty pockets: with items the frame of the pictures with items)
            in_ = lambda v: 0x600700 <= v & 0x7FFFFF < 0x600940
            vpatch[o_] = sorted({v for v in vpatch[o_] if not in_(v)} | {v for v in vpatch[screens[sc['frame']]['sig']] if in_(v)})
            objc[o_] = screens[sc['frame']]['objcopy']
        sc['other'] = o_
        # (an empty pocket: the game draws it in two ways in turn - its texts' tiles move - the pictures have both. The pictures
        # with items: their page with the empty ones' frame)
        sc['empty'] = sc['sig']
        if 'frame' not in sc and empty_:
            m_ = sc['empty'] = ((sc['base'] ^ EMPTY ^ (sc['sig'] * INV & 0xFFFFFFFF) ^ sc['base']) * PRIME) & 0xFFFFFFFF
            assert m_ not in ipatch
            for tbl in (per_sig, regs, rules):
                if sc['sig'] in tbl:
                    tbl[m_] = tbl[sc['sig']]
            in_ = lambda v: 0x600700 <= v & 0x7FFFFF < 0x600940
            vpatch[m_] = sorted({v for v in vpatch[o_] if not in_(v)} | {v for v in vpatch[empty_[0]['sig']] if in_(v)})
            ipatch[m_] = dict(ipatch[o_])
            objc[m_] = empty_[0]['objcopy']
    # screens in versions (tools/rh/amoled/learn.py): the shared fingerprint points at the palette entry that tells
    # them apart (bit 31), each version's page is under its own fingerprint
    marks = {sc['base']: 0x80000000 | sc['vkey'] for sc in screens.values() if 'vkey' in sc}
    marks.update({f_: 0x80000000 | sc['vkey'] for sc in fam for f_ in (sc['exact'], sc['base'] ^ OTHER)})
    sigs = sorted(set(per_sig) | set(vpatch) | set(ipatch) | set(regs) | set(rules) | set(objc) | set(marks))
    # other states of a screen that show its very page (learn.py 'states': a button's pressed frames): their fingerprints
    # point at the same bytes, and the theme then keeps the page as it is (rhtheme/ ThemeTaskRun)
    states = {a: sc['sig'] for sc in screens.values() for a in sc.get('states', [])}
    # a family member's own fingerprint (tools/rh/amoled/learn.py FAMILIES): the entry decides there too - any pocket with as
    # many items has the same maps (a Potion alone in Medicine came up as the Balls picture) - so all the versions under it
    for ex in {sc['exact'] for sc in fam} | {sc['base'] ^ OTHER for sc in fam}:
        for sc in fam:
            v_ = ((ex ^ (sc['sig'] * INV & 0xFFFFFFFF) ^ sc['base']) * PRIME) & 0xFFFFFFFF
            if v_ not in (sc['sig'], sc['other'], sc['empty']):
                states[v_] = sc['empty'] if ex in empties else sc['sig'] if ex == sc['exact'] else sc['other']
        states[((ex ^ 0x8000) * PRIME) & 0xFFFFFFFF] = ((fam[0]['base'] ^ 0x8000) * PRIME) & 0xFFFFFFFF
    states.pop(((fam[0]['base'] ^ 0x8000) * PRIME) & 0xFFFFFFFF, None)
    assert not set(states) & set(sigs)
    sigs = sorted(sigs + list(states))
    data = bytearray()
    offs = []
    base_off = 16 + 8 * len(sigs) + 32 * len(rows)
    rowlist = [r for r, _ in sorted(rows.items(), key=lambda kv: kv[1])]
    for sg in sigs:
        if sg in marks:
            offs.append(marks[sg])
            continue
        if sg in states:
            offs.append(None)
            continue
        offs.append(base_off + len(data))
        pairs = list(per_sig.get(sg, {}))
        data += struct.pack('<I', len(pairs)) + b''.join(struct.pack('<II', a, b) for a, b in pairs)
        # by address (ScreenSig searches it), a VRAM word each: its number, which of its 4 pixels, what they were, are (two
        # patches of one pixel - from different entries: two words); the theme loads at most 8192 per screen
        words, seen_ = [], set()
        for v in sorted(set(vpatch.get(sg, [])), key=lambda v: (v & 0x7FFFFF, v)):
            # (one pixel, one entry, two targets - Check Moves, where every button's row has the owner's colours at entries
            # of its own: the lowest only, the ones src/battle/rh_hptext.c RH_BattleMoves gives each move's type)
            if v & 0x0FFFFFFF in seen_:
                continue
            seen_.add(v & 0x0FFFFFFF)
            wa, n4 = (v & 0x7FFFFF) >> 1, (v & 1) * 2 + (v >> 23 & 1)
            w_ = next((w_ for w_ in reversed(words[-4:]) if w_[0] == wa and not w_[1] >> n4 & 1), None)
            if w_ is None:
                w_ = [wa, 0, 0, 0]
                words.append(w_)
            w_[1] |= 1 << n4
            w_[2] |= (v >> 24 & 15) << 4 * n4
            w_[3] |= (v >> 28) << 4 * n4
        # tiles of the theme's own, in VRAM the screen doesn't use (all but a row or so of their pixels patched, from 0 all):
        # whole words, marked (bit 30) - drawn whatever another screen left there (src: PSPARE)
        tl_ = collections.defaultdict(list)
        for w_ in words:
            if w_[0] < 0x140000:                     # (background VRAM of both screens; 0x06400000 on: sprites)
                tl_[w_[0] >> 4].append(w_)
        spare_ = {t for t, L in tl_.items() if all(w_[2] == 0 for w_ in L)
                  and sum(bin(w_[1]).count('1') for w_ in L) >= 47 and len({w_[0] for w_ in L}) == len(L)}
        for t in spare_:
            have = {w_[0] for w_ in tl_[t]}
            words += [[a, 0, 0, 0] for a in range(t << 4, (t << 4) + 16) if a not in have]
        words.sort(key=lambda w_: w_[0])
        for w_ in words:
            if w_[0] >> 4 in spare_:
                w_[1] = 15 | 1 << 8                  # (all 4 pixels; bit 22 + 8 = 30)
        words = words[:8192]
        data += struct.pack('<I', len(words)) + b''.join(struct.pack('<I', w_[0] | w_[1] << 22) for w_ in words) \
            + b''.join(struct.pack('<H', w_[2]) for w_ in words) + b''.join(struct.pack('<H', w_[3]) for w_ in words)
        ip = sorted(ipatch.get(sg, {}).items())
        data += struct.pack('<I', len(ip)) + b''.join(struct.pack('<I', i << 16 | c) for i, c in ip)
        rg = sorted(regs.get(sg, {}).items())
        data += struct.pack('<I', len(rg)) + b''.join(struct.pack('<I', a << 16 | v) for a, v in rg)
        # row rules: { row mask | block << 16 | key entry << 24, key colour | entry mask << 16, the entries' colours
        # (u16, an even count) }
        rr = rules.get(sg, [])
        data += struct.pack('<I', len(rr))
        for blk, mask, key, kc, cols, emask in rr:
            cols = list(cols) + [0] * (len(cols) & 1)
            data += struct.pack('<II', mask | blk << 16 | key << 24, kc | emask << 16) + struct.pack('<%dH' % len(cols), *cols)
        oc = objc.get(sg, [])
        data += struct.pack('<I', len(oc)) + b''.join(struct.pack('<II', a, b) for a, b in oc)
        # the pairs' rows inline (both rows of each pair, 64 bytes): one read when the screen shows (a seek and read
        # per row cost frames - rhtheme/ ShowScreen)
        data += b''.join(struct.pack('<16H', *rowlist[a]) + struct.pack('<16H', *rowlist[b]) for a, b in pairs)
    offs = [offs[sigs.index(states[sg])] if off is None else off for sg, off in zip(sigs, offs)]
    # the fuzzy list (src: tools/rh/amoled/sigpy.py fuzzy, rhtheme/ FuzzyFind): per learned screen its fingerprint
    # (the shared one of a screen in versions), layer setup and map region hashes
    # (one entry per learned screen state: the states of a family / a screen in versions all lead to the shared one)
    fz = set()
    for name, sc in screens.items():
        if 'fuzzy' in sc:
            fz.add((sc['base'] ^ OTHER if 'exact' in sc else sc.get('base', sc['sig']),) + tuple(sc['fuzzy']))
            for q in sc.get('fuzzy_more', []):          # (the same page while the game is still switching to it)
                fz.add((sc['base'] ^ OTHER if 'exact' in sc else sc.get('base', sc['sig']),) + tuple(q))
    # (by layer setup, a directory in front: the setup, its first entry and how many - the game keeps one setup's in memory)
    fz = sorted(fz, key=lambda v: (v[1], v))
    setups = sorted({v[1] for v in fz})
    assert len(setups) <= 40, 'rhtheme/rh_theme_code.c FZ_CFGS'
    fuzzy = b''.join(struct.pack('<IHH', g, [v[1] for v in fz].index(g), sum(v[1] == g for v in fz)) for g in setups)
    fuzzy += b''.join(struct.pack('<II48H', *v) for v in fz)
    out = bytearray(b'RHPG' + struct.pack('<III', len(sigs), len(rows), base_off + len(data)))
    for sg, off in zip(sigs, offs):
        out += struct.pack('<II', sg, off)
    for r, _ in sorted(rows.items(), key=lambda kv: kv[1]):
        out += struct.pack('<16H', *r)
    out += data
    out += struct.pack('<I', len(setups)) + fuzzy
    open(PAGES_OUT, 'wb').write(out)
    print('%s: %d screens, %d rows, %d tile patches, %d palette index patches, %d one-colour rows not searched'
          % (PAGES_OUT, len(sigs), len(rows), sum(len(set(v)) for v in vpatch.values()),
             sum(len(v) for v in ipatch.values()), skipped))


HPART_OUT = 'data/rh/rh_hpart.bin'
HP_GAUGES = [188, 191, 194, 197, 200, 203, 253, 256]    # narc 8: the battle HP-box sprites (NCGR, 2 halves of 64x64)


def hp_art():
    """data/rh/rh_hpart.bin (read by src/battle/rh_hptext.c): for each HP-box sprite half, a 64x64 bit mask of its art
    pixels in entries 14 / 2 that are not text. The box's text (name, gender, level, HP numbers) is drawn in those
    entries too; the art's own text (the "/" between the HP numbers) = small groups of 14/2 next to only the text
    backgrounds (15 under the name, 3 around the numbers), not touching the sprite's edge.
    Layout: 'RHHP', count, then per half: u16 file, u16 half, 512 bytes (bit x of byte (y * 64 + x) / 8)."""
    ms = members(ROOT + 'a/0/0/8')
    out = bytearray(b'RHHP' + struct.pack('<I', len(HP_GAUGES) * 2))
    for f in HP_GAUGES:
        b = ms[f]
        if b[:1] == b'\x10':
            b = lz(b)
        for h in (0, 1):
            chr_ = b[0x30 + h * 0x800:0x30 + (h + 1) * 0x800]

            def nib(x, y):
                t, p = (y // 8) * 8 + x // 8, (y % 8) * 8 + x % 8
                v = chr_[t * 32 + p // 2]
                return v >> 4 if p & 1 else v & 15
            px = [[nib(x, y) for x in range(64)] for y in range(64)]
            mask = bytearray(512)
            seen = set()
            for y in range(64):
                for x in range(64):
                    if px[y][x] not in (2, 14) or (x, y) in seen:
                        continue
                    group, todo, text = [], [(x, y)], True
                    seen.add((x, y))
                    while todo:
                        cx, cy = todo.pop()
                        group.append((cx, cy))
                        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                            if not (0 <= nx < 64 and 0 <= ny < 64):
                                text = False
                            elif px[ny][nx] in (2, 14):
                                if (nx, ny) not in seen:
                                    seen.add((nx, ny))
                                    todo.append((nx, ny))
                            elif px[ny][nx] not in (15, 3):
                                text = False
                    if not text:
                        for gx, gy in group:
                            mask[(gy * 64 + gx) >> 3] |= 1 << (gx & 7)
            out += struct.pack('<HH', f, h) + mask
    open(HPART_OUT, 'wb').write(out)
    print('%s: %d HP-box sprite halves' % (HPART_OUT, len(HP_GAUGES) * 2))


if __name__ == '__main__':
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    hp_art()
    sys.exit(main())
